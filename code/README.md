# Budget Desk

A campaign-allocation agent and evaluator for HackerRank Orchestrate, December 2026: "Are the Campaigns Working?"

For each marketing request the agent decides which ads to fund, in which scopes, and for how much, using only evidence visible at the request's `as_of` date. It reports the primary and secondary metrics behind the decision, analyses completed A/B comparisons, proposes tests with cost and timing, and leaves unsupported budget unallocated.

Design notes and the full product brief are in [`docs/PRD.md`](docs/PRD.md).

## How it works

```
request ─► evidence tools (code, cutoff-aware) ─► planner agent (LLM with tools)
                                                   │ submit_plan
                                                   ▼
                                       verifier (code) ── not accepted ──► agent repairs
                                                   │ accepted
                                                   ▼
                        output.csv row + trace ─► evaluator (verifier + trace review + LLM judge)
```

The model decides what the evidence means. Code does retrieval, cutoff filtering, arithmetic, allocation and constraint checks.

| Path | Role |
| --- | --- |
| `main.py` | Entry point. Runs the planner for each request and writes `output.csv` |
| `budget_desk/data.py` | Evidence pack: scopes, caps, ad limits with their state at `as_of`, deliveries, every outcome and secondary snapshot tagged `visible` or `after_cutoff`, comparisons, video segments, ad catalog, brief |
| `budget_desk/tools.py` | Tools: `calc`, `allocate`, read-only SQL, `inspect_creative` (image or video frames), `submit_plan` |
| `budget_desk/mcp_server.py` | Standard-library MCP stdio server that exposes the tools to the agent for one case |
| `budget_desk/verify.py` | Deterministic plan verifier, used by `submit_plan` and again by the evaluator |
| `budget_desk/runner.py` | Parallel, resumable runner. One headless agent process per case; caches plan, tool trace and token usage |
| `budget_desk/prompts/system.md` | Planner policy and output contract |
| `budget_desk/prompts/judge.md` | Evaluator judge rubric |
| `budget_desk/baseline.py` | Naive reference allocation used by the evaluator as a cross-check |
| `evaluation/main.py` | Evaluator. Writes `evaluation/evaluation.md` and `evaluation/usage_report.md` |
| `evaluation/sample_check.py` | Compares a sample-set run with the worked plans |
| `runs/final/` | Scored agent traces: one JSON per case with the agent's steps, every tool call and result, token usage, and the accepted plan. `runs/final/eval/` holds the evaluator's per-case records |

## Setup

Requirements:

- Python 3.10 or later. No Python packages are needed (standard library only).
- The Claude Code CLI (`claude`) on PATH, signed in, or with `ANTHROPIC_API_KEY` set in the environment. The agent runs through `claude -p` with a private MCP configuration; no other tools are enabled.
- Optional: `ffmpeg` on PATH (or `FFMPEG=/path/to/ffmpeg`) so `inspect_creative` can return video frames. Without it, still images work and the agent is told not to describe footage.

Place the kickoff `dataset/` folder next to `code/` (the repository layout), or set `BUDGET_DESK_DATASET=/path/to/dataset`.

No secrets are stored in this repository. The only credential used is the Claude Code login or the `ANTHROPIC_API_KEY` environment variable.

## Reproduce `output.csv`

From the repository root:

```bash
python3 code/main.py
```

This plans the 500 requests in `dataset/marketing_requests.csv` and writes `output.csv` at the repository root. Options: `--workers 10`, `--model claude-sonnet-5-5`, `--run <name>` (cache folder under `code/runs/`), `--force` (ignore the cache), `--csv-only` (rebuild the CSV from cached plans), `--set sample`, `--cases case_36 case_37`.

The run is resumable: accepted plans are cached in `code/runs/<run>/`, so a second invocation only runs what is missing. The shipped `runs/final/` cache is the run behind the submitted CSV; use `--run fresh` or `--force` for a clean reproduction.

## Reproduce the evaluation

```bash
python3 code/evaluation/main.py --run final            # verify and judge every case, write both reports
python3 code/evaluation/main.py --run final --repair   # also re-plan failed cases with the judge's correction, then re-judge
python3 code/main.py --run final --csv-only            # rebuild output.csv after a repair pass
python3 code/main.py --set sample --run dev1 && python3 code/evaluation/sample_check.py code/runs/dev1
```

## How the agent uses comparisons

- The evidence pack groups `ab_tests` rows by comparison and arm, joins each arm's deliveries with their spend, qualifying outcomes and secondary counts, and tags the comparison as completed only if it was reported by `as_of`.
- A completed, relevant comparison is reported with its recorded comparison and arm IDs. The finding gives every arm's spend, outcomes, primary metric and secondary rate with counts, says which arms meet the limit, and pools deliveries within an arm.
- Credit goes to a single creative element only when the design held everything else fixed. The agent checks the ad catalog (and the creative itself) against the stated change, because the served ads can differ in more than the planned element.
- The comparison changes today's allocation only through the same gates as any delivery: eligible scope, confirmed outcome, confirmed pass on the secondary limit.
- A proposed test has one varied element, an explicit held-fixed list and a decision rule on both metrics. When the request or a limit note gives prices, the plan includes `estimated_cost_usd`, `available_for_test_usd` (budget left after rollout) and `fits_budget`; `fits_deadline` appears only when a result date is given. Test money is never part of the allocation.

## How the evaluator reviews decisions

1. Deterministic verifier: re-reads the raw databases and checks eligibility, scope caps, the ad limit in force, budget reconciliation, metric arithmetic and `meets_limit`, provenance of values in reports visible at the cutoff, no after-cutoff citations, known source IDs, comparison IDs and arms, test budget fit.
2. Trace review: reads the recorded tool calls. Was the case evidence retrieved, was the creative inspected before a timestamp was cited, did the allocation come from the allocation tool.
3. LLM judge: a different model in a fresh context scores Evidence, Reasoning and Decision from the evidence pack, the tool calls and the plan. It sees a naive reference allocation and must explain any difference.

One verdict per case (`pass`, `pass_with_notes`, `fail`) with reasons and the agent's steps goes to `evaluation/evaluation.md`. The `--repair` option re-plans failed cases once with the judge's correction as a reviewer note; the planner must check the note against the records, and the new plan passes through the same verifier and judge.

## Models, cost and nondeterminism

- Planner: `claude-sonnet-5-5`. Judge and repair pass: `claude-opus-5-5`. Token counts and costs for the submitted run are in `evaluation/usage_report.md`.
- Deterministic parts: evidence retrieval, cutoff tagging, limit state, arithmetic, allocation, verification, CSV writing, row order (request file order), compact JSON.
- Nondeterministic parts: the model's wording, optional fields, and occasionally its judgement on ambiguous requests. The CLI does not expose a sampling seed or temperature. A fresh run can differ in text and, rarely, in an allocation. The verifier bounds this: no plan is accepted unless it is feasible and its numbers reconcile with the records.
- The submitted `output.csv` is the cached `final` run. It is written by `main.py` from accepted plans and is not edited by hand.

## Known limits

- Without ffmpeg the agent cannot see video frames. In that case it does not describe footage and says so.
- Audio is not transcribed.
- The judge is a model and can be wrong in either direction; its verdicts are a review, not ground truth.
