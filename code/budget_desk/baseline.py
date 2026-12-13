"""A deliberately simple reference allocation, used only by the evaluator.

It applies the plain policy (eligible scope, confirmed outcome, confirmed pass on the
secondary limit, rank by the objective, fill under caps) to the latest visible
snapshots. It ignores question-specific rules, so a difference from the agent's plan is
not an error by itself; it tells the judge where to look.
"""
from __future__ import annotations

from . import data, tools


def baseline(case_id: str) -> dict:
    pack = data.evidence_pack(case_id)
    req = pack["request"]
    obj = req["objective"]
    value = float(req["outcome_value_usd"]) if req.get("outcome_value_usd") else None
    incentive = float(req["incentive_cost_usd"]) if req.get("incentive_cost_usd") else 0.0
    cands = []
    for s in pack["scopes"]:
        if not s["eligible"]:
            continue
        for d in s["deliveries"]:
            c = d["current"]
            if c["primary_status"] != "confirmed" or not c["qualifying_outcomes"] or c["meets_limit"] is not True:
                continue
            q, spend = c["qualifying_outcomes"], d["spend_usd"]
            if obj == "net_value" and value is not None:
                score = (q * (value - incentive) - spend) / spend
                if score <= 0:
                    continue
            else:
                score = q / spend
            cands.append((score, {"ad_id": d["ad_id"], "scope_id": s["scope_id"]}))
    cands.sort(key=lambda x: -x[0])
    res = tools.allocate(case_id, [c for _, c in cands])
    return {"allocations_json": res["allocations_json"], "unallocated_budget_usd": res["unallocated_budget_usd"]}
