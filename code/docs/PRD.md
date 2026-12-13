# PRD: Budget Desk, a campaign-allocation agent for "Are the Campaigns Working?"

Owner: uzainmalik666 · Drafted 2026-12-12 · Submission closes 2026-12-13 12:30 UTC

## 0. Status as of 2026-12-13 10:55 UTC

Legend: DONE = built, run and checked. OPEN = needs a person. Every item that was TBD on 2026-12-13 10:10 UTC is listed in the second and third tables with what happened to it.

### Done in the first build session

| Item | Status | Where |
| --- | --- | --- |
| Evidence pack with cutoff tagging and ad-limit timeline | DONE | `code/budget_desk/data.py` |
| Tools: calc, allocate, read-only SQL, peer evidence, submit_plan | DONE | `code/budget_desk/tools.py`, `mcp_server.py` |
| Deterministic verifier (0 errors on the 37 worked plans) | DONE | `code/budget_desk/verify.py` |
| Planner agent with verify-and-repair loop | DONE | `code/budget_desk/prompts/system.md`, `runner.py` |
| Parallel, resumable runner with trace and usage capture | DONE | `code/budget_desk/runner.py`, `code/runs/final/` |
| `output.csv` writer; 500 rows, contract checks pass, 0 verifier errors | DONE | `code/main.py`, `output.csv` (not in git) |
| Sample-set regression: allocations match 37 of 37 | DONE | `code/evaluation/sample_check.py`, `code/runs/dev1/` |
| Evaluator: verifier + trace review + LLM judge | DONE | `code/evaluation/main.py` |
| Repair pass: failed cases re-planned once with the judge's note | DONE | `code/runs/final/superseded/` |
| `evaluation.md` and `usage_report.md` | DONE | `code/evaluation/` |
| Solution README with reproduce commands | DONE | `code/README.md` |
| Still-image creative inspection | DONE | `inspect_creative` in `tools.py` |

### Items that were "TBD (blocked on this machine)"

| Item | Status | What was done |
| --- | --- | --- |
| Video frame inspection | DONE | ffmpeg 9.0.1 is installed on this machine. The frame path ran for the first time and works: the PRD test printed text and image blocks. Now covered by `tests/test_data.py`. |
| Re-run of the video-limited cases | DONE | 75 cases had "video frames unavailable" in their trace (the earlier count of 73 was low). All 75 were re-planned and accepted; 72 inspected footage. The 25 that had already been through the repair pass were re-planned with `claude-opus-5-5`, the other 50 with `claude-sonnet-5-5`. Earlier records are kept in `code/runs/final/pre_video/`. |
| Re-evaluation after that re-run | DONE | `python3 code/evaluation/main.py --run final --repair`. Verdicts: 324 pass, 176 pass with notes, 0 fail, 0 verifier errors, after this re-run and the two bug-fix re-runs below (before: 286 pass, 204 pass with notes, 10 fail). |
| The 10 remaining judge fails (cases 71, 126, 192, 216, 236, 305, 379, 394, 446, 536) | DONE | None of the ten fails now. `case_446` failed once more after the video re-run and passed after one repair. |
| `code.zip` and `chat_transcript.zip` | DONE (rebuild once more, see below) | `python3 code/scripts/package_submission.py` builds and checks both. See "Open, for you" below for the trace caveat. |
| Upload, final submission, AI interview | OPEN | Yours. See "Open, for you". |

### Items that were "TBD (not started, optional)"

| Item | Status | What was done |
| --- | --- | --- |
| Audio transcription of video ads | DONE, not used by the submitted plans | `code/scripts/transcribe_audio.py` (faster-whisper) writes `code/budget_desk/assets/audio_transcripts.json`. `inspect_creative` returns the lines spoken inside the requested window with timestamps, labelled as a machine transcript. All 28 clips are transcribed (faster-whisper base, run locally); 18 have speech. Covered by tests. The transcripts were finished after the re-runs, so none of the 500 submitted plans quotes speech. A fresh run will see them. |
| Creative cards cached per asset (P2) | DONE, opt-in | `code/scripts/build_creative_cards.py` wrote 80 (one per asset: 49 images, 28 videos, 3 carousels; about $2.20) cards to `code/budget_desk/assets/creative_cards.json`. With `BUDGET_DESK_CARDS=1`, `inspect_creative` without a time window returns the card as text; a window or `look=true` still returns pixels. Off by default and off for the submitted run, so its token saving is not measured on the 500 cases. |
| Per-trap accuracy breakdown in the evaluation report (P2) | DONE | `code/evaluation/traps.py` labels every request with 16 trap families from the records and question text (no model). `evaluation.md` has a "Verdicts by trap family" table. |
| Pure Anthropic SDK backend (no Claude Code CLI) | DONE, live path not run | `python3 code/main.py --backend sdk` (`code/budget_desk/sdk_backend.py`, `dispatch.py`). Same prompt, tools, verifier and record format. The tool loop is tested against a scripted client (`tests/test_sdk_backend.py`). No API key or `anthropic` package on this machine, so no real API call has been made through it. Before relying on it: `pip install anthropic`, set `ANTHROPIC_API_KEY`, run `python3 code/main.py --backend sdk --run sdk1 --cases case_36`. |
| Unit tests for `verify.py` and `data.py` | DONE | `python3 -m unittest discover -s code/tests`: 66 tests, all pass. They also cover the tools, the 500 shipped plans and the SDK loop. |

