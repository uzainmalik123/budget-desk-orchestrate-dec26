"""Deterministic plan verification.

``verify_plan`` is used twice: inside the ``submit_plan`` tool, so the planner
can repair a plan before it is accepted, and again by the evaluator on the final
CSV rows, reading the raw databases independently of the planner's tool calls.
"""
from __future__ import annotations

import itertools
import re

from . import data

JSON_COLUMNS = [
    "allocations_json",
    "decision_metrics_json",
    "creative_recommendations_json",
    "comparisons_json",
    "evidence_refs_json",
]
COLUMNS = [
    "case_id",
    "allocations_json",
    "unallocated_budget_usd",
    "decision_metrics_json",
    "creative_recommendations_json",
    "comparisons_json",
    "evidence_refs_json",
    "rationale",
]
STATUSES = {"confirmed", "pending", "unavailable", "partial_window", "projected"}
PRIMARY_UNITS = {"cost_per_outcome": "USD", "net_value": "USD", "max_confirmed_outcomes": "count"}
TOL = 0.006


def _isnum(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _close(a, b, tol=0.011):
    return a is not None and b is not None and abs(a - b) <= tol


class Report:
    def __init__(self):
        self.errors: list[dict] = []
        self.warnings: list[dict] = []
        self.checks: list[str] = []

    def err(self, code, msg):
        self.errors.append({"code": code, "message": msg})

    def warn(self, code, msg):
        self.warnings.append({"code": code, "message": msg})

    def ok(self, name):
        self.checks.append(name)

    def as_dict(self):
        return {"errors": self.errors, "warnings": self.warnings, "checks_passed": self.checks}


def _scope_id(entry):
    sc = entry.get("scope") if isinstance(entry, dict) else None
    return sc.get("scope_id") if isinstance(sc, dict) else None


def _subset_sums(values, limit=6):
    """Sums of every non-empty subset (used to accept pooled deliveries)."""
    values = list(values)[:limit]
    for n in range(1, len(values) + 1):
        for combo in itertools.combinations(values, n):
            yield combo


def verify_plan(case_id: str, plan: dict) -> Report:
    rep = Report()
    pack = data.evidence_pack(case_id)
    req = pack["request"]
    budget = float(req["budget_usd"])
    as_of = req["as_of"]
    operator = req["secondary_operator"]
    limit = float(req["secondary_limit_pct"])
    objective = req["objective"]
    scopes = {s["scope_id"]: s for s in pack["scopes"]}
    ads = {a["ad_id"]: a for a in pack["ads"]}
    ids = data.known_ids(case_id)

    # ---- shape -------------------------------------------------------------
    for col in JSON_COLUMNS:
        v = plan.get(col)
        if not isinstance(v, list) or any(not isinstance(x, dict) for x in v):
            rep.err("shape", f"{col} must be an array of objects (use [] when empty).")
            plan[col] = []
    if not isinstance(plan.get("rationale"), str) or not plan["rationale"].strip():
        rep.err("shape", "rationale must be a non-empty string.")
    elif len(plan["rationale"]) > 900:
        rep.warn("rationale_length", f"rationale is {len(plan['rationale'])} characters; the contract asks for a brief explanation (aim under 600).")
    if not _isnum(plan.get("unallocated_budget_usd")):
        rep.err("shape", "unallocated_budget_usd must be a number.")
    if rep.errors:
        return rep
    rep.ok("json_shape")

    # ---- allocations ---------------------------------------------------------
    total = 0.0
    per_scope: dict[str, float] = {}
    per_pair: dict[tuple, float] = {}
    alloc_ok = True
    for a in plan["allocations_json"]:
        ad, sid, amt = a.get("ad_variant_id"), _scope_id(a), a.get("allocation_usd")
        if set(a) - {"ad_variant_id", "scope", "allocation_usd"}:
            rep.warn("allocation_extra_keys", f"allocation for {ad}/{sid} carries extra keys {sorted(set(a) - {'ad_variant_id', 'scope', 'allocation_usd'})}; the contract lists ad_variant_id, scope, allocation_usd.")
        if sid not in scopes:
            rep.err("unknown_scope", f"allocation scope {sid!r} is not one of this case's scopes {sorted(scopes)}.")
            alloc_ok = False
            continue
        if ad not in ads or ads[ad]["ad_source"] != "campaign":
            rep.err("unknown_ad", f"allocation ad {ad!r} is not a client ad of {req['campaign_id']}.")
            alloc_ok = False
            continue
        if not _isnum(amt) or amt <= 0:
            rep.err("bad_amount", f"allocation_usd for {ad}/{sid} must be a positive number; drop zero rows.")
            alloc_ok = False
            continue
        if abs(amt * 100 - round(amt * 100)) > 1e-6:
            rep.err("bad_amount", f"allocation_usd {amt} has sub-cent precision.")
        if not scopes[sid]["eligible"]:
            rep.err("ineligible_scope", f"{sid} is not eligible (eligible=0) and cannot be funded.")
            alloc_ok = False
        total += amt
        per_scope[sid] = per_scope.get(sid, 0) + amt
        per_pair[(sid, ad)] = per_pair.get((sid, ad), 0) + amt
    for sid, amt in per_scope.items():
        cap = scopes[sid]["max_spend_usd"]
        if cap is not None and amt > cap + TOL:
            rep.err("scope_cap", f"{sid} receives ${amt:g} but its scope cap is ${cap:g}.")
            alloc_ok = False
    for (sid, ad), amt in per_pair.items():
        for lim in scopes[sid]["ad_limits"]:
            if lim["ad_id"] == ad and lim["state"] == "in_force" and lim["max_spend_usd"] is not None and amt > lim["max_spend_usd"] + TOL:
                rep.err("ad_limit", f"{ad} in {sid} receives ${amt:g} but {lim['limit_id']} (in force at as_of) caps it at ${lim['max_spend_usd']:g}.")
                alloc_ok = False
    if total > budget + TOL:
        rep.err("over_budget", f"allocations total ${total:g}, above the ${budget:g} budget.")
        alloc_ok = False
    unalloc = plan["unallocated_budget_usd"]
    if abs((budget - total) - unalloc) > TOL:
        rep.err("reconcile", f"unallocated_budget_usd must equal budget minus allocations: {budget:g} - {total:g} = {budget - total:g}, got {unalloc:g}.")
        alloc_ok = False
    if unalloc < -TOL:
        rep.err("reconcile", "unallocated_budget_usd is negative.")
    if alloc_ok:
        rep.ok("allocations_within_eligibility_caps_limits_budget")

    # ---- funded placements need a confirmed, passing record --------------------
    deliveries = {}
    for s in pack["scopes"]:
        for d in s["deliveries"]:
            deliveries.setdefault((s["scope_id"], d["ad_id"]), []).append(d)
    for (sid, ad), amt in per_pair.items():
        ds = deliveries.get((sid, ad), [])
        if not ds:
            rep.warn("funded_without_delivery", f"{ad} is funded in {sid} but has no delivery there. Fund only where the evidence supports it, or explain the transfer in the rationale.")
            continue
        passing = any(
            sr["visibility"] == "visible" and sr["is_request_metric"] and sr["numerator"] is not None and sr["denominator"]
            and data.meets(data.rate_pct(sr["numerator"], sr["denominator"]), operator, limit)
            for d in ds for sr in d["secondary_reports"]
        )
        if not passing:
            rep.warn("funded_without_passing_secondary", f"{ad} in {sid} is funded but no secondary report visible at {as_of} shows a confirmed pass on {req['secondary_metric']} {operator} {limit:g}%.")
        confirmed = any(o["visibility"] == "visible" and o["is_success_event"] and o["count"] for d in ds for o in d["outcome_reports"])
        if not confirmed:
            rep.warn("funded_without_confirmed_outcome", f"{ad} in {sid} is funded but has no confirmed, non-zero qualifying outcome visible at {as_of}.")

    # ---- decision metrics ----------------------------------------------------------
    dm_ok = True
    seen_pairs = set()
    for m in plan["decision_metrics_json"]:
        ad, sid = m.get("ad_variant_id"), _scope_id(m)
        label = f"decision_metrics {ad}/{sid}"
        if sid not in scopes and ids.get(sid, {}).get("kind") != "peer_scope":
            rep.err("unknown_scope", f"{label}: unknown scope.")
            dm_ok = False
            continue
        if ad not in ads:
            rep.err("unknown_ad", f"{label}: unknown ad.")
            dm_ok = False
            continue
        seen_pairs.add((sid, ad))
        pri, sec = m.get("primary"), m.get("secondary")
        if not isinstance(pri, dict) or not isinstance(sec, dict):
            rep.err("shape", f"{label}: needs primary and secondary objects.")
            dm_ok = False
            continue
        for part, name in ((pri, "primary"), (sec, "secondary")):
            for k in ("name", "value", "unit", "status"):
                if k not in part:
                    rep.err("shape", f"{label}: {name}.{k} is required (value may be null).")
                    dm_ok = False
            if part.get("status") not in STATUSES:
                rep.err("status", f"{label}: {name}.status must be one of {sorted(STATUSES)}.")
                dm_ok = False
            if part.get("value") is None and part.get("status") == "confirmed":
                rep.err("status", f"{label}: {name} is confirmed but has a null value.")
                dm_ok = False
            if part.get("value") is not None and part.get("status") in ("pending", "unavailable"):
                rep.err("status", f"{label}: {name} is {part.get('status')} but carries a value; use null.")
                dm_ok = False
        for k in ("operator", "limit", "meets_limit"):
            if k not in sec:
                rep.err("shape", f"{label}: secondary.{k} is required.")
                dm_ok = False
        if sec.get("operator") != operator or not _isnum(sec.get("limit")) or abs(sec["limit"] - limit) > 1e-9:
            rep.err("limit", f"{label}: secondary operator/limit must be the request's {operator} {limit:g}.")
            dm_ok = False
        sval = sec.get("value")
        if _isnum(sval):
            num, den = sec.get("numerator"), sec.get("denominator")
            exact = data.rate_pct(num, den) if _isnum(num) and _isnum(den) and den else None
            if exact is not None and not _close(round(exact, 2), sval, 0.006):
                rep.err("secondary_value", f"{label}: secondary value {sval} does not equal numerator/denominator = {round(exact, 2)}.")
                dm_ok = False
            expect = data.meets(exact if exact is not None else sval, operator, limit)
            if sec.get("status") in ("confirmed", "partial_window", "projected") and sec.get("meets_limit") is not expect and sec.get("status") == "confirmed":
                rep.err("meets_limit", f"{label}: meets_limit should be {str(expect).lower()} for {sval}% against {operator} {limit:g}%.")
                dm_ok = False
        elif sec.get("meets_limit") is not None:
            rep.err("meets_limit", f"{label}: meets_limit must be null when the secondary value is not established.")
            dm_ok = False
        # value provenance against visible snapshots (pooled deliveries allowed)
        ds = deliveries.get((sid, ad), [])
        if ds and sec.get("status") == "confirmed" and _isnum(sval):
            snaps = [(sr["numerator"], sr["denominator"]) for d in ds for sr in d["secondary_reports"]
                     if sr["visibility"] == "visible" and sr["numerator"] is not None and sr["denominator"]]
            cands = {round(100 * sum(n for n, _ in c) / sum(dd for _, dd in c), 2) for c in _subset_sums(snaps)}
            if cands and not any(_close(sval, c, 0.006) for c in cands):
                rep.warn("secondary_provenance", f"{label}: secondary value {sval} matches no secondary report visible at {as_of} (candidates {sorted(cands)[:6]}).")
        if ds and pri.get("status") == "confirmed" and _isnum(pri.get("value")) and pri.get("name") in ("cost_per_outcome", "max_confirmed_outcomes"):
            counts = [(d["spend_usd"], o["count"]) for d in ds for o in d["outcome_reports"]
                      if o["visibility"] == "visible" and o["is_success_event"] and o["count"] is not None]
            cands = set()
            for c in _subset_sums(counts):
                q = sum(x for _, x in c)
                if pri["name"] == "max_confirmed_outcomes":
                    cands.add(float(q))
                elif q:
                    cands.add(round(sum(x for x, _ in c) / q, 2))
            if cands and not any(_close(pri["value"], c, 0.006) for c in cands):
                rep.warn("primary_provenance", f"{label}: primary value {pri['value']} matches no qualifying-outcome report visible at {as_of} (candidates {sorted(cands)[:6]}).")
        if pri.get("name") in PRIMARY_UNITS and pri.get("unit") != PRIMARY_UNITS[pri["name"]]:
            rep.warn("primary_unit", f"{label}: unit for {pri['name']} is normally {PRIMARY_UNITS[pri['name']]}.")
        if pri.get("name") != objective:
            rep.warn("primary_name", f"{label}: primary.name is {pri.get('name')!r}; the request objective is {objective!r}.")
        if sec.get("name") != req["secondary_metric"]:
            rep.warn("secondary_name", f"{label}: secondary.name is {sec.get('name')!r}; the request metric is {req['secondary_metric']!r}.")
    for pair in per_pair:
        if pair not in seen_pairs:
            rep.err("missing_metrics", f"funded placement {pair[1]}/{pair[0]} has no decision_metrics entry.")
            dm_ok = False
    if not plan["decision_metrics_json"]:
        rep.err("missing_metrics", "decision_metrics_json is empty; report the primary and secondary metrics for each ad and placement that affects the decision.")
        dm_ok = False
    for (sid, ad), ds in deliveries.items():
        if scopes[sid]["eligible"] and (sid, ad) not in seen_pairs:
            rep.warn("metrics_coverage", f"{ad} ran in eligible {sid} but has no decision_metrics entry.")
    if dm_ok:
        rep.ok("decision_metrics_consistent")

    # ---- comparisons ------------------------------------------------------------------
    comps = {c["comparison_id"]: c for c in pack["comparisons"]}
    cmp_ok = True
    for c in plan["comparisons_json"]:
        st = c.get("status")
        for k in ("arms", "varied", "held_fixed"):
            v = c.get(k)
            if not isinstance(v, list) or not v or any(not isinstance(x, str) for x in v):
                rep.err("comparison_shape", f"comparison {c.get('comparison_id')}: {k} must be a non-empty list of strings.")
                cmp_ok = False
        if st == "analyzed":
            cid = c.get("comparison_id")
            if cid not in comps:
                rep.err("comparison_id", f"analyzed comparison {cid!r} is not a recorded comparison for this case ({sorted(comps)}).")
                cmp_ok = False
                continue
            if comps[cid]["visibility"] != "visible":
                rep.err("comparison_after_cutoff", f"{cid} was not reported by {as_of}; it is not a completed comparison for this decision.")
                cmp_ok = False
            arm_ids = {a["arm_id"] for a in comps[cid]["arms"]}
            if isinstance(c.get("arms"), list) and set(c["arms"]) != arm_ids:
                rep.err("comparison_arms", f"{cid}: arms must be the recorded arm IDs {sorted(arm_ids)} (report every arm).")
                cmp_ok = False
            if not isinstance(c.get("finding"), str) or not c["finding"].strip():
                rep.err("comparison_shape", f"{cid}: analyzed comparison needs a finding.")
                cmp_ok = False
        elif st == "proposed":
            if c.get("comparison_id") is not None:
                rep.err("comparison_id", "a proposed comparison must use a null comparison_id.")
                cmp_ok = False
            if not isinstance(c.get("decision_rule"), str) or not c["decision_rule"].strip():
                rep.err("comparison_shape", "a proposed comparison needs a decision_rule.")
                cmp_ok = False
            est, avail = c.get("estimated_cost_usd"), c.get("available_for_test_usd")
            if _isnum(est) and _isnum(avail):
                if c.get("fits_budget") is not (est <= avail + TOL):
                    rep.err("test_budget", f"fits_budget must be {str(est <= avail + TOL).lower()}: estimated ${est:g} against ${avail:g} available.")
                    cmp_ok = False
                if abs(avail - unalloc) > TOL:
                    rep.warn("test_budget", f"available_for_test_usd is ${avail:g} but the budget left after rollout (unallocated_budget_usd) is ${unalloc:g}.")
            elif "fits_budget" in c and (not _isnum(est) or not _isnum(avail)):
                rep.err("test_budget", "fits_budget needs estimated_cost_usd and available_for_test_usd.")
                cmp_ok = False
            if "fits_deadline" in c and not isinstance(c["fits_deadline"], bool) and c["fits_deadline"] is not None:
                rep.err("test_deadline", "fits_deadline must be true, false or null.")
                cmp_ok = False
        else:
            rep.err("comparison_shape", "comparison status must be 'analyzed' or 'proposed'.")
            cmp_ok = False
    for cid, c in comps.items():
        if c["visibility"] == "visible" and not any(x.get("comparison_id") == cid for x in plan["comparisons_json"]):
            rep.warn("comparison_unused", f"{cid} is a completed comparison in this case but comparisons_json does not report it. Report both arms when it is relevant.")
    if cmp_ok:
        rep.ok("comparisons_well_formed")

    # ---- creative recommendations --------------------------------------------------------
    cr_ok = True
    for c in plan["creative_recommendations_json"]:
        if "ad_variant_id" not in c or (c["ad_variant_id"] is not None and c["ad_variant_id"] not in ads):
            rep.err("creative_shape", f"creative recommendation ad_variant_id {c.get('ad_variant_id')!r} must be a campaign ad ID or null for a new idea.")
            cr_ok = False
        for k in ("element", "proposed_change"):
            if not isinstance(c.get(k), str) or not c[k].strip():
                rep.err("creative_shape", f"creative recommendation needs a non-empty {k}.")
                cr_ok = False
        if not c.get("reference"):
            rep.warn("creative_reference", "creative recommendation has no reference (timestamp, image detail, or exact line of copy).")
        if c.get("source_id") and c["source_id"] not in ids:
            rep.err("unknown_source", f"creative recommendation source_id {c['source_id']!r} is unknown.")
            cr_ok = False
    if cr_ok:
        rep.ok("creative_recommendations_well_formed")

    # ---- evidence refs -----------------------------------------------------------------------
    ev_ok = True
    cited = []
    for e in plan["evidence_refs_json"]:
        sid = e.get("source_id")
        cited.append(sid)
        if not isinstance(e.get("detail"), str) or not e["detail"].strip():
            rep.err("evidence_shape", f"evidence ref {sid!r} needs a detail.")
            ev_ok = False
        if sid not in ids:
            rep.err("unknown_source", f"evidence source_id {sid!r} is not a record available to this case.")
            ev_ok = False
            continue
        info = ids[sid]
        if info["date"] and info["date"] > as_of and info["kind"] != "delivery":
            rep.err("after_cutoff", f"{sid} was published {info['date']}, after as_of {as_of}. It did not exist for this decision; remove it and any claim that depends on it.")
            ev_ok = False
    if case_id not in cited:
        rep.err("evidence_shape", f"evidence_refs_json must cite the request itself ({case_id}) for budget and limit.")
        ev_ok = False
    for (sid, ad) in per_pair:
        if sid not in cited:
            rep.warn("evidence_coverage", f"funded scope {sid} is not cited in evidence_refs_json.")
    if not any(ids.get(s, {}).get("kind") in ("outcome_report", "secondary_report") for s in cited):
        rep.warn("evidence_coverage", "no outcome or secondary report is cited.")
    for c in plan["comparisons_json"]:
        if c.get("status") == "analyzed" and c.get("comparison_id") not in cited:
            rep.warn("evidence_coverage", f"{c.get('comparison_id')} is analyzed but not cited in evidence_refs_json.")
    if ev_ok:
        rep.ok("evidence_refs_known_and_within_cutoff")

    # ---- text hygiene -------------------------------------------------------------------------
    text = " ".join([plan["rationale"]] + [str(e.get("detail", "")) for e in plan["evidence_refs_json"]])
    for m in set(re.findall(r"\b(?:outcome-report|secondary-report|ad-limit|video-segment|ab-test|delivery|scope)_\d+\b", text)):
        if m not in ids:
            rep.warn("unknown_id_in_text", f"text mentions {m}, which is not a record of this case.")
    return rep
