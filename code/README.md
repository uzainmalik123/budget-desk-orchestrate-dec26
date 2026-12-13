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
| `budget_desk/sdk_backend.py`, `dispatch.py` | Optional planner backend on the Anthropic Python SDK (`--backend sdk`), same tools run in process |
| `budget_desk/assets/` | Pre-built, optional inputs to `inspect_creative`: `audio_transcripts.json` (speech in each video ad) and `creative_cards.json` (cached description per asset) |
| `scripts/transcribe_audio.py` | Builds `audio_transcripts.json` with faster-whisper (the only non-standard-library dependency, see `requirements-optional.txt`) |
| `scripts/build_creative_cards.py`, `budget_desk/card_server.py` | Builds `creative_cards.json`: one model-written description per image or clip |
| `evaluation/traps.py` | Labels each request with its trap families from the records; feeds the per-trap table in `evaluation.md` |
| `tests/` | Unit tests for the evidence layer, tools, verifier and SDK tool loop (`python3 -m unittest discover -s code/tests`) |
| `evaluation/main.py` | Evaluator. Writes `evaluation/evaluation.md` and `evaluation/usage_report.md` |
| `evaluation/sample_check.py` | Compares a sample-set run with the worked plans |
| `runs/final/` | Scored agent traces: one JSON per case with the agent's steps, every tool call and result, token usage, and the accepted plan. `runs/final/eval/` holds the evaluator's per-case records. `superseded/`, `pre_video/` and `pre_sqlfix/` hold the earlier accepted record of every case that was re-planned (see "History of the submitted run") |

## Setup

Requirements:

- Python 3.10 or later. No Python packages are needed (standard library only).
- The Claude Code CLI (`claude`) on PATH, signed in, or with `ANTHROPIC_API_KEY` set in the environment. The agent runs through `claude -p` with a private MCP configuration; no other tools are enabled.
- `ffmpeg` on PATH (or `FFMPEG=/path/to/ffmpeg`) so `inspect_creative` can return video frames. Without it, still images work and the agent is told not to describe footage. The submitted run had ffmpeg.
- Optional: `pip install -r code/requirements-optional.txt` (faster-whisper), only to rebuild the audio transcripts. The transcripts ship as JSON, so a run does not need it.
- Optional: `pip install anthropic` and `ANTHROPIC_API_KEY`, only for `--backend sdk`.

Place the kickoff `dataset/` folder next to `code/` (the repository layout), or set `BUDGET_DESK_DATASET=/path/to/dataset`.

No secrets are stored in this repository. The only credential used is the Claude Code login or the `ANTHROPIC_API_KEY` environment variable.

## Reproduce `output.csv`

From the repository root:

```bash
python3 code/main.py
```

This plans the 500 requests in `dataset/marketing_requests.csv` and writes `output.csv` at the repository root. Options: `--workers 10`, `--model claude-sonnet-5-5`, `--run <name>` (cache folder under `code/runs/`), `--force` (ignore the cache), `--keep <name>` (with `--force`, keep each replaced record under `runs/<run>/<name>/`), `--csv-only` (rebuild the CSV from cached plans), `--set sample`, `--cases case_36 case_37`, `--backend sdk` (Anthropic SDK instead of the CLI). A forced re-run never replaces an accepted plan with a failed attempt.

The run is resumable: accepted plans are cached in `code/runs/<run>/`, so a second invocation only runs what is missing. The shipped `runs/final/` cache is the run behind the submitted CSV; use `--run fresh` or `--force` for a clean reproduction.

## Reproduce the evaluation

```bash
python3 code/evaluation/main.py --run final            # verify and judge every case, write both reports
python3 code/evaluation/main.py --run final --repair   # also re-plan failed cases with the judge's correction, then re-judge
python3 code/main.py --run final --csv-only            # rebuild output.csv after a repair pass
python3 code/main.py --set sample --run dev1 && python3 code/evaluation/sample_check.py code/runs/dev1
```

## Tests

```bash
python3 -m unittest discover -s code/tests
```

66 tests, standard library only, no model calls, a few seconds. They cover the ad-limit state machine, boundary handling of the secondary limit, cutoff tagging over all 537 requests, the calculator and read-only SQL tool, the allocator's caps, the verifier (all 37 worked plans pass; each rule is then broken on purpose and must be caught), the 500 shipped plans (no verifier errors), and the SDK backend's tool loop against a scripted client.

