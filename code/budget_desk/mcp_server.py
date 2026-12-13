"""Minimal MCP stdio server exposing the planner's tools for one case.

Standard library only. The case is fixed by the BUDGET_DESK_CASE environment
variable, so the planner cannot wander into another request's evidence by
accident. Every tool call is appended to BUDGET_DESK_TRACE as one JSON line.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from budget_desk import data, tools  # noqa: E402

CASE = os.environ.get("BUDGET_DESK_CASE", "")
TRACE = os.environ.get("BUDGET_DESK_TRACE")
OUT = os.environ.get("BUDGET_DESK_OUT")
MAX_SUBMITS = int(os.environ.get("BUDGET_DESK_MAX_SUBMITS", "5"))
_state = {"submits": 0}

PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "allocations_json": {"type": "array", "items": {"type": "object"}},
        "unallocated_budget_usd": {"type": "number"},
        "decision_metrics_json": {"type": "array", "items": {"type": "object"}},
        "creative_recommendations_json": {"type": "array", "items": {"type": "object"}},
        "comparisons_json": {"type": "array", "items": {"type": "object"}},
        "evidence_refs_json": {"type": "array", "items": {"type": "object"}},
        "rationale": {"type": "string"},
    },
    "required": ["allocations_json", "unallocated_budget_usd", "decision_metrics_json", "creative_recommendations_json",
                 "comparisons_json", "evidence_refs_json", "rationale"],
}

TOOLS = [
    {
        "name": "get_case",
        "description": "Retrieve the request, the client's campaign brief, and the full evidence pack for this case: scopes with eligibility and caps, ad limits with their state at as_of, deliveries, every outcome and secondary report tagged visible or after_cutoff, completed comparisons, video segment metrics, and the campaign's ad catalog. Call this first.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "query_performance",
        "description": "Run one read-only SQL SELECT across the dataset tables: case_scopes, ad_limits, ads, delivery_report, outcome_reports, secondary_reports, ab_tests, video_segment_metrics. Use for anything the evidence pack does not pre-join. Rows are raw: apply the as_of cutoff yourself (reported_on <= as_of).",
        "inputSchema": {"type": "object", "properties": {"sql": {"type": "string"}}, "required": ["sql"]},
    },
    {
        "name": "get_peer_evidence",
        "description": "Peer (competitor) deliveries tied to this campaign's peer ads, with their scopes and reports. Peer results are a benchmark only when goal, audience and measurement window are comparable.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "inspect_creative",
        "description": "Look at what viewers saw. Returns the ad's copy and CTA plus its still image, or frames sampled from its video. For video pass start_ms/end_ms to sample a window (for example the played window from video_segments, or a narrower range to pin down a timestamp) and frames (1-10). Timestamps are from the start of the linked original video. When a machine transcript of the clip's audio exists, the lines spoken inside the window are returned with their timestamps.",
        "inputSchema": {"type": "object", "properties": {
            "ad_id": {"type": "string"}, "start_ms": {"type": "integer"}, "end_ms": {"type": "integer"}, "frames": {"type": "integer"},
            "look": {"type": "boolean", "description": "Return the pixels even when a cached creative card exists."}},
            "required": ["ad_id"]},
    },
    {
        "name": "calc",
        "description": "Evaluate arithmetic exactly. Pass a list of expressions, e.g. [\"1340.64/280\", \"100*82/1025 <= 8\", \"floor(125*19/80)\"]. Supports + - * / // % **, comparisons, floor, ceil, round, min, max, abs, sum.",
        "inputSchema": {"type": "object", "properties": {"expressions": {"type": "array", "items": {"type": "string"}}}, "required": ["expressions"]},
    },
    {
        "name": "allocate",
        "description": "Fill the budget in your priority order. Pass candidates as an ordered list of {ad_id, scope_id, cap_usd?}; include only placements you have decided are fundable. The tool applies eligibility, the scope cap, the ad limit in force at as_of, and the remaining budget, and returns allocations_json and unallocated_budget_usd. Use cap_usd for a ceiling the data tables do not encode (for example unit capacity converted to dollars, or a fixed block price).",
        "inputSchema": {"type": "object", "properties": {
            "candidates": {"type": "array", "items": {"type": "object", "properties": {
                "ad_id": {"type": "string"}, "scope_id": {"type": "string"}, "cap_usd": {"type": "number"}}, "required": ["ad_id", "scope_id"]}},
            "budget": {"type": "number"}}, "required": ["candidates"]},
    },
    {
        "name": "submit_plan",
        "description": "Submit the final plan for this case. The plan is verified against the raw records: eligibility, caps, ad limits, budget reconciliation, metric arithmetic, cutoff, source IDs, comparison and test fields. If it is not accepted, fix what is listed and submit again. Set confirm_warnings=true only when resubmitting after you reviewed the warnings.",
        "inputSchema": {"type": "object", "properties": {"plan": PLAN_SCHEMA, "confirm_warnings": {"type": "boolean"}}, "required": ["plan"]},
    },
]


def _log(name, args, result_text, ms):
    if not TRACE:
        return
    with open(TRACE, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"t": round(time.time(), 3), "tool": name, "args": args, "ms": ms,
                             "result": result_text if len(result_text) <= 6000 else result_text[:6000] + f"... [{len(result_text)} chars]"},
                            ensure_ascii=False) + "\n")


def _text(obj) -> list[dict]:
    return [{"type": "text", "text": json.dumps(obj, ensure_ascii=False, separators=(",", ":"))}]


def call_tool(name: str, args: dict) -> list[dict]:
    if name == "get_case":
        return _text(data.evidence_pack(CASE))
    if name == "query_performance":
        return _text(tools.query(args.get("sql", "")))
    if name == "get_peer_evidence":
        req = data.requests()[CASE]
        return _text(data.peer_evidence(req["campaign_id"], req["as_of"]))
    if name == "inspect_creative":
        return tools.inspect_creative(args.get("ad_id", ""), args.get("start_ms"), args.get("end_ms"), args.get("frames") or 6,
                                      bool(args.get("look")))
    if name == "calc":
        return _text(tools.calc(args.get("expressions") or []))
    if name == "allocate":
        return _text(tools.allocate(CASE, args.get("candidates") or [], args.get("budget")))
    if name == "submit_plan":
        plan = args.get("plan")
        if isinstance(plan, str):
            try:
                plan = json.loads(plan)
            except json.JSONDecodeError as exc:
                return _text({"accepted": False, "errors": [{"code": "shape", "message": f"plan is not valid JSON: {exc}"}]})
        _state["submits"] += 1
        res = tools.submit_plan(CASE, plan or {}, bool(args.get("confirm_warnings")))
        if res["accepted"]:
            if OUT:
                Path(OUT).write_text(json.dumps({"plan": res["plan"], "warnings": res["warnings"], "submits": _state["submits"]}, ensure_ascii=False), encoding="utf-8")
            return _text({"accepted": True, "warnings": res["warnings"], "message": "Plan recorded. Reply with one line and stop."})
        if _state["submits"] >= MAX_SUBMITS:
            res["next"] = "Submission limit reached. Stop."
        return _text(res)
    return _text({"error": f"unknown tool {name}"})


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        mid, method = msg.get("id"), msg.get("method")
        if method == "initialize":
            result = {"protocolVersion": msg.get("params", {}).get("protocolVersion", "2024-11-05"),
                      "capabilities": {"tools": {}}, "serverInfo": {"name": "budget-desk", "version": "1.0.0"}}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            p = msg.get("params", {})
            t0 = time.time()
            try:
                content = call_tool(p.get("name", ""), p.get("arguments") or {})
                result = {"content": content, "isError": False}
            except Exception as exc:  # noqa: BLE001 - surface to the model, keep serving
                content = _text({"error": f"{type(exc).__name__}: {exc}"})
                result = {"content": content, "isError": True}
            logged = " ".join(c["text"] if c["type"] == "text" else "[image]" for c in content)
            try:
                _log(p.get("name", ""), p.get("arguments") or {}, logged, int((time.time() - t0) * 1000))
            except OSError:
                pass
        elif method == "ping":
            result = {}
        elif mid is None:
            continue  # notification
        else:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "method not found"}}) + "\n")
            sys.stdout.flush()
            continue
        if mid is not None:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": mid, "result": result}, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
