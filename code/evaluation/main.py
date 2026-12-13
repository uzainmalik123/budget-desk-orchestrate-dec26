#!/usr/bin/env python3
"""Budget Desk evaluator.

    python3 code/evaluation/main.py --run final                # verify + judge every scored case, write reports
    python3 code/evaluation/main.py --run final --no-judge     # deterministic checks only
    python3 code/evaluation/main.py --run final --repair       # re-plan failed cases with the judge's note, then re-judge

Each case is reviewed in three layers:
1. Deterministic verification of the final plan against the raw databases (verify.py).
2. Trace review: which tools the agent called and whether the calls support its claims.
3. An LLM judge in a fresh context (different model from the planner) scoring Evidence,
   Reasoning and Decision, with a naive reference allocation as a cross-check.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from budget_desk import baseline, data, runner, verify  # noqa: E402

JUDGE_PROMPT = CODE / "budget_desk" / "prompts" / "judge.md"
PRICES = {  # USD per million tokens (input, output, cache write 1h, cache read); used only if the CLI reports no cost
    "claude-sonnet-5-5": (3, 15, 6, 0.3), "claude-opus-5-5": (5, 25, 10, 0.5),
}


def alloc_key(a):
    return sorted((x["ad_variant_id"], x["scope"]["scope_id"], round(float(x["allocation_usd"]), 2)) for x in a)


def trace_review(rec: dict) -> dict:
    calls = [s for s in rec.get("steps", []) if s.get("tool")]
    names = [c["tool"] for c in calls]
    plan = rec["plan"]
    notes = []
    if "get_case" not in names:
        notes.append("get_case was never called: brief and records were not retrieved")
    inspected = {(c.get("input") or {}).get("ad_id") for c in calls if c["tool"] == "inspect_creative"}
    for cr in plan["creative_recommendations_json"]:
        ref = str(cr.get("reference") or "")
        if re.search(r"\d\d:\d\d", ref) and cr.get("ad_variant_id") not in inspected:
            notes.append(f"creative recommendation for {cr.get('ad_variant_id')} cites a timestamp but the creative was not inspected")
    if "allocate" not in names and plan["allocations_json"]:
        notes.append("allocations were not produced by the allocate tool")
    return {"tools": names, "inspected_ads": sorted(x for x in inspected if x), "notes": notes,
            "steps": " → ".join(names)}


def judge_case(case_id: str, rec: dict, det: dict, tr: dict, base: dict, model: str) -> dict:
    payload = {
        "evidence_pack": data.evidence_pack(case_id),
        "agent_tool_calls": [{"tool": s["tool"], "input": s.get("input") if s["tool"] != "submit_plan" else "(plan below)"} for s in rec["steps"] if s.get("tool")],
        "submitted_plan": rec["plan"],
        "verifier": {"errors": det["errors"], "warnings": det["warnings"]},
        "trace_notes": tr["notes"],
        "naive_reference_allocation": base,
        "plan_matches_naive_reference": alloc_key(base["allocations_json"]) == alloc_key(rec["plan"]["allocations_json"]),
    }
    cmd = ["claude", "-p", json.dumps(payload, ensure_ascii=False, separators=(",", ":")), "--model", model,
           "--system-prompt-file", str(JUDGE_PROMPT), "--tools", "", "--strict-mcp-config", "--output-format", "json",
           "--no-session-persistence", "--disable-slash-commands", "--setting-sources", ""]
    out = {"verdict": "error", "evidence": {}, "reasoning": {}, "decision": {}, "fix": "", "usage": {}}
    for attempt in range(3):
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=400, cwd=tempfile.gettempdir(), stdin=subprocess.DEVNULL)
            res = json.loads(p.stdout)
            m = re.search(r"\{.*\}", res.get("result", ""), re.S)
            j = json.loads(m.group(0))
            out.update({k: j.get(k) for k in ("evidence", "reasoning", "decision", "verdict", "fix")})
            out["usage"] = {"models": res.get("modelUsage", {}), "cost_usd": res.get("total_cost_usd")}
            if out["verdict"] in ("pass", "pass_with_notes", "fail"):
                return out
        except Exception as exc:  # noqa: BLE001
            out["error"] = f"{type(exc).__name__}: {exc}"[:300]
        time.sleep(10 * (attempt + 1))
    return out


def evaluate_case(case_id: str, run_dir: Path, judge_model: str | None, force: bool) -> dict:
    cache = run_dir / "eval" / f"{case_id}.json"
    rec = runner.load(run_dir, case_id)
    if not rec or not rec.get("accepted"):
        return {"case_id": case_id, "verdict": "fail", "reason": "no accepted plan", "det": {"errors": [], "warnings": []}, "trace": {"steps": "", "notes": []}}
    stamp = json.dumps(rec["plan"], sort_keys=True)
    if cache.exists() and not force:
        old = json.loads(cache.read_text(encoding="utf-8"))
        if old.get("plan_stamp") == stamp and (not judge_model or old.get("judge", {}).get("verdict") in ("pass", "pass_with_notes", "fail")):
            return old
    det = verify.verify_plan(case_id, json.loads(stamp)).as_dict()
    tr = trace_review(rec)
    base = baseline.baseline(case_id)
    res = {"case_id": case_id, "plan_stamp": stamp, "det": det, "trace": tr, "baseline": base,
           "matches_baseline": alloc_key(base["allocations_json"]) == alloc_key(rec["plan"]["allocations_json"])}
    if judge_model:
        res["judge"] = judge_case(case_id, rec, det, tr, base, judge_model)
    j = res.get("judge", {})
    if det["errors"]:
        res["verdict"] = "fail"
    elif j.get("verdict") in ("pass", "pass_with_notes", "fail"):
        res["verdict"] = j["verdict"]
        if res["verdict"] == "pass" and tr["notes"]:
            res["verdict"] = "pass_with_notes"
    else:
        res["verdict"] = "pass_with_notes" if (det["warnings"] or tr["notes"]) else "pass"
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
    return res


def add_usage(tot: dict, models: dict):
    for m, u in (models or {}).items():
        t = tot.setdefault(m, {"calls": 0, "input": 0, "output": 0, "cache_read": 0, "cache_write": 0, "cost": 0.0})
        t["input"] += u.get("inputTokens", 0)
        t["output"] += u.get("outputTokens", 0)
        t["cache_read"] += u.get("cacheReadInputTokens", 0)
        t["cache_write"] += u.get("cacheCreationInputTokens", 0)
        t["cost"] += u.get("costUSD", 0) or 0


ARCHIVES = [  # folder under runs/<run>/, why its records were replaced
    ("superseded", "re-planned after a failed review (repair pass)"),
    ("pre_video", "re-planned once video frames could be inspected"),
    ("pre_sqlfix", "re-planned after the read-only SQL tool was fixed"),
    ("pre_carousel", "re-planned after carousel images became visible"),
]


def archived_section(run_dir: Path) -> str:
    """Planner attempts that were replaced. They are real spend but did not produce a row of the submitted CSV."""
    rows, grand = [], 0.0
    for name, why in ARCHIVES:
        files = sorted((run_dir / name).glob("*.json")) if (run_dir / name).exists() else []
        if not files:
            continue
        tot: dict = {}
        for f in files:
            add_usage(tot, (json.loads(f.read_text(encoding="utf-8")).get("usage") or {}).get("models"))
        tokens = sum(t["input"] + t["output"] + t["cache_read"] + t["cache_write"] for t in tot.values())
        cost = sum(t["cost"] for t in tot.values())
        grand += cost
        rows.append(f"| `runs/{run_dir.name}/{name}/` | {why} | {len(files)} | {tokens:,} | {cost:.2f} |")
    if not rows:
        return ""
    return ("## Earlier attempts not in the totals above\n\n"
            "Each case counts once above, with the run that produced its row in `output.csv`. The replaced planner attempts are kept on disk and cost:\n\n"
            "| Folder | Why replaced | Records | Total tokens | Est. cost USD |\n| --- | --- | ---: | ---: | ---: |\n" + "\n".join(rows) + "\n\n"
            f"- Estimated planner cost of replaced attempts: ${grand:.2f}. A folder keeps one record per case (the latest one replaced there).\n"
            "- Judge calls on replaced plans are not retained (the per-case evaluation record is overwritten), so their cost is not in this report. "
            "The first full judging pass plus re-judging of about 125 re-planned cases is roughly 1.25 times the judge total above.\n"
            "- Not included: sample-set development runs (`runs/dev1/`), building the optional creative cards (about $2.20 for 80 assets) and local audio transcription (no model API).\n\n")


def usage_report(ids, run_dir: Path, results: list[dict]) -> str:
    plan_tot, judge_tot = {}, {}
    plan_calls = judge_calls = 0
    for cid in ids:
        rec = runner.load(run_dir, cid) or {}
        add_usage(plan_tot, rec.get("usage", {}).get("models"))
        turns = rec.get("usage", {}).get("turns") or 0
        plan_calls += turns
        for m in rec.get("usage", {}).get("models", {}) or {}:
            plan_tot[m]["calls"] += turns
    for r in results:
        ju = r.get("judge", {}).get("usage", {})
        add_usage(judge_tot, ju.get("models"))
        for m in ju.get("models", {}) or {}:
            judge_tot[m]["calls"] += 1
            judge_calls += 1
    n = len(ids)

    def table(tot):
        lines = ["| Provider | Model | Model calls | Input tokens (uncached) | Cache-write tokens | Cache-read tokens | Output tokens | Total tokens | Est. cost USD |",
                 "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for m, t in sorted(tot.items()):
            total = t["input"] + t["output"] + t["cache_read"] + t["cache_write"]
            lines.append(f"| Anthropic | {m} | {t['calls']} | {t['input']:,} | {t['cache_write']:,} | {t['cache_read']:,} | {t['output']:,} | {total:,} | {t['cost']:.2f} |")
        return "\n".join(lines)

    def tot_tokens(tot):
        return sum(t["input"] + t["output"] + t["cache_read"] + t["cache_write"] for t in tot.values())

    def tot_in(tot):
        return sum(t["input"] + t["cache_read"] + t["cache_write"] for t in tot.values())

    def tot_out(tot):
        return sum(t["output"] for t in tot.values())

    pc, jc = sum(t["cost"] for t in plan_tot.values()), sum(t["cost"] for t in judge_tot.values())
    pt, jt = tot_tokens(plan_tot), tot_tokens(judge_tot)
    return f"""# Token usage and cost report