## Optional features

- **Audio.** `scripts/transcribe_audio.py` transcribes each video ad once into `budget_desk/assets/audio_transcripts.json`. `inspect_creative` then returns the lines spoken inside the requested window, with timestamps, labelled as a machine transcript. Without the file the tool says no transcript is available and the agent does not state what is said.
- **Creative cards.** `scripts/build_creative_cards.py` writes one description per asset into `budget_desk/assets/creative_cards.json`. With `BUDGET_DESK_CARDS=1`, an `inspect_creative` call without a time window returns the card as text instead of image tokens; a window or `look=true` always returns pixels. Off by default, and off for the submitted run.
- **SDK backend.** `python3 code/main.py --backend sdk` runs the same prompt, tools and verifier through the Anthropic Python SDK. Its tool loop is tested against a scripted client; the live path was not run for the submission (no API key on the build machine).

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

One verdict per case (`pass`, `pass_with_notes`, `fail`) with reasons and the agent's steps goes to `evaluation/evaluation.md`. The report also breaks verdicts down by trap family (ineligible scope, evidence after the cutoff, limit versions, pending results, boundary rates and so on), using labels computed from the records by `evaluation/traps.py`. The `--repair` option re-plans failed cases once with the judge's correction as a reviewer note; the planner must check the note against the records, and the new plan passes through the same verifier and judge.

## Models, cost and nondeterminism

- Planner: `claude-sonnet-5-5`. Judge and repair pass: `claude-opus-5-5`. Token counts and costs for the submitted run are in `evaluation/usage_report.md`.
- Deterministic parts: evidence retrieval, cutoff tagging, limit state, arithmetic, allocation, verification, CSV writing, row order (request file order), compact JSON.
- Nondeterministic parts: the model's wording, optional fields, and occasionally its judgement on ambiguous requests. The CLI does not expose a sampling seed or temperature. A fresh run can differ in text and, rarely, in an allocation. The verifier bounds this: no plan is accepted unless it is feasible and its numbers reconcile with the records.
- The submitted `output.csv` is the cached `final` run. It is written by `main.py` from accepted plans and is not edited by hand.

## History of the submitted run

`output.csv` is the cached `final` run. Each case counts once, with the record that produced its row; every replaced record is kept beside it.

| Step | Cases | Earlier records |
| --- | ---: | --- |
| First full run (`claude-sonnet-5-5`), on a machine without ffmpeg | 500 | |
| Repair pass after judging (`claude-opus-5-5`, judge's note attached) | 36 in total over all passes | `runs/final/superseded/` |
| Re-plan of every case whose trace said "video frames unavailable", once ffmpeg was present | 75 | `runs/final/pre_video/` |
| Re-plan after the read-only SQL tool was fixed (it failed on the second machine's SQLite build) | 7 | `runs/final/pre_sqlfix/` |
| Re-plan after carousel ads (several images in one `media_path`) became visible | 6 | `runs/final/pre_carousel/` |

After the last step all 500 plans pass the verifier and the judge fails none (324 pass, 176 pass with notes). The audio transcripts and the sentence in the system prompt that allows quoting them were added after these runs, so no submitted plan quotes speech. Creative cards were off.

## Layout of `code.zip`

The archive holds the contents of this `code/` folder at its root. To run it, extract into a folder named `code/` next to the kickoff `dataset/` folder (or set `BUDGET_DESK_DATASET`), then use the commands above from the parent folder. `scripts/package_submission.py` rebuilds the upload archives.

## Known limits

- Without ffmpeg the agent cannot see video frames. In that case it does not describe footage and says so.
- Audio transcripts are machine output from a small speech model (faster-whisper base). They contain errors in brand and product names; the tool labels them as machine transcripts and the prompt tells the agent to mark quotes that way. 10 of the 28 clips have no detected speech.
- Video frames are sampled, so something that happens between two sampled frames can be missed. The agent can narrow the window and sample again.
- The SDK backend's live API path has not been run; only its tool loop is tested.
- The dev sample run (`runs/dev1/`) predates ffmpeg and the two tool fixes.
- The judge is a model and can be wrong in either direction; its verdicts are a review, not ground truth. Zero judge fails does not mean zero wrong plans.
