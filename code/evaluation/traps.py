"""Label each request with the trap families it contains, from the records alone.

The labels are computed from the evidence pack and the question text; no model
is involved and the agent's plan is never read. The evaluation report uses them
to break verdicts down per trap family, so a weak spot shows up as a low pass
rate on one row instead of being averaged away.

    python3 code/evaluation/traps.py            # print the label counts for the scored set
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from budget_desk import data  # noqa: E402

# (label, what it means). Order is the order of the report table.
FAMILIES = [
    ("ineligible_scope_with_results", "A scope with eligible=0 has deliveries, so its numbers can look best"),
    ("evidence_after_cutoff", "An outcome, secondary or segment report is dated after as_of"),
    ("limit_after_cutoff_or_next_window", "An ad limit was published after as_of or takes effect after it"),
    ("superseded_snapshot", "A delivery has more than one visible report of the qualifying outcome or of the request's secondary metric"),
    ("measurement_note", "A visible outcome report carries a note: placeholder, incomplete window, review still open"),
    ("limit_versions", "One scope and ad has several ad-limit versions"),
    ("zero_or_unit_capacity", "A scope cap or ad limit of zero, or a limit expressed in remaining units"),
    ("uncapped_eligible_scope", "An eligible scope has no scope cap"),
    ("pending_result", "The latest visible qualifying outcome or secondary count is still pending"),
    ("boundary_rate", "A visible secondary rate sits exactly on the limit"),
    ("secondary_limit_failed", "An eligible delivery has a confirmed secondary rate that breaks the limit"),
    ("per_ad_economics", "The request states a value, contribution or incentive per ad or unit"),
    ("completed_comparison", "A comparison was fully reported by as_of"),
    ("creative_must_be_seen", "Video segment metrics exist, or the question asks about footage, framing or copy"),
    ("test_feasibility", "The question gives a test price, fee, daily volume or result date"),
    ("peer_benchmark", "The campaign has peer deliveries that could be mistaken for a benchmark"),
]
LABELS = [k for k, _ in FAMILIES]

_NOTE = re.compile(r"placeholder|incomplete|still open|planning|deck|provisional|not final|dashboard", re.I)
_ECON = re.compile(r"\$\s?\d[\d,.]*\s+(?:per|for each)\b|contribution|incentive|signed value|net value|margin per", re.I)
_CREATIVE = re.compile(r"footage|framing|frame|crop|clip|cut\b|caption|headline|thumbnail|opening|seconds?\b|creative|copy\b|visual|image", re.I)
_TEST = re.compile(r"\b(?:test|pilot|experiment|trial|holdout)\b", re.I)
_TEST_TERMS = re.compile(r"per arm|each arm|one-time|setup fee|per day|recipients|result(?:s)? (?:by|on|date)|read ?out|\$\s?\d", re.I)


def labels(case_id: str) -> list[str]:
    pack = data.evidence_pack(case_id)
    req = pack["request"]
    q = req["question"] or ""
    op, limit = req["secondary_operator"], float(req["secondary_limit_pct"])
    got: set[str] = set()
    for s in pack["scopes"]:
        if not s["eligible"] and s["deliveries"]:
            got.add("ineligible_scope_with_results")
        if s["eligible"] and s["max_spend_usd"] is None:
            got.add("uncapped_eligible_scope")
        if s["eligible"] and s["max_spend_usd"] == 0:
            got.add("zero_or_unit_capacity")
        per_ad: dict[str, int] = {}
        for lim in s["ad_limits"]:
            per_ad[lim["ad_id"]] = per_ad.get(lim["ad_id"], 0) + 1
            if lim["state"] in ("after_cutoff", "not_yet_effective"):
                got.add("limit_after_cutoff_or_next_window")
            if lim["max_spend_usd"] == 0 or lim["remaining_capacity"] is not None:
                got.add("zero_or_unit_capacity")
        if any(n > 1 for n in per_ad.values()):
            got.add("limit_versions")
        for d in s["deliveries"]:
            vis_out = [o for o in d["outcome_reports"] if o["visibility"] == "visible"]
            vis_sec = [o for o in d["secondary_reports"] if o["visibility"] == "visible" and o["is_request_metric"]]
            if any(o["visibility"] != "visible" for o in d["outcome_reports"] + d["secondary_reports"] + d["video_segments"]):
                got.add("evidence_after_cutoff")
            if sum(o["is_success_event"] for o in vis_out) > 1 or len(vis_sec) > 1:
                got.add("superseded_snapshot")
            if any(o["measurement_definition"] and _NOTE.search(o["measurement_definition"]) for o in vis_out):
                got.add("measurement_note")
            cur = d["current"]
            if cur["primary_status"] == "pending" or cur["secondary_status"] == "pending":
                got.add("pending_result")
            for o in vis_sec:
                if o["numerator"] is not None and o["denominator"] and o["numerator"] * 100 == limit * o["denominator"]:
                    got.add("boundary_rate")
            if s["eligible"] and cur["secondary_status"] == "confirmed" and cur["meets_limit"] is False:
                got.add("secondary_limit_failed")
            if d["video_segments"]:
                got.add("creative_must_be_seen")
    for c in pack["comparisons"]:
        if c["visibility"] == "visible":
            got.add("completed_comparison")
    if req.get("outcome_value_usd") or req.get("incentive_cost_usd") or _ECON.search(q):
        got.add("per_ad_economics")
    if _CREATIVE.search(q):
        got.add("creative_must_be_seen")
    if _TEST.search(q) and _TEST_TERMS.search(q):
        got.add("test_feasibility")
    if data.peer_evidence(req["campaign_id"], req["as_of"]):
        got.add("peer_benchmark")
    return [k for k in LABELS if k in got]


def breakdown(results: list[dict]) -> list[dict]:
    """Verdict counts per trap family. ``results`` are evaluator records with case_id and verdict."""
    rows = {k: {"label": k, "cases": 0, "pass": 0, "pass_with_notes": 0, "fail": 0, "failed_cases": []} for k in LABELS}
    for r in results:
        for k in labels(r["case_id"]):
            row = rows[k]
            row["cases"] += 1
            row[r["verdict"]] = row.get(r["verdict"], 0) + 1
            if r["verdict"] == "fail":
                row["failed_cases"].append(r["case_id"])
    return [rows[k] for k in LABELS]


def markdown(results: list[dict]) -> list[str]:
    desc = dict(FAMILIES)
    lines = ["## Verdicts by trap family\n",
             "Each request is labelled from its records and question text (`evaluation/traps.py`, no model involved); most requests carry several labels, so rows overlap. "
             "Accuracy here is the judge's verdict, not ground truth: a row with a low pass rate is where to read the per-case entries first.\n",
             "| Trap family | What the label means | Cases | Pass | Pass with notes | Fail | Not failed | Failed cases |",
             "| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |"]
    for row in breakdown(results):
        n = row["cases"]
        ok = f"{100 * (n - row['fail']) / n:.1f}%" if n else "n/a"
        lines.append(f"| `{row['label']}` | {desc[row['label']]} | {n} | {row['pass']} | {row['pass_with_notes']} | {row['fail']} | {ok} | "
                     f"{', '.join(row['failed_cases']) or 'none'} |")
    lines.append("")
    return lines


if __name__ == "__main__":
    ids = data.case_ids(sys.argv[1] if len(sys.argv) > 1 else "scored")
    counts = {k: 0 for k in LABELS}
    for cid in ids:
        for k in labels(cid):
            counts[k] += 1
    for k in LABELS:
        print(f"{counts[k]:4d}  {k}")
    print(f"{len(ids):4d}  requests")
