"""Unit tests for the deterministic plan verifier (budget_desk/verify.py).

    python3 -m unittest discover -s code/tests -v

The 37 worked plans in dataset/sample_output.csv are the known-good fixtures:
the verifier must accept every one, and must reject each of them once a single
rule is broken on purpose.
"""
from __future__ import annotations

import copy
import csv
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from budget_desk import data, verify  # noqa: E402


def load_gold() -> dict[str, dict]:
    out = {}
    with open(data.DATASET_DIR / "sample_output.csv", newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            plan = {c: json.loads(r[c]) for c in verify.JSON_COLUMNS}
            plan["unallocated_budget_usd"] = float(r["unallocated_budget_usd"])
            plan["rationale"] = r["rationale"]
            plan["case_id"] = r["case_id"]
            out[r["case_id"]] = plan
    return out


GOLD = load_gold()


def codes(rep):
    return {e["code"] for e in rep.errors}


def check(case_id, plan):
    return verify.verify_plan(case_id, copy.deepcopy(plan))


class WorkedPlans(unittest.TestCase):
    def test_every_worked_plan_passes_with_no_errors(self):
        self.assertEqual(len(GOLD), 37)
        for cid, plan in GOLD.items():
            rep = check(cid, plan)
            self.assertEqual(rep.errors, [], cid)
            self.assertIn("allocations_within_eligibility_caps_limits_budget", rep.checks, cid)

    def test_verifier_does_not_mutate_a_valid_plan(self):
        cid, plan = next(iter(GOLD.items()))
        before = copy.deepcopy(plan)
        verify.verify_plan(cid, plan)
        self.assertEqual(plan, before)


class Mutations(unittest.TestCase):
    """Break one rule in a known-good plan; the matching error code must appear."""

    @classmethod
    def setUpClass(cls):
        cls.funded = {c: p for c, p in GOLD.items() if p["allocations_json"]}
        cls.packs = {c: data.evidence_pack(c) for c in GOLD}

    def funded_case(self, pred=lambda cid, plan, pack: True):
        for cid, plan in self.funded.items():
            if pred(cid, plan, self.packs[cid]):
                return cid, copy.deepcopy(plan)
        self.skipTest("no worked plan matches this mutation")

    def test_budget_must_reconcile(self):
        cid, plan = self.funded_case()
        plan["unallocated_budget_usd"] += 1
        self.assertIn("reconcile", codes(check(cid, plan)))

    def test_over_budget(self):
        cid, plan = self.funded_case()
        budget = float(self.packs[cid]["request"]["budget_usd"])
        plan["allocations_json"][0]["allocation_usd"] += budget
        self.assertIn("over_budget", codes(check(cid, plan)))

    def test_ineligible_scope(self):
        def has_ineligible(cid, plan, pack):
            return any(not s["eligible"] for s in pack["scopes"])
        cid, plan = self.funded_case(has_ineligible)
        bad = next(s["scope_id"] for s in self.packs[cid]["scopes"] if not s["eligible"])
        plan["allocations_json"][0]["scope"] = {"scope_id": bad}
        self.assertIn("ineligible_scope", codes(check(cid, plan)))

    def test_unknown_scope_and_ad(self):
        cid, plan = self.funded_case()
        p1 = copy.deepcopy(plan)
        p1["allocations_json"][0]["scope"] = {"scope_id": "scope_0"}
        self.assertIn("unknown_scope", codes(check(cid, p1)))
        p2 = copy.deepcopy(plan)
        p2["allocations_json"][0]["ad_variant_id"] = "ad_0"
        self.assertIn("unknown_ad", codes(check(cid, p2)))

    def test_scope_cap(self):
        def capped(cid, plan, pack):
            caps = {s["scope_id"]: s["max_spend_usd"] for s in pack["scopes"]}
            return caps.get(plan["allocations_json"][0]["scope"]["scope_id"]) is not None
        cid, plan = self.funded_case(capped)
        sid = plan["allocations_json"][0]["scope"]["scope_id"]
        cap = next(s["max_spend_usd"] for s in self.packs[cid]["scopes"] if s["scope_id"] == sid)
        plan["allocations_json"][0]["allocation_usd"] = cap + 1
        self.assertIn("scope_cap", codes(check(cid, plan)))

    def test_ad_limit_in_force(self):
        def limited(cid, plan, pack):
            a = plan["allocations_json"][0]
            return any(l["ad_id"] == a["ad_variant_id"] and l["state"] == "in_force" and l["max_spend_usd"] is not None
                       for s in pack["scopes"] if s["scope_id"] == a["scope"]["scope_id"] for l in s["ad_limits"])
        cid, plan = self.funded_case(limited)
        a = plan["allocations_json"][0]
        cap = next(l["max_spend_usd"] for s in self.packs[cid]["scopes"] if s["scope_id"] == a["scope"]["scope_id"]
                   for l in s["ad_limits"] if l["ad_id"] == a["ad_variant_id"] and l["state"] == "in_force")
        a["allocation_usd"] = cap + 1
        self.assertIn("ad_limit", codes(check(cid, plan)))

    def test_zero_and_sub_cent_amounts(self):
        cid, plan = self.funded_case()
        p1 = copy.deepcopy(plan)
        p1["allocations_json"][0]["allocation_usd"] = 0
        self.assertIn("bad_amount", codes(check(cid, p1)))
        p2 = copy.deepcopy(plan)
        p2["allocations_json"][0]["allocation_usd"] += 0.001
        self.assertIn("bad_amount", codes(check(cid, p2)))

    def test_citation_after_cutoff(self):
        for cid, plan in GOLD.items():
            late = [i for i, info in data.known_ids(cid).items()
                    if info["date"] and info["date"] > self.packs[cid]["request"]["as_of"] and info["kind"] in ("outcome_report", "secondary_report", "ad_limit")]
            if late:
                plan = copy.deepcopy(plan)
                plan["evidence_refs_json"].append({"source_id": late[0], "detail": "later report"})
                self.assertIn("after_cutoff", codes(check(cid, plan)))
                return
        self.skipTest("no sample case has a record after the cutoff")

    def test_unknown_source_and_missing_request_citation(self):
        cid, plan = self.funded_case()
        p1 = copy.deepcopy(plan)
        p1["evidence_refs_json"].append({"source_id": "outcome-report_0", "detail": "made up"})
        self.assertIn("unknown_source", codes(check(cid, p1)))
        p2 = copy.deepcopy(plan)
        p2["evidence_refs_json"] = [e for e in p2["evidence_refs_json"] if e["source_id"] != cid]
        self.assertIn("evidence_shape", codes(check(cid, p2)))

    def test_meets_limit_must_match_the_value(self):
        def confirmed(cid, plan, pack):
            return any(m["secondary"].get("status") == "confirmed" and isinstance(m["secondary"].get("meets_limit"), bool)
                       for m in plan["decision_metrics_json"])
        cid, plan = self.funded_case(confirmed)
        m = next(m for m in plan["decision_metrics_json"] if m["secondary"].get("status") == "confirmed" and isinstance(m["secondary"].get("meets_limit"), bool))
        m["secondary"]["meets_limit"] = not m["secondary"]["meets_limit"]
        self.assertIn("meets_limit", codes(check(cid, plan)))

    def test_secondary_value_must_equal_its_counts(self):
        def with_counts(cid, plan, pack):
            return any(isinstance(m["secondary"].get("numerator"), (int, float)) and m["secondary"].get("denominator")
                       for m in plan["decision_metrics_json"])
        cid, plan = self.funded_case(with_counts)
        m = next(m for m in plan["decision_metrics_json"] if isinstance(m["secondary"].get("numerator"), (int, float)) and m["secondary"].get("denominator"))
        m["secondary"]["value"] = m["secondary"]["value"] + 1.5
        self.assertIn("secondary_value", codes(check(cid, plan)))

    def test_wrong_limit_or_operator(self):
        cid, plan = self.funded_case()
        plan["decision_metrics_json"][0]["secondary"]["limit"] = float(self.packs[cid]["request"]["secondary_limit_pct"]) + 1
        self.assertIn("limit", codes(check(cid, plan)))

    def test_funded_placement_needs_metrics(self):
        cid, plan = self.funded_case()
        plan["decision_metrics_json"] = []
        self.assertIn("missing_metrics", codes(check(cid, plan)))

    def test_pending_metric_must_not_carry_a_value(self):
        cid, plan = self.funded_case()
        plan["decision_metrics_json"][0]["primary"]["status"] = "pending"
        self.assertIn("status", codes(check(cid, plan)))

    def test_shape_errors(self):
        cid, plan = self.funded_case()
        p1 = copy.deepcopy(plan)
        p1["allocations_json"] = {"ad": 1}
        self.assertIn("shape", codes(check(cid, p1)))
        p2 = copy.deepcopy(plan)
        p2["rationale"] = "  "
        self.assertIn("shape", codes(check(cid, p2)))
        p3 = copy.deepcopy(plan)
        p3["unallocated_budget_usd"] = "10"
        self.assertIn("shape", codes(check(cid, p3)))


class Comparisons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packs = {c: data.evidence_pack(c) for c in GOLD}

    def case_with(self, status):
        for cid, plan in GOLD.items():
            if any(c.get("status") == status for c in plan["comparisons_json"]):
                return cid, copy.deepcopy(plan)
        self.skipTest(f"no worked plan has a {status} comparison")

    def test_analyzed_comparison_must_use_recorded_id_and_all_arms(self):
        cid, plan = self.case_with("analyzed")
        c = next(c for c in plan["comparisons_json"] if c["status"] == "analyzed")
        p1 = copy.deepcopy(plan)
        next(x for x in p1["comparisons_json"] if x["status"] == "analyzed")["comparison_id"] = "ab-test_0"
        self.assertIn("comparison_id", codes(check(cid, p1)))
        if len(c["arms"]) > 1:
            p2 = copy.deepcopy(plan)
            x = next(x for x in p2["comparisons_json"] if x["status"] == "analyzed")
            x["arms"] = x["arms"][:1]
            self.assertIn("comparison_arms", codes(check(cid, p2)))

    def test_proposed_comparison_needs_null_id_and_decision_rule(self):
        cid, plan = self.case_with("proposed")
        p1 = copy.deepcopy(plan)
        next(x for x in p1["comparisons_json"] if x["status"] == "proposed")["comparison_id"] = "ab-test_1"
        self.assertIn("comparison_id", codes(check(cid, p1)))
        p2 = copy.deepcopy(plan)
        next(x for x in p2["comparisons_json"] if x["status"] == "proposed")["decision_rule"] = ""
        self.assertIn("comparison_shape", codes(check(cid, p2)))

    def test_fits_budget_must_match_the_arithmetic(self):
        cid, plan = self.case_with("proposed")
        x = next(x for x in plan["comparisons_json"] if x["status"] == "proposed")
        x["estimated_cost_usd"] = plan["unallocated_budget_usd"] + 50
        x["available_for_test_usd"] = plan["unallocated_budget_usd"]
        x["fits_budget"] = True
        self.assertIn("test_budget", codes(check(cid, plan)))

    def test_unknown_status(self):
        cid, plan = self.case_with("analyzed")
        plan["comparisons_json"][0]["status"] = "done"
        self.assertIn("comparison_shape", codes(check(cid, plan)))


class FinalRun(unittest.TestCase):
    """The shipped scored run must be clean under the same verifier."""

    def test_every_cached_final_plan_has_no_errors(self):
        from budget_desk import runner
        run_dir = Path(__file__).resolve().parents[1] / "runs" / "final"
        if not run_dir.exists():
            self.skipTest("runs/final is not present")
        bad = []
        for cid in data.case_ids("scored"):
            rec = runner.load(run_dir, cid)
            if not rec or not rec.get("accepted"):
                bad.append((cid, "no accepted plan"))
                continue
            rep = check(cid, rec["plan"])
            if rep.errors:
                bad.append((cid, rep.errors[0]["code"]))
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