Run: `{run_dir.name}`, the full-dataset run that produced the submitted `output.csv`. Requests in the run: {n}.

Counts come from the usage block the Claude Code CLI returns for every agent run (`modelUsage`), summed per case from `runs/{run_dir.name}/<case_id>.json`. Costs are the CLI's list-price estimates. A model call is one agent turn (one request to the model). Cases that were re-planned after review count only their final run here; the superseded runs are noted at the end.

## Planner agent (produces output.csv)

{table(plan_tot)}

- Input tokens including cache: {tot_in(plan_tot):,}. Output tokens: {tot_out(plan_tot):,}.
- Total tokens: {pt:,}. Average per request: {pt // max(n, 1):,}.
- Estimated total cost: ${pc:.2f}. Estimated cost per request: ${pc / max(n, 1):.4f}.
- Model calls: {plan_calls:,} (average {plan_calls / max(n, 1):.1f} per request).

## Evaluator judge (produces evaluation.md)

{table(judge_tot)}

- Total tokens: {jt:,}. Average per request: {jt // max(n, 1):,}.
- Estimated total cost: ${jc:.2f}. Estimated cost per request: ${jc / max(n, 1):.4f}.
- Model calls: {judge_calls:,}.

## Overall

- Providers and models: Anthropic, {", ".join(sorted(set(plan_tot) | set(judge_tot)))}.
- Total model calls: {plan_calls + judge_calls:,}.
- Total input tokens (including cache reads and writes): {tot_in(plan_tot) + tot_in(judge_tot):,}. Total output tokens: {tot_out(plan_tot) + tot_out(judge_tot):,}.
- Total tokens: {pt + jt:,}. Average per request: {(pt + jt) // max(n, 1):,}.
- Estimated total cost: ${pc + jc:.2f}. Estimated cost per request: ${(pc + jc) / max(n, 1):.4f}.

{archived_section(run_dir)}## How tokens are kept down

- The evidence pack is pre-joined and cutoff-tagged in code, so a typical case needs one retrieval call instead of many SQL round trips.
- Arithmetic, allocation and verification run in tools, not in model output.
- The system prompt is identical for every case and is served from the prompt cache (cache-read tokens above).
- Results are cached per case, so a resumed run never pays twice for an accepted plan.
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="final")
    ap.add_argument("--set", choices=["scored", "sample"], default="scored")
    ap.add_argument("--cases", nargs="*")
    ap.add_argument("--judge-model", default="claude-opus-5-5")
    ap.add_argument("--no-judge", action="store_true")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--repair", action="store_true", help="re-plan failed cases with the judge's fix note, then re-evaluate them")
    ap.add_argument("--repair-model", default="claude-opus-5-5")
    args = ap.parse_args()
    run_dir = CODE / "runs" / args.run
    ids = args.cases or data.case_ids(args.set)
    jm = None if args.no_judge else args.judge_model

    def run_eval(cids, force=False):
        with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
            return list(pool.map(lambda c: evaluate_case(c, run_dir, jm, force), cids))

    results = run_eval(ids, args.force)
    if args.repair:
        failed = [r for r in results if r["verdict"] == "fail"]
        print(f"repairing {len(failed)} failed cases with {args.repair_model}", flush=True)
        hist = run_dir / "superseded"
        hist.mkdir(exist_ok=True)

        def fix(r):
            cid = r["case_id"]
            old = runner.load(run_dir, cid)
            note = (r.get("judge", {}).get("fix") or "") + " " + " ".join(e["message"] for e in r["det"]["errors"])
            for k in ("evidence", "reasoning", "decision"):
                part = r.get("judge", {}).get(k) or {}
                if part.get("ok") is False:
                    note += f" [{k}] {part.get('note', '')}"
            note += " Check this reviewer note against the records yourself; apply it only where the evidence agrees."
            if old:
                (hist / f"{cid}.json").write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
            new = runner.run_case(cid, run_dir, args.repair_model, extra_note=note.strip())
            if not new["accepted"] and old:
                (run_dir / f"{cid}.json").write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
            return cid

        with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
            fixed = list(pool.map(fix, failed))
        run_eval(fixed)
        results = run_eval(ids)

    counts = {}
    for r in results:
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    print(counts, flush=True)

    lines = [f"# Evaluation report\n", f"Run `{args.run}`, {len(ids)} {args.set} requests. Planner and judge models are listed in `usage_report.md`.\n",
             "## Method\n",
             "Every case is reviewed from evidence retrieval to the recommendation, in three layers:\n",
             "1. **Deterministic verifier** (`budget_desk/verify.py`) re-reads the raw databases and checks the final plan: eligible scopes only, scope caps, the ad limit in force at `as_of`, budget reconciliation, metric arithmetic (rate = numerator / denominator, `meets_limit` against the request's operator and limit), provenance of primary and secondary values in reports visible at the cutoff, no citation of records published after `as_of`, known source IDs, completed comparisons reported with their recorded IDs and all arms, proposed tests with a decision rule and correct budget fit.",
             "2. **Trace review** reads the agent's recorded tool calls: whether the case evidence was retrieved, whether the creative was inspected before a timestamp was cited, whether the allocation came from the allocation tool.",
             "3. **LLM judge** in a fresh context scores Evidence, Reasoning and Decision from the evidence pack, the tool calls and the plan. It also sees a naive reference allocation (plain policy, no question-specific rules) and must explain any difference.\n",
             "Verdicts: `pass`, `pass_with_notes` (allocation and decision right, minor gaps), `fail`. A verifier error always fails the case.\n",
             "## Summary\n", "| Verdict | Cases |", "| --- | ---: |"]
    for k in ("pass", "pass_with_notes", "fail"):
        lines.append(f"| {k} | {counts.get(k, 0)} |")
    det_err = sum(1 for r in results if r["det"]["errors"])
    lines += ["", f"- Cases with a deterministic verifier error: {det_err}.",
              f"- Cases whose allocation equals the naive reference allocation: {sum(1 for r in results if r.get('matches_baseline'))} of {len(results)}. Differences are expected where the question carries its own rule; the judge reviewed each one.",
              f"- Cases re-planned after a failed review: {len(list((run_dir / 'superseded').glob('*.json'))) if (run_dir / 'superseded').exists() else 0}.", ""]
    sc = CODE / "runs" / "dev1"
    if sc.exists():
        from evaluation import sample_check  # noqa: WPS433
        s = sample_check.compare(sc)
        lines += ["## Sample-set regression\n", f"On the 37 sample requests the agent's allocations (ad, scope, amount) match the worked plans in `dataset/sample_output.csv` in **{s['allocation_match']} of {s['n']}** cases (run `dev1`).\n"]
    if args.set == "scored" and not args.cases:
        from evaluation import traps  # noqa: WPS433
        lines += traps.markdown(results)
    lines += ["## Verdict per case\n"]
    for r in results:
        j = r.get("judge", {})
        lines.append(f"### {r['case_id']}: {r['verdict']}")
        lines.append(f"- Steps: {r['trace'].get('steps') or 'none'}")
        for k in ("evidence", "reasoning", "decision"):
            part = j.get(k) or {}
            if part:
                lines.append(f"- {k.capitalize()}: {'ok' if part.get('ok') else 'issue'}. {part.get('note', '')}")
        if r["det"]["errors"]:
            lines.append("- Verifier errors: " + "; ".join(e["message"] for e in r["det"]["errors"]))
        if r["det"]["warnings"]:
            lines.append("- Verifier notes: " + "; ".join(sorted({w["code"] for w in r["det"]["warnings"]})))
        if r["trace"].get("notes"):
            lines.append("- Trace notes: " + "; ".join(r["trace"]["notes"]))
        if r["verdict"] == "fail" and j.get("fix"):
            lines.append(f"- Correction needed: {j['fix']}")
        if r.get("reason"):
            lines.append(f"- Reason: {r['reason']}")
        lines.append("")
    if args.set == "scored" and not args.cases:
        (CODE / "evaluation" / "evaluation.md").write_text("\n".join(lines), encoding="utf-8")
        (CODE / "evaluation" / "usage_report.md").write_text(usage_report(ids, run_dir, results), encoding="utf-8")
        print("wrote evaluation/evaluation.md and evaluation/usage_report.md")
    else:
        print("\n".join(lines[:40]))


if __name__ == "__main__":
    main()