### Bugs found and fixed while doing the above

| Bug | Effect | Fix |
| --- | --- | --- |
| `query_performance` failed with "unable to open database" on this machine | SQLite here needs `uri=True` for the read-only attach. The tool worked on the first build machine (41 calls, no such error) and failed here: 10 calls across 7 of the re-planned cases. | `data.all_connection` opens with `uri=True`. The 7 cases (106, 165, 170, 171, 176, 328, 407) were re-planned again; earlier records in `code/runs/final/pre_sqlfix/`. Found by a unit test. |
| Carousel ads returned "media file missing" | 6 ads store several image files in one `media_path`. The planner could not see them in 6 scored cases (89, 188, 303, 374, 471, 598). | `inspect_creative` returns every carousel image in order. The 6 cases were re-planned; earlier records in `code/runs/final/pre_carousel/`. Found while building creative cards. |
| A forced re-run could replace an accepted plan with a failed attempt | Not triggered, but possible with `--force` | `runner.run_many` restores the accepted record if the new attempt fails; `--keep NAME` archives the replaced record. |

### Open, for you

1. **Rebuild the transcript archive after closing this session.** `chat_transcript.zip` was built from inside the running session, so the staged trace stops before the final messages. Close the session, then run `python3 code/scripts/package_submission.py --redact <your email>` from a plain shell and upload the fresh files.
2. **The first build session's trace is not on this machine.** No session file under `~/.claude/projects/` mentions this project except the second session. If the first session ran under another user or machine, copy its `.jsonl` into `agent-trace/claude-code/` and pass both folders with `--sessions`. The readable export you pasted is inside the second session's trace, and `log.txt` records the gap.
3. **`log.txt` from the first session was not carried over** (it is kept out of git and the old checkout path is gone). The new `log.txt` starts with this session and says so. If you still have the old file, put its entries first.
4. **Upload and final submission.** Three files: `code.zip`, `output.csv`, `chat_transcript.zip`. Upload on the challenge page, or connect the Orchestrate MCP in a new session and ask for the upload. Submissions close 2026-12-13 12:30 UTC; the AI interview window closes 13:30 UTC (both as reported by the Orchestrate MCP in the first session).
5. **Commit and push.** The work above is in the working tree, not committed.

### Deviations from the plan

- The first session stopped twice, so the overnight build window was lost. The items above were finished in a second session on 2026-12-13.
- Models: planner `claude-sonnet-5-5`, judge and repair `claude-opus-5-5`.
- Not in git, by the challenge's rules: `log.txt`, `output.csv`, zips and trace staging (listed in `.git/info/exclude`).
- The dev sample run (`code/runs/dev1/`, 37 of 37 allocation match) predates ffmpeg and the two bug fixes; it was not re-run.

## 1. Problem

A marketing agency has 30 client campaigns and 500 open budget requests. Each request asks where the next dollars should go, given one result to improve (primary metric), one metric to protect (secondary limit), and the evidence visible on a cutoff date (`as_of`). We must return one plan per request in `output.csv`, plus an evaluator that reviews every plan, and a token and cost report.

The requests are not plain optimisation. From reading the data, nearly every scored case hides at least one trap that a naive "fund the best-looking number" policy gets wrong.

## 2. What we learned from the data

Sample set: 37 worked plans. Scored set: 500 requests, 329 distinct questions, 2 to 6 deliveries each.

