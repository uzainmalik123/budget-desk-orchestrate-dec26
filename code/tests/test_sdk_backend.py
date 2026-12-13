"""Tests for the SDK backend's tool loop, against a scripted client (no network, no API key).

    python3 -m unittest discover -s code/tests -v

The scripted client plays the model: it asks for get_case, then submits a known-good
worked plan. This exercises the dispatcher, the tool_result encoding, usage accounting
and the per-case record the CSV writer and evaluator read.
"""
from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from budget_desk import dispatch, runner, sdk_backend  # noqa: E402
from test_verify import GOLD  # noqa: E402

CASE = next(c for c, p in GOLD.items() if p["allocations_json"])


def usage(i=100, o=50, cr=0, cw=0):
    return NS(input_tokens=i, output_tokens=o, cache_read_input_tokens=cr, cache_creation_input_tokens=cw)


def tool_use(i, name, args):
    return NS(type="tool_use", id=f"toolu_{i}", name=name, input=args)


class ScriptedClient:
    """Stands in for anthropic.Anthropic(): returns the scripted responses in order and records the requests."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []
        self.beta = NS(messages=NS(create=self._create))

    def _create(self, **kw):
        self.requests.append(copy.deepcopy({k: v for k, v in kw.items() if k != "messages"}) | {"messages": list(kw["messages"])})
        return self.responses.pop(0)


def plan_args(case_id):
    plan = copy.deepcopy(GOLD[case_id])
    plan.pop("case_id", None)
    return {"plan": plan, "confirm_warnings": True}


class SdkLoop(unittest.TestCase):
    def run_script(self, responses, case=CASE):
        client = ScriptedClient(responses)
        with tempfile.TemporaryDirectory() as tmp:
            rec = sdk_backend.run_case(case, Path(tmp), "claude-sonnet-5-5", client=client)
            on_disk = runner.load(Path(tmp), case)
        return rec, on_disk, client

    def test_accepted_plan_is_recorded(self):
        rec, on_disk, client = self.run_script([
            NS(content=[NS(type="text", text="Reading the case."), tool_use(1, "get_case", {})], stop_reason="tool_use", usage=usage(cw=900), model="claude-sonnet-5-5"),
            NS(content=[tool_use(2, "submit_plan", plan_args(CASE))], stop_reason="tool_use", usage=usage(cr=900), model="claude-sonnet-5-5"),
        ])
        self.assertTrue(rec["accepted"], rec["error"])
        self.assertEqual(on_disk["plan"]["allocations_json"], GOLD[CASE]["allocations_json"])
        self.assertEqual([s.get("tool") for s in rec["steps"] if s.get("tool")], ["get_case", "submit_plan"])
        self.assertEqual([t["tool"] for t in rec["tool_calls"]], ["get_case", "submit_plan"])
        m = rec["usage"]["models"]["claude-sonnet-5-5"]
        self.assertEqual((m["inputTokens"], m["outputTokens"], m["cacheReadInputTokens"], m["cacheCreationInputTokens"]), (200, 100, 900, 900))
        self.assertGreater(m["costUSD"], 0)
        self.assertEqual(rec["usage"]["turns"], 2)
        self.assertEqual(len(client.responses), 0)

    def test_request_shape(self):
        _, _, client = self.run_script([
            NS(content=[tool_use(1, "get_case", {})], stop_reason="tool_use", usage=usage(), model="claude-sonnet-5-5"),
            NS(content=[tool_use(2, "submit_plan", plan_args(CASE))], stop_reason="tool_use", usage=usage(), model="claude-sonnet-5-5"),
        ])
        first, second = client.requests
        self.assertEqual(first["model"], "claude-sonnet-5-5")
        self.assertEqual({t["name"] for t in first["tools"]}, {"get_case", "query_performance", "get_peer_evidence", "inspect_creative", "calc", "allocate", "submit_plan"})
        self.assertTrue(all("input_schema" in t and "inputSchema" not in t for t in first["tools"]))
        self.assertEqual(first["system"][0]["cache_control"], {"type": "ephemeral"})
        self.assertNotIn("temperature", first)  # rejected by current models
        self.assertNotIn("tool_choice", first)  # forced tool choice is rejected by current models
        # second request: user prompt, assistant turn, one user message carrying the tool result
        self.assertEqual([m["role"] for m in second["messages"]], ["user", "assistant", "user"])
        result = second["messages"][2]["content"][0]
        self.assertEqual((result["type"], result["tool_use_id"], result["is_error"]), ("tool_result", "toolu_1", False))
        self.assertIn(CASE, result["content"][0]["text"])

    def test_rejected_plan_goes_back_to_the_model(self):
        bad = plan_args(CASE)
        bad["plan"]["unallocated_budget_usd"] += 5
        rec, _, client = self.run_script([
            NS(content=[tool_use(1, "submit_plan", bad)], stop_reason="tool_use", usage=usage(), model="claude-sonnet-5-5"),
            NS(content=[tool_use(2, "submit_plan", plan_args(CASE))], stop_reason="tool_use", usage=usage(), model="claude-sonnet-5-5"),
        ])
        self.assertTrue(rec["accepted"])
        self.assertEqual(rec["submits"], 2)
        self.assertIn("reconcile", client.requests[1]["messages"][2]["content"][0]["content"][0]["text"])

    def test_parallel_tool_calls_return_in_one_message(self):
        _, _, client = self.run_script([
            NS(content=[tool_use(1, "get_case", {}), tool_use(2, "calc", {"expressions": ["1+1"]})], stop_reason="tool_use", usage=usage(), model="claude-sonnet-5-5"),
            NS(content=[NS(type="text", text="done")], stop_reason="end_turn", usage=usage(), model="claude-sonnet-5-5"),
        ])
        results = client.requests[1]["messages"][2]["content"]
        self.assertEqual([r["tool_use_id"] for r in results], ["toolu_1", "toolu_2"])
        # exactly one moving cache breakpoint, on the newest result
        self.assertEqual(["cache_control" in r for r in results], [False, True])

    def test_no_plan_is_an_error_not_a_crash(self):
        rec, on_disk, _ = self.run_script([NS(content=[NS(type="text", text="I cannot.")], stop_reason="end_turn", usage=usage(), model="claude-sonnet-5-5")])
        self.assertFalse(rec["accepted"])
        self.assertIsNone(on_disk["plan"])
        self.assertEqual(rec["error"], "no accepted plan")

    def test_refusal_and_api_errors_are_recorded(self):
        rec, _, _ = self.run_script([NS(content=[], stop_reason="refusal", usage=usage(), model="claude-sonnet-5-5")])
        self.assertIn("refusal", rec["error"])

        class Boom:
            beta = NS(messages=NS(create=lambda **kw: (_ for _ in ()).throw(RuntimeError("connection reset"))))
        with tempfile.TemporaryDirectory() as tmp:
            rec = sdk_backend.run_case(CASE, Path(tmp), "claude-sonnet-5-5", client=Boom())
        self.assertFalse(rec["accepted"])
        self.assertIn("connection reset", rec["error"])


class Dispatch(unittest.TestCase):
    def test_submit_limit_and_single_acceptance(self):
        desk = dispatch.CaseTools(CASE, max_submits=2)
        bad = plan_args(CASE)
        bad["plan"]["unallocated_budget_usd"] += 5
        json.loads(desk.call("submit_plan", bad)[0]["text"])
        second = json.loads(desk.call("submit_plan", bad)[0]["text"])
        self.assertEqual(second["next"], "Submission limit reached. Stop.")
        desk = dispatch.CaseTools(CASE)
        self.assertTrue(json.loads(desk.call("submit_plan", plan_args(CASE))[0]["text"])["accepted"])
        again = plan_args(CASE)
        again["plan"]["rationale"] = "changed"
        desk.call("submit_plan", again)
        self.assertNotEqual(desk.accepted["plan"]["rationale"], "changed")  # accepted plans are final

    def test_unknown_tool_and_string_plan(self):
        desk = dispatch.CaseTools(CASE)
        self.assertIn("unknown tool", desk.call("nope", {})[0]["text"])
        self.assertIn("not valid JSON", desk.call("submit_plan", {"plan": "{broken"})[0]["text"])

    def test_image_blocks_convert_to_api_form(self):
        out = sdk_backend.to_api_content([{"type": "text", "text": "x"}, {"type": "image", "data": "QUJD", "mimeType": "image/jpeg"}])
        self.assertEqual(out[1], {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": "QUJD"}})


if __name__ == "__main__":
    unittest.main()
