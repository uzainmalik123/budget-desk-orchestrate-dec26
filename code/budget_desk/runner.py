"""Runs the planner agent for each request through the Claude Code CLI in headless mode.

One process per case. The agent only gets the Budget Desk MCP tools. Results,
tool traces and token usage are cached per case under runs/<run>/, so a run is
resumable and the CSV is assembled from the cache.
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from . import data

ROOT = Path(__file__).resolve().parents[1]
SYSTEM_PROMPT = ROOT / "budget_desk" / "prompts" / "system.md"
TOOL_NAMES = ["get_case", "query_performance", "get_peer_evidence", "inspect_creative", "calc", "allocate", "submit_plan"]


def run_case(case_id: str, run_dir: Path, model: str, timeout: int = 900, extra_note: str = "") -> dict:
    run_dir = Path(run_dir).resolve()
    run_dir.mkdir(parents=True, exist_ok=True)
    out_file = run_dir / f"{case_id}.plan.json"
    trace_file = run_dir / f"{case_id}.tools.jsonl"
    for f in (out_file, trace_file):
        if f.exists():
            f.unlink()
    env = {"BUDGET_DESK_CASE": case_id, "BUDGET_DESK_OUT": str(out_file), "BUDGET_DESK_TRACE": str(trace_file),
           "BUDGET_DESK_DATASET": str(data.DATASET_DIR)}
    for passthrough in ("FFMPEG", "BUDGET_DESK_CARDS", "BUDGET_DESK_MAX_SUBMITS"):
        if os.environ.get(passthrough):
            env[passthrough] = os.environ[passthrough]
    cfg = {"mcpServers": {"desk": {"command": sys.executable, "args": [str(ROOT / "budget_desk" / "mcp_server.py")], "env": env}}}
    req = data.requests()[case_id]
    prompt = (f"Plan request {case_id} for {req['campaign_id']}. Start with get_case, finish with an accepted submit_plan."
              + (f"\n\nReviewer note from a previous attempt:\n{extra_note}" if extra_note else ""))
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump(cfg, fh)
        cfg_path = fh.name
    cmd = ["claude", "-p", prompt, "--model", model, "--system-prompt-file", str(SYSTEM_PROMPT),
           "--mcp-config", cfg_path, "--strict-mcp-config", "--tools", "",
           "--allowedTools", *[f"mcp__desk__{t}" for t in TOOL_NAMES],
           "--output-format", "stream-json", "--verbose", "--no-session-persistence", "--disable-slash-commands",
           "--setting-sources", ""]
    t0 = time.time()
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=tempfile.gettempdir(), stdin=subprocess.DEVNULL)
        stdout, err = proc.stdout, proc.stderr[-2000:]
    except subprocess.TimeoutExpired as exc:
        stdout, err = (exc.stdout or b"").decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or ""), "timeout"
    finally:
        os.unlink(cfg_path)
    steps, result = [], None
    for line in stdout.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "assistant":
            for block in ev.get("message", {}).get("content", []):
                if block.get("type") == "text" and block.get("text", "").strip():
                    steps.append({"role": "agent", "text": block["text"][:4000]})
                elif block.get("type") == "tool_use":
                    steps.append({"role": "agent", "tool": block["name"].replace("mcp__desk__", ""), "input": block.get("input")})
        elif ev.get("type") == "result":
            result = ev
    tool_log = []
    if trace_file.exists():
        tool_log = [json.loads(x) for x in trace_file.read_text(encoding="utf-8").splitlines() if x.strip()]
    accepted = json.loads(out_file.read_text(encoding="utf-8")) if out_file.exists() else None
    usage = {}
    if result:
        usage = {"models": result.get("modelUsage", {}), "cost_usd": result.get("total_cost_usd"), "turns": result.get("num_turns"),
                 "duration_ms": result.get("duration_ms"), "is_error": result.get("is_error")}
    rec = {"case_id": case_id, "model": model, "accepted": bool(accepted), "plan": accepted["plan"] if accepted else None,
           "verifier_warnings": accepted["warnings"] if accepted else None, "submits": accepted["submits"] if accepted else None,
           "usage": usage, "wall_s": round(time.time() - t0, 1), "steps": steps, "tool_calls": tool_log,
           "error": None if accepted else (err or (result or {}).get("result", "no accepted plan"))[:2000]}
    (run_dir / f"{case_id}.json").write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    for f in (out_file, trace_file):
        if f.exists():
            f.unlink()
    return rec


def load(run_dir: Path, case_id: str) -> dict | None:
    p = run_dir / f"{case_id}.json"
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return None
    return None


def run_many(case_ids: list[str], run_dir: Path, model: str, workers: int = 8, retries: int = 2, force: bool = False,
             keep_dir: Path | None = None, backend: str = "cli") -> None:
    todo = [c for c in case_ids if force or not (load(run_dir, c) or {}).get("accepted")]
    print(f"{len(case_ids) - len(todo)} cached, {len(todo)} to run, model={model}, workers={workers}, backend={backend}", flush=True)

    if backend == "sdk":
        from . import sdk_backend
        client = sdk_backend.make_client()  # one client, shared by the worker threads

        def run_one(cid):
            return sdk_backend.run_case(cid, run_dir, model, client=client)
    else:
        def run_one(cid):
            return run_case(cid, run_dir, model)

    def job(cid):
        old = load(run_dir, cid)
        if old and old.get("accepted") and not force:
            return old
        if old and old.get("accepted") and keep_dir:
            # A forced re-run replaces an accepted plan: keep the earlier record for the audit trail.
            Path(keep_dir).mkdir(parents=True, exist_ok=True)
            (Path(keep_dir) / f"{cid}.json").write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
        for attempt in range(retries + 1):
            rec = run_one(cid)
            if rec["accepted"]:
                break
            time.sleep(20 * (attempt + 1))
        if not rec["accepted"] and old and old.get("accepted"):
            # Never trade an accepted plan for a failed run.
            (Path(run_dir) / f"{cid}.json").write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
        return rec

    done = 0
    with cf.ThreadPoolExecutor(max_workers=workers) as pool:
        for rec in pool.map(job, todo):
            done += 1
            u = rec["usage"]
            print(f"[{done}/{len(todo)}] {rec['case_id']} accepted={rec['accepted']} turns={u.get('turns')} cost=${u.get('cost_usd') or 0:.3f} {rec['wall_s']}s"
                  + ("" if rec["accepted"] else f" ERROR {str(rec['error'])[:200]}"), flush=True)