| Trap family | How it shows up in the data | Cases touched (scored) |
| --- | --- | --- |
| Ineligible scope looks best | `case_scopes.eligible = 0` rows carry the largest counts | most multi-scope cases |
| Future evidence | outcome, secondary or limit rows with `reported_on` or `effective_on` after `as_of` | 142 with a limit after cutoff, 53 outcome, 11 secondary |
| Superseded snapshots | several outcome rows for one delivery (pending, then final, or pilot-final replacing dashboard count) | 136 |
| Measurement notes | `measurement_definition` marks placeholders, planning-deck attributions, incomplete days | 231 |
| Limit versions | provisional, signed, and next-window ad limits on one placement; zero caps; capacity in units | 142+; 17 with unit capacity |
| Uncapped eligible scope | `eligible = 1` with `max_spend_usd` null | 73 |
| Pending results | null counts with `settles_on`; settle date vs `decision_deadline` | 61 |
| Boundary rates | rate exactly at the limit; `>=` floors as well as `<=` caps | spread across all |
| Per-ad economics in the question text | signed value per unit by ad, incentive cost, minimum confirmed outcomes | ~60 |
| Completed A/B tests | 98 comparisons (14 with three arms); arm pooling; did the test isolate one element | ~150 |
| Creative must be looked at | limits that depend on which footage or crop actually played; segment windows | ~50 |
| Test feasibility | per-arm price, one-time fee, recipients per day, result date vs deadline | ~40 |
| Peer benchmarks | competitor ads and peer scopes that are not comparable | some |

Baseline rule confirmed on the worked samples: rank every (ad, scope) pair that is eligible and has a confirmed primary result and a confirmed pass on the secondary limit at the cutoff. Fund in rank order. Each placement takes the least of scope cap room, ad-limit room, and remaining budget. Whatever cannot be backed stays unallocated.

## 3. Goals

1. Every plan is feasible: eligible placements only, within scope caps, ad limits and budget, and `sum(allocations) + unallocated = budget`.
2. Every number in a plan is recomputed from cited records visible at `as_of`.
3. The plan answers the specific question asked (the trap), not only the generic allocation.
4. Creative claims cite a real timestamp, image detail or line of copy the agent actually inspected.
5. Completed tests report every arm on both metrics; proposed tests state arms, the single varied element, what is held fixed, a decision rule on both metrics, and cost and timing when the request gives prices or a result deadline.
6. An evaluator gives one verdict per case over evidence, reasoning and decision, from the agent's trace.
7. Low token cost per request, and a reproducible single command.

Non-goals: a UI, live ad-platform integration, forecasting beyond what a request asks for.

## 4. Users

- Budget reviewer (the grader): reads `output.csv`, wants a defensible allocation and a short rationale.
- Account lead: wants the trap in their question addressed directly.
- Auditor: reads `evaluation.md` and the traces to see how each decision was reached.

## 5. Solution overview

```
request row ─► Evidence tools (deterministic, as_of-aware) ─► Planner agent (LLM, tool use)
                                                              │  submit_plan(plan)
                                                              ▼
                                         Verifier (deterministic, 30+ checks) ──fail──► agent repairs
                                                              │ pass
                                                              ▼
                              output.csv row + trace  ─►  Evaluator (deterministic + LLM judge) ─► evaluation.md
```

Design principle: the model decides what the evidence means; code does the retrieval, the cutoff filtering, the arithmetic and the constraint checks. The model never has to do division in its head and never gets to skip a cap.

### 5.1 Tools (MCP server, Python standard library only)

| Tool | Purpose |
| --- | --- |
| `get_case` | Request row, campaign brief, and the full evidence pack for the case: scopes with eligibility and caps, deliveries, every outcome and secondary snapshot tagged `visible` or `after_cutoff`, limit timeline tagged `active`, `superseded`, `future`, comparisons with both arms, segment metrics, computed rates |
| `query_performance` | Read-only SQL over the seven databases for anything the pack does not pre-join (peer scopes, other cases of the campaign) |
| `get_ads` | Ad copy, CTA, media path, source (campaign or peer) |
| `inspect_creative` | Returns the image, or video frames for a time window, so the model sees what viewers saw |
| `calc` | Cost per outcome, rates, net value, percent-point cushions, counts tolerated under a limit, test cost and result dates |
| `allocate` | Greedy allocation over the model's ranked, admitted candidates under scope caps, ad limits and budget |
| `submit_plan` | Validates the plan and returns violations; accepted plans are final |

### 5.2 Planner agent

One agent run per request. System prompt holds the decision policy (section 6), the output contract, and two worked examples. The evidence pack arrives in the first tool call so a typical case needs three to five turns: get the case, optionally inspect creative or compute, allocate, submit.

### 5.3 Verifier (inside `submit_plan`)

Hard failures (plan rejected): unknown or ineligible scope, ad never delivered in that scope without justification, allocation above scope cap, above an active ad limit, above budget, budget does not reconcile, non-integer-cent amounts, citing a record dated after `as_of`, unknown source IDs, metric values that do not match the recomputed value, `meets_limit` inconsistent with value, operator and limit, funding a placement whose secondary result is failing or not confirmed, malformed JSON shape, analyzed comparison with wrong IDs or arms, proposed test missing `decision_rule`, test cost arithmetic wrong.

Warnings (returned to the agent, logged for the evaluator): fully unallocated budget while a qualifying placement had room, creative recommendation without a reference, rationale that omits the secondary limit.

