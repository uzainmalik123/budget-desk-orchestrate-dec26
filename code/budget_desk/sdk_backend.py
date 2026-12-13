"""Planner backend on the Anthropic Python SDK (no Claude Code CLI needed).

    pip install anthropic
    export ANTHROPIC_API_KEY=...
    python3 code/main.py --backend sdk --run sdk1 --cases case_36

Same system prompt, same seven tools, same verifier and the same per-case record
as the CLI backend in runner.py, so the CSV writer and the evaluator work on
either. The tools run in this process through dispatch.CaseTools instead of a
per-case MCP server.

Status: the tool loop, record format and usage accounting are covered by
tests/test_sdk_backend.py against a scripted client. The live API path has not
been run on the machine that produced the submitted output (no API key there);
the submitted run used the CLI backend.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

from . import data, dispatch

ROOT = Path(__file__).resolve().parents[1]
SYSTEM_PROMPT = ROOT / "budget_desk" / "prompts" / "system.md"
MAX_TURNS = 30
# USD per million tokens: input, output, 5-minute cache write, cache read. Used for the cost estimate in usage reports.
PRICES = {
    "claude-sonnet-5-5": (2.0, 10.0, 2.5, 0.10),
    "claude-opus-5-5": (4.0, 20.0, 5.0, 0.20),
}
FALLBACK_BETA = "server-side-fallback-2026-07-01"


def tool_definitions() -> list[dict]:
    """The MCP tool list in Messages API form (inputSchema becomes input_schema)."""
    from . import mcp_server  # imported lazily: the module reads BUDGET_DESK_* at import for its own stdio mode
    return [{"name": t["name"], "description": t["description"], "input_schema": t["inputSchema"]} for t in mcp_server.TOOLS]


def to_api_content(blocks: list[dict]) -> list[dict]:
    """MCP content blocks to tool_result content blocks."""
    out = []
    for b in blocks:
        if b["type"] == "image":
            out.append({"type": "image", "source": {"type": "base64", "media_type": b.get("mimeType", "image/jpeg"), "data": b["data"]}})
        else:
            out.append({"type": "text", "text": b["text"]})
    return out


def estimate_cost(model: str, usage: dict) -> float | None:
    p = PRICES.get(model)
    if not p:
        return None
    return round((usage["inputTokens"] * p[0] + usage["outputTokens"] * p[1] + usage["cacheCreationInputTokens"] * p[2]
                  + usage["cacheReadInputTokens"] * p[3]) / 1e6, 6)


def _move_cache_breakpoint(messages: list[dict]) -> None:
    """Keep one cache breakpoint on the newest tool results so each turn reads the earlier turns from cache."""
    for m in messages:
        if m["role"] == "user" and isinstance(m["content"], list):
            for block in m["content"]:
                if isinstance(block, dict):
                    block.pop("cache_control", None)
    last = messages[-1]["content"]
    if isinstance(last, list) and last and isinstance(last[-1], dict):
        last[-1]["cache_control"] = {"type": "ephemeral"}


def make_client():
    try:
        import anthropic
    except ImportError as exc:  # pragma: no cover - depends on the environment
        raise SystemExit("The sdk backend needs the anthropic package: pip install anthropic") from exc
    return anthropic.Anthropic(max_retries=4, timeout=600.0)


def run_case(case_id: str, run_dir: Path, model: str, timeout: int = 900, extra_note: str = "", client=None) -> dict:
    run_dir = Path(run_dir).resolve()
    run_dir.mkdir(parents=True, exist_ok=True)
    client = client or make_client()
    req = data.requests()[case_id]
    desk = dispatch.CaseTools(case_id)
    system = [{"type": "text", "text": SYSTEM_PROMPT.read_text(encoding="utf-8"), "cache_control": {"type": "ephemeral"}}]
    prompt = (f"Plan request {case_id} for {req['campaign_id']}. Start with get_case, finish with an accepted submit_plan."
              + (f"\n\nReviewer note from a previous attempt:\n{extra_note}" if extra_note else ""))
    messages: list[dict] = [{"role": "user", "content": prompt}]
    usage = {"inputTokens": 0, "outputTokens": 0, "cacheReadInputTokens": 0, "cacheCreationInputTokens": 0}
    steps, tool_log, error, turns = [], [], None, 0
    served_by = set()
    t0 = time.time()
    kwargs = {"model": model, "max_tokens": 16000, "system": system, "tools": tool_definitions(),
              "output_config": {"effort": os.environ.get("BUDGET_DESK_EFFORT", "medium")}}
    if os.environ.get("BUDGET_DESK_NO_FALLBACK") != "1":
        # A safety-classifier decline is re-run on the fallback model inside the same call instead of ending the case.
        kwargs.update({"betas": [FALLBACK_BETA], "fallbacks": "default"})
    try:
        while turns < MAX_TURNS and time.time() - t0 < timeout:
            turns += 1
            resp = client.beta.messages.create(messages=messages, **kwargs)
            u = resp.usage
            usage["inputTokens"] += getattr(u, "input_tokens", 0) or 0
            usage["outputTokens"] += getattr(u, "output_tokens", 0) or 0
            usage["cacheReadInputTokens"] += getattr(u, "cache_read_input_tokens", 0) or 0
            usage["cacheCreationInputTokens"] += getattr(u, "cache_creation_input_tokens", 0) or 0
            served_by.add(getattr(resp, "model", None) or model)
            if resp.stop_reason == "refusal":
                error = "model declined the request (stop_reason=refusal)"
                break
            calls = []
            for block in resp.content:
                if block.type == "text" and block.text.strip():
                    steps.append({"role": "agent", "text": block.text[:4000]})
                elif block.type == "tool_use":
                    steps.append({"role": "agent", "tool": block.name, "input": block.input})
                    calls.append(block)
            if resp.stop_reason == "max_tokens":
                error = "response hit max_tokens before the turn finished"
                break
            if not calls:
                break
            # Thinking and tool_use blocks go back unchanged; the API needs them to continue the turn.
            messages.append({"role": "assistant", "content": resp.content})
            results = []
            for block in calls:
                c0 = time.time()
                is_error = False
                try:
                    content = desk.call(block.name, block.input if isinstance(block.input, dict) else {})
                except Exception as exc:  # noqa: BLE001 - surface to the model, keep the case alive
                    content, is_error = [{"type": "text", "text": json.dumps({"error": f"{type(exc).__name__}: {exc}"})}], True
                logged = " ".join(c["text"] if c["type"] == "text" else "[image]" for c in content)
                tool_log.append({"t": round(time.time(), 3), "tool": block.name, "args": block.input, "ms": int((time.time() - c0) * 1000),
                                 "result": logged if len(logged) <= 6000 else logged[:6000] + f"... [{len(logged)} chars]"})
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": to_api_content(content), "is_error": is_error})
            # All results of one assistant turn go back in a single user message.
            messages.append({"role": "user", "content": results})
            _move_cache_breakpoint(messages)
            if desk.accepted:
                break
    except Exception as exc:  # noqa: BLE001 - one failed case must not stop the run; the SDK already retried 429 and 5xx
        error = f"{type(exc).__name__}: {exc}"[:2000]
    accepted = desk.accepted
    models = {model: dict(usage, costUSD=estimate_cost(model, usage) or 0)}
    rec = {"case_id": case_id, "model": model, "backend": "sdk", "served_by": sorted(served_by),
           "accepted": bool(accepted), "plan": accepted["plan"] if accepted else None,
           "verifier_warnings": accepted["warnings"] if accepted else None, "submits": accepted["submits"] if accepted else None,
           "usage": {"models": models, "cost_usd": models[model]["costUSD"], "turns": turns,
                     "duration_ms": int((time.time() - t0) * 1000), "is_error": bool(error)},
           "wall_s": round(time.time() - t0, 1), "steps": steps, "tool_calls": tool_log,
           "error": None if accepted else (error or "no accepted plan")}
    (run_dir / f"{case_id}.json").write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    return rec
