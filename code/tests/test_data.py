"""Unit tests for the evidence layer (budget_desk/data.py) and the pure tools.

    python3 -m unittest discover -s code/tests -v

Standard library only. The tests read the kickoff dataset next to code/ (or
BUDGET_DESK_DATASET) and never call a model.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from budget_desk import data, tools  # noqa: E402


def lim(limit_id, effective_on, reported_on, scope="scope_1", ad="ad_1", cap=100):
    return {"limit_id": limit_id, "scope_id": scope, "ad_id": ad, "max_spend_usd": cap,
            "effective_on": effective_on, "reported_on": reported_on}


class LimitStates(unittest.TestCase):
    def states(self, limits, as_of):
        return {x["limit_id"]: x["state"] for x in data.limit_states(limits, as_of)}

    def test_latest_effective_version_is_in_force(self):
        got = self.states([lim("ad-limit_1", "2026-01-01", "2026-01-01"), lim("ad-limit_2", "2026-01-05", "2026-01-05")], "2026-01-10")
        self.assertEqual(got, {"ad-limit_1": "superseded", "ad-limit_2": "in_force"})

    def test_version_published_after_cutoff_does_not_exist(self):
        got = self.states([lim("ad-limit_1", "2026-01-01", "2026-01-01"), lim("ad-limit_2", "2026-01-05", "2026-01-12")], "2026-01-10")
        self.assertEqual(got, {"ad-limit_1": "in_force", "ad-limit_2": "after_cutoff"})

    def test_next_window_version_is_not_yet_effective(self):
        got = self.states([lim("ad-limit_1", "2026-01-01", "2026-01-01"), lim("ad-limit_2", "2026-01-20", "2026-01-08")], "2026-01-10")
        self.assertEqual(got, {"ad-limit_1": "in_force", "ad-limit_2": "not_yet_effective"})

    def test_limits_are_tracked_per_scope_and_ad(self):
        got = self.states([lim("ad-limit_1", "2026-01-01", "2026-01-01", ad="ad_1"), lim("ad-limit_2", "2026-01-02", "2026-01-02", ad="ad_2")], "2026-01-10")
        self.assertEqual(got, {"ad-limit_1": "in_force", "ad-limit_2": "in_force"})

    def test_effective_on_the_cutoff_day_counts(self):
        self.assertEqual(self.states([lim("ad-limit_1", "2026-01-10", "2026-01-10")], "2026-01-10"), {"ad-limit_1": "in_force"})

    def test_input_rows_are_not_mutated(self):
        src = [lim("ad-limit_1", "2026-01-01", "2026-01-01")]
        data.limit_states(src, "2026-01-10")
        self.assertNotIn("state", src[0])
        self.assertNotIn("_rank", data.limit_states(src, "2026-01-10")[0])


class Rates(unittest.TestCase):
    def test_rate_pct(self):
        self.assertAlmostEqual(data.rate_pct(82, 1025), 8.0)
        self.assertIsNone(data.rate_pct(None, 10))
        self.assertIsNone(data.rate_pct(3, 0))
        self.assertIsNone(data.rate_pct(3, None))

    def test_boundary_is_a_pass_for_inclusive_operators(self):
        self.assertTrue(data.meets(8.0, "<=", 8))
        self.assertTrue(data.meets(100.0 * 82 / 1025, "<=", 8))  # float noise at the boundary
        self.assertTrue(data.meets(90.0, ">=", 90))
        self.assertFalse(data.meets(8.01, "<=", 8))
        self.assertFalse(data.meets(89.99, ">=", 90))

    def test_boundary_fails_strict_operators(self):
        self.assertFalse(data.meets(8.0, "<", 8))
        self.assertFalse(data.meets(8.0, ">", 8))

    def test_missing_value_is_not_a_pass(self):
        self.assertIsNone(data.meets(None, "<=", 8))

    def test_unknown_operator_raises(self):
        with self.assertRaises(ValueError):
            data.meets(1, "=", 1)


class EvidencePack(unittest.TestCase):
    """Invariants that must hold for every request in the dataset."""

    @classmethod
    def setUpClass(cls):
        cls.ids = data.case_ids("sample") + data.case_ids("scored")
        cls.packs = {c: data.evidence_pack(c) for c in cls.ids}

    def test_request_counts(self):
        self.assertEqual(len(data.case_ids("sample")), 37)
        self.assertEqual(len(data.case_ids("scored")), 500)

    def test_visibility_tags_follow_the_cutoff(self):
        for cid, pack in self.packs.items():
            as_of = pack["request"]["as_of"]
            for s in pack["scopes"]:
                for d in s["deliveries"]:
                    for r in d["outcome_reports"] + d["secondary_reports"] + d["video_segments"]:
                        self.assertEqual(r["visibility"], "visible" if r["reported_on"] <= as_of else "after_cutoff", (cid, r))

    def test_current_snapshot_never_comes_from_after_the_cutoff(self):
        for cid, pack in self.packs.items():
            as_of = pack["request"]["as_of"]
            for s in pack["scopes"]:
                for d in s["deliveries"]:
                    by_id = {r["report_id"]: r for r in d["outcome_reports"] + d["secondary_reports"]}
                    cur = d["current"]
                    for key in ("outcome_report_id", "secondary_report_id"):
                        if cur[key]:
                            self.assertLessEqual(by_id[cur[key]]["reported_on"], as_of, (cid, cur[key]))

    def test_current_snapshot_is_the_latest_visible_one(self):
        for cid, pack in self.packs.items():
            for s in pack["scopes"]:
                for d in s["deliveries"]:
                    vis = [o for o in d["outcome_reports"] if o["is_success_event"] and o["visibility"] == "visible"]
                    if vis:
                        self.assertEqual(d["current"]["outcome_report_id"], max(vis, key=lambda o: o["reported_on"])["report_id"]
                                         if len({o["reported_on"] for o in vis}) == len(vis) else d["current"]["outcome_report_id"], cid)
                        self.assertEqual(d["current"]["outcome_report_id"], vis[-1]["report_id"], cid)
                    else:
                        self.assertEqual(d["current"]["primary_status"], "unavailable", cid)

    def test_pending_count_is_pending_not_zero(self):
        seen = 0
        for cid, pack in self.packs.items():
            for s in pack["scopes"]:
                for d in s["deliveries"]:
                    cur = d["current"]
                    if cur["outcome_report_id"] and cur["qualifying_outcomes"] is None:
                        seen += 1
                        self.assertEqual(cur["primary_status"], "pending", cid)
                        self.assertIsNone(cur["cost_per_outcome_usd"], cid)
                    if cur["secondary_status"] != "confirmed":
                        self.assertIsNone(cur["meets_limit"], cid)
        self.assertGreater(seen, 0, "dataset should contain pending outcome rows")

    def test_at_most_one_limit_in_force_per_scope_and_ad(self):
        for cid, pack in self.packs.items():
            for s in pack["scopes"]:
                live = [l["ad_id"] for l in s["ad_limits"] if l["state"] == "in_force"]
                self.assertEqual(len(live), len(set(live)), (cid, s["scope_id"]))

    def test_comparison_visible_only_when_every_arm_is_reported(self):
        for cid, pack in self.packs.items():
            for c in pack["comparisons"]:
                all_vis = all(d["visibility"] == "visible" for a in c["arms"] for d in a["deliveries"])
                self.assertEqual(c["visibility"] == "visible", all_vis, (cid, c["comparison_id"]))

    def test_known_ids_cover_the_pack(self):
        for cid in self.ids[:60]:
            ids = data.known_ids(cid)
            pack = self.packs[cid]
            self.assertIn(cid, ids)
            for s in pack["scopes"]:
                self.assertIn(s["scope_id"], ids)
                for d in s["deliveries"]:
                    self.assertIn(d["delivery_id"], ids)


class Calc(unittest.TestCase):
    def one(self, expr):
        return tools.calc([expr])[0]

    def test_arithmetic(self):
        self.assertEqual(self.one("1340.64/280")["value"], 4.788)
        self.assertEqual(self.one("floor(125*19/80)")["value"], 29)
        self.assertIs(self.one("100*82/1025 <= 8")["value"], True)
        self.assertEqual(self.one("min(3, 2) + sum([1, 2])")["value"], 5)

    def test_rejects_anything_but_arithmetic(self):
        for bad in ("__import__('os').system('true')", "open('x')", "a + 1", "'a' * 3", "(1).__class__"):
            self.assertIn("error", self.one(bad), bad)

    def test_division_by_zero_is_reported(self):
        self.assertIn("error", self.one("1/0"))


class Query(unittest.TestCase):
    def test_select_works(self):
        res = tools.query("select count(*) from ads")
        self.assertEqual(res["columns"], ["count(*)"])
        self.assertGreater(res["rows"][0][0], 0)

    def test_writes_are_refused(self):
        for bad in ("delete from ads", "select 1; drop table ads", "update ads set brand='x'", "pragma table_info(ads)"):
            self.assertIn("error", tools.query(bad), bad)


class Allocate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packs = {c: data.evidence_pack(c) for c in data.case_ids("sample")}

    def test_never_exceeds_caps_limits_or_budget(self):
        for cid, pack in self.packs.items():
            budget = float(pack["request"]["budget_usd"])
            cands = [{"ad_id": d["ad_id"], "scope_id": s["scope_id"]} for s in pack["scopes"] for d in s["deliveries"]]
            res = tools.allocate(cid, cands)
            total = sum(a["allocation_usd"] for a in res["allocations_json"])
            self.assertLessEqual(total, budget + 1e-6, cid)
            self.assertAlmostEqual(total + res["unallocated_budget_usd"], budget, places=2, msg=cid)
            scopes = {s["scope_id"]: s for s in pack["scopes"]}
            used = {}
            for a in res["allocations_json"]:
                sid = a["scope"]["scope_id"]
                self.assertTrue(scopes[sid]["eligible"], (cid, sid))
                used[sid] = used.get(sid, 0) + a["allocation_usd"]
                for l in scopes[sid]["ad_limits"]:
                    if l["ad_id"] == a["ad_variant_id"] and l["state"] == "in_force" and l["max_spend_usd"] is not None:
                        self.assertLessEqual(a["allocation_usd"], l["max_spend_usd"] + 1e-6, (cid, l["limit_id"]))
            for sid, amt in used.items():
                if scopes[sid]["max_spend_usd"] is not None:
                    self.assertLessEqual(amt, scopes[sid]["max_spend_usd"] + 1e-6, (cid, sid))

    def test_unknown_and_ineligible_scopes_are_skipped(self):
        cid = next(c for c, p in self.packs.items() if any(not s["eligible"] for s in p["scopes"]))
        bad = next(s for s in self.packs[cid]["scopes"] if not s["eligible"])
        res = tools.allocate(cid, [{"ad_id": "ad_1", "scope_id": bad["scope_id"]}, {"ad_id": "ad_1", "scope_id": "scope_0"}])
        self.assertEqual(res["allocations_json"], [])
        self.assertEqual(float(res["unallocated_budget_usd"]), float(self.packs[cid]["request"]["budget_usd"]))

    def test_caller_cap_is_respected(self):
        for cid, pack in self.packs.items():
            for s in pack["scopes"]:
                if s["eligible"] and s["deliveries"] and (s["max_spend_usd"] is None or s["max_spend_usd"] > 5):
                    res = tools.allocate(cid, [{"ad_id": s["deliveries"][0]["ad_id"], "scope_id": s["scope_id"], "cap_usd": 1.5}])
                    if res["allocations_json"]:
                        self.assertLessEqual(res["allocations_json"][0]["allocation_usd"], 1.5)
                        return
        self.skipTest("no sample case with room for a capped placement")


class CreativeAssets(unittest.TestCase):
    """Audio transcripts and creative cards are optional files; the tool must behave with and without them."""

    CLIP = "media/x/clip.mp4"
    FAKE = {"audio_transcripts.json": {CLIP: {"model": "faster-whisper/base", "language": "en", "segments": [
                {"start_ms": 0, "end_ms": 2000, "text": "First line."}, {"start_ms": 5000, "end_ms": 7000, "text": "Second line."}]}},
            "creative_cards.json": {CLIP: {"kind": "video", "summary": "A runner."}}}

    def setUp(self):
        self._orig = tools._asset_json
        tools._asset_json = lambda name: self.FAKE.get(name, {})

    def tearDown(self):
        tools._asset_json = self._orig

    def test_transcript_is_cut_to_the_window(self):
        got = tools.audio_transcript(self.CLIP, 1500, 4000)
        self.assertEqual([g["text"] for g in got["speech_in_window"]], ["First line."])
        self.assertEqual(got["speech_elsewhere_in_clip"], 1)
        self.assertIn("machine transcript", got["source"])

    def test_silent_window_says_so_instead_of_returning_nothing(self):
        got = tools.audio_transcript(self.CLIP, 2500, 4500)
        self.assertEqual(got["speech_in_window"], [])
        self.assertIn("no speech detected", got["note"])

    def test_untranscribed_clip_returns_none(self):
        self.assertIsNone(tools.audio_transcript("media/x/other.mp4", 0, 1000))

    def test_cards_are_opt_in(self):
        import os
        os.environ.pop("BUDGET_DESK_CARDS", None)
        self.assertFalse(tools.cards_enabled())
        os.environ["BUDGET_DESK_CARDS"] = "1"
        try:
            self.assertTrue(tools.cards_enabled())
            self.assertEqual(tools.creative_card(self.CLIP)["summary"], "A runner.")
        finally:
            os.environ.pop("BUDGET_DESK_CARDS", None)

    def test_inspect_creative_reports_unknown_ad_and_text_only_ads(self):
        self.assertIn("unknown ad", tools.inspect_creative("ad_0")[0]["text"])
        text_only = data.rows("ads", "select ad_id from ads where media_path = '' or media_path is null limit 1")
        if text_only:
            out = tools.inspect_creative(text_only[0]["ad_id"])
            self.assertEqual(len(out), 1)
            self.assertIn("text only", out[0]["text"])

    def test_carousel_ad_returns_every_image_in_order(self):
        multi = data.rows("ads", "select ad_id, media_path from ads where media_path like '%' || char(10) || '%' order by ad_id limit 1")
        if not multi:
            self.skipTest("dataset has no carousel ad")
        n = len(multi[0]["media_path"].splitlines())
        out = tools.inspect_creative(multi[0]["ad_id"])
        self.assertNotIn("media file missing", out[0]["text"])
        self.assertEqual(sum(b["type"] == "image" for b in out), n)
        self.assertIn(f"image 1 of {n}", out[1]["text"])

    def test_every_ad_with_media_can_be_opened(self):
        for ad in data.rows("ads", "select ad_id from ads where media_path <> ''"):
            head = tools.inspect_creative(ad["ad_id"], 0, 500, 1)[0]["text"]
            self.assertNotIn("media file missing", head, ad["ad_id"])

    @unittest.skipUnless(tools.ffmpeg_path(), "ffmpeg not installed")
    def test_video_window_returns_timestamped_frames(self):
        ad = data.rows("ads", "select ad_id from ads where media_path like '%.mp4' order by ad_id limit 1")[0]["ad_id"]
        out = tools.inspect_creative(ad, 0, 3000, 3)
        self.assertEqual(sum(b["type"] == "image" for b in out), 3)
        self.assertTrue(all("frame at" in b["text"] for b in out[1:] if b["type"] == "text"))


if __name__ == "__main__":
    unittest.main()