### 5.4 Evaluator

- Deterministic re-verification of every final row from the raw databases, independent of the agent's own tool path.
- Trace review: which tools were called, whether creative was inspected when a creative claim was made, whether the comparison rows were retrieved when a finding was reported.
- LLM judge with a rubric over Evidence, Reasoning and Decision, run on the trace and plan, in a separate context from the planner.
- Sample-set regression: allocations and unallocated budget compared with the 37 worked plans.
- Output: `evaluation/evaluation.md` with one verdict per `case_id` (pass, pass with notes, fail), reasons and the relevant steps; `evaluation/usage_report.md` from recorded model usage.

## 6. Decision policy (encoded in the prompt and enforced where checkable)

1. Cutoff first. Only records with `reported_on <= as_of` exist. A later snapshot of the same delivery and event replaces an earlier one. Pending rows (`count` null with `settles_on`) are pending, never zero.
2. Qualifying outcome only. Funnel events, planning-deck credits and dashboard placeholders do not count. The outcome row matching `success_event` controls, and the latest signed or final definition wins.
3. Eligibility and room. Fund only `eligible = 1` scopes. Scope cap null means the request budget is the only ceiling. For ad limits use the version in force at `as_of` (latest `effective_on <= as_of` that is also reported by then); provisional versions are superseded and next-window versions are not yet in force. Unit capacity converts to dollars at the placement's observed cost per outcome.
4. Secondary limit is a gate. A placement is fundable only with a confirmed secondary result that satisfies the operator, boundary included. Pending or missing is not a pass.
5. Rank by the stated objective: lowest cost per qualifying outcome, highest net value per dollar (using per-ad signed values or incentive costs when the request states them), or most confirmed outcomes per dollar.
6. Leave the rest. Unbacked money stays in `unallocated_budget_usd`, and the rationale says what would change the plan.
7. Comparisons. Use the recorded comparison and arm IDs. Credit a single element only if the design isolates it. Pool deliveries in an arm when the evidence supports it.
8. Proposed tests. One change, everything else fixed, decision rule on both metrics. With prices: `estimated_cost_usd` = arms x per-arm media + one-time fees; `available_for_test_usd` = budget after rollout; `fits_budget`; `fits_deadline` only when a result date is given.
9. Creative. Look before claiming. Cite the timestamp inside the played window, the image detail, or the exact line of copy.
10. Peers are ideas, not benchmarks, unless goal, audience and window match.

## 7. Features and priority

P0 (must ship)
- Evidence pack with cutoff tagging and limit timeline
- Planner agent with `submit_plan` verification loop
- Parallel runner with per-case cache, resumable, trace capture, usage capture
- `output.csv` writer that meets the contract (UTF-8, LF, compact JSON, null vs 0)
- Deterministic evaluator and both reports
- README with one reproduce command

P1 (high value)
- Creative inspection with video frames at played windows
- LLM judge in the evaluator
- Sample-set regression score in the evaluation report
- Test feasibility calculator (cost, sample size per day, result date)

P2 (if time allows)
- Second-opinion pass: cases the judge fails are re-run once with the judge's reasons
- Creative cards cached per asset to cut repeat vision tokens
- Per-trap accuracy breakdown in the evaluation report

## 8. Success measures

| Measure | Target |
| --- | --- |
| Rows in `output.csv` | 500, every scored `case_id` exactly once |
| Hard-verifier pass rate on final plans | 100% |
| Sample-set allocation match (ad, scope, amount) | 34 of 37 or better |
| Judge pass rate on scored set | 90% or better, with failures re-run |
| Average tokens per request | reported; goal under 60k including cached input |
| Reproduce command | one line |

## 9. Risks

| Risk | Mitigation |
| --- | --- |
| Model access is through the Claude Code CLI login, no API key on this machine | Runner drives `claude -p` with a private MCP config; the same command works with `ANTHROPIC_API_KEY` |
| Rate limits during the 500-case run | bounded concurrency, retry with backoff, resumable cache |
| No ffmpeg on the machine | bundle a static ffmpeg through an npm dependency; fall back to copy and segment data with a logged note |
| Scored cases differ from most samples | hand-audit a stratified set of scored cases against raw data; judge every case |
| Model nondeterminism | cached per-case results; the submitted CSV is the cached run; documented in README |

## 10. Overnight plan

1. Data layer, evidence pack, verifier
2. MCP server and runner; smoke test on 5 cases
3. Sample-set regression; tune policy prompt until allocation match holds
4. Creative inspection tool
5. Full 500-case run
6. Evaluator, judge, re-run failures
7. Reports, README, final contract check of `output.csv`

Left for the participant in the morning: review, package (`code.zip`, `chat_transcript.zip` need this session closed for the trace export), upload, final submission, AI interview.
