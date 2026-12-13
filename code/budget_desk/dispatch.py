"""In-process tool dispatch for one case.

The MCP server (mcp_server.py) serves the planner's tools to the Claude Code CLI
over stdio, one process per case. The SDK backend (sdk_backend.py) runs the same
tools inside the runner process, several cases at a time, so it needs a
dispatcher that carries the case and the submit counter explicitly instead of
reading them from process globals.

Both paths call the same functions in tools.py and data.py and return the same
MCP-style content blocks.
"""
from __future__ import annotations

import json

from . import data, tools

MAX_SUBMITS = 5


def _text(obj) -> list[dict]:
    return [{"type": "text", "text": json.dumps(obj, ensure_ascii=False, separators=(",", ":"))}]


class CaseTools:
    """The planner's seven tools bound to one case."""

    def __init__(self, case_id: str, max_submits: int = MAX_SUBMITS):
        self.case_id = case_id
        self.max_submits = max_submits
        self.submits = 0
        self.accepted: dict | None = None  # {"plan", "warnings", "submits"} once a plan is accepted

    def call(self, name: str, args: dict) -> list[dict]:
        args = args or {}
        if name == "get_case":
            return _text(data.evidence_pack(self.case_id))
        if name == "query_performance":
            return _text(tools.query(args.get("sql", "")))
        if name == "get_peer_evidence":
            req = data.requests()[self.case_id]
            return _text(data.peer_evidence(req["campaign_id"], req["as_of"]))
        if name == "inspect_creative":
            return tools.inspect_creative(args.get("ad_id", ""), args.get("start_ms"), args.get("end_ms"),
                                          args.get("frames") or 6, bool(args.get("look")))
        if name == "calc":
            return _text(tools.calc(args.get("expressions") or []))
        if name == "allocate":
            return _text(tools.allocate(self.case_id, args.get("candidates") or [], args.get("budget")))
        if name == "submit_plan":
            plan = args.get("plan")
            if isinstance(plan, str):
                try:
                    plan = json.loads(plan)
                except json.JSONDecodeError as exc:
                    return _text({"accepted": False, "errors": [{"code": "shape", "message": f"plan is not valid JSON: {exc}"}]})
            if self.accepted:
                return _text({"accepted": True, "message": "A plan is already recorded for this case. Stop."})
            self.submits += 1
            res = tools.submit_plan(self.case_id, plan or {}, bool(args.get("confirm_warnings")))
            if res["accepted"]:
                self.accepted = {"plan": res["plan"], "warnings": res["warnings"], "submits": self.submits}
                return _text({"accepted": True, "warnings": res["warnings"], "message": "Plan recorded. Reply with one line and stop."})
            if self.submits >= self.max_submits:
                res["next"] = "Submission limit reached. Stop."
            return _text(res)
        return _text({"error": f"unknown tool {name}"})
