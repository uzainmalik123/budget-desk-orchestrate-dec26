# Token usage and cost report

Run: `final`, the full-dataset run that produced the submitted `output.csv`. Requests in the run: 500.

Counts come from the usage block the Claude Code CLI returns for every agent run (`modelUsage`), summed per case from `runs/final/<case_id>.json`. Costs are the CLI's list-price estimates. A model call is one agent turn (one request to the model). Cases that were re-planned after review count only their final run here; the superseded runs are noted at the end.

## Planner agent (produces output.csv)

| Provider | Model | Model calls | Input tokens (uncached) | Cache-write tokens | Cache-read tokens | Output tokens | Total tokens | Est. cost USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Anthropic | claude-opus-5-5 | 298 | 450 | 674,865 | 2,698,067 | 237,634 | 3,611,016 | 10.69 |
| Anthropic | claude-sonnet-5-5 | 2545 | 4,326 | 4,325,773 | 18,250,906 | 1,318,220 | 23,899,225 | 32.32 |

- Input tokens including cache: 25,954,387. Output tokens: 1,555,854.
- Total tokens: 27,510,241. Average per request: 55,020.
- Estimated total cost: $43.01. Estimated cost per request: $0.0860.
- Model calls: 2,843 (average 5.7 per request).

## Evaluator judge (produces evaluation.md)

| Provider | Model | Model calls | Input tokens (uncached) | Cache-write tokens | Cache-read tokens | Output tokens | Total tokens | Est. cost USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Anthropic | claude-opus-5-5 | 500 | 1,000 | 3,515,880 | 483,046 | 425,570 | 4,425,496 | 36.74 |

- Total tokens: 4,425,496. Average per request: 8,850.
- Estimated total cost: $36.74. Estimated cost per request: $0.0735.
- Model calls: 500.

## Overall

- Providers and models: Anthropic, claude-opus-5-5, claude-sonnet-5-5.
- Total model calls: 3,343.
- Total input tokens (including cache reads and writes): 29,954,313. Total output tokens: 1,981,424.
- Total tokens: 31,935,737. Average per request: 63,871.
- Estimated total cost: $79.75. Estimated cost per request: $0.1595.

## Earlier attempts not in the totals above

Each case counts once above, with the run that produced its row in `output.csv`. The replaced planner attempts are kept on disk and cost:

| Folder | Why replaced | Records | Total tokens | Est. cost USD |
| --- | --- | ---: | ---: | ---: |
| `runs/final/superseded/` | re-planned after a failed review (repair pass) | 36 | 2,858,147 | 4.41 |
| `runs/final/pre_video/` | re-planned once video frames could be inspected | 75 | 5,849,073 | 11.65 |
| `runs/final/pre_sqlfix/` | re-planned after the read-only SQL tool was fixed | 7 | 706,395 | 1.75 |
| `runs/final/pre_carousel/` | re-planned after carousel images became visible | 6 | 387,588 | 0.56 |

- Estimated planner cost of replaced attempts: $18.37. A folder keeps one record per case (the latest one replaced there).
- Judge calls on replaced plans are not retained (the per-case evaluation record is overwritten), so their cost is not in this report. The first full judging pass plus re-judging of about 125 re-planned cases is roughly 1.25 times the judge total above.
- Not included: sample-set development runs (`runs/dev1/`), building the optional creative cards (about $2.20 for 80 assets) and local audio transcription (no model API).

## How tokens are kept down

- The evidence pack is pre-joined and cutoff-tagged in code, so a typical case needs one retrieval call instead of many SQL round trips.
- Arithmetic, allocation and verification run in tools, not in model output.
- The system prompt is identical for every case and is served from the prompt cache (cache-read tokens above).
- Results are cached per case, so a resumed run never pays twice for an accepted plan.
