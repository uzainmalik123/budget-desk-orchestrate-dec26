# Token usage and cost report

Run: `final`, the full-dataset run that produced the submitted `output.csv`. Requests in the run: 500.

Counts come from the usage block the Claude Code CLI returns for every agent run (`modelUsage`), summed per case from `runs/final/<case_id>.json`. Costs are the CLI's list-price estimates. A model call is one agent turn (one request to the model). Cases that were re-planned after review count only their final run here; the superseded runs are noted at the end.

## Planner agent (produces output.csv)

| Provider | Model | Model calls | Input tokens (uncached) | Cache-write tokens | Cache-read tokens | Output tokens | Total tokens | Est. cost USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Anthropic | claude-opus-5-5 | 284 | 452 | 494,631 | 2,442,200 | 219,755 | 3,157,038 | 8.84 |
| Anthropic | claude-sonnet-5-5 | 2566 | 4,360 | 4,240,957 | 18,259,723 | 1,331,815 | 23,836,855 | 32.12 |

- Input tokens including cache: 25,442,323. Output tokens: 1,551,570.
- Total tokens: 26,993,893. Average per request: 53,987.
- Estimated total cost: $40.96. Estimated cost per request: $0.0819.
- Model calls: 2,850 (average 5.7 per request).

## Evaluator judge (produces evaluation.md)

| Provider | Model | Model calls | Input tokens (uncached) | Cache-write tokens | Cache-read tokens | Output tokens | Total tokens | Est. cost USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Anthropic | claude-opus-5-5 | 500 | 1,000 | 3,507,674 | 479,481 | 445,076 | 4,433,231 | 37.06 |

- Total tokens: 4,433,231. Average per request: 8,866.
- Estimated total cost: $37.06. Estimated cost per request: $0.0741.
- Model calls: 500.

## Overall

- Providers and models: Anthropic, claude-opus-5-5, claude-sonnet-5-5.
- Total model calls: 3,350.
- Total input tokens (including cache reads and writes): 29,430,478. Total output tokens: 1,996,646.
- Total tokens: 31,427,124. Average per request: 62,854.
- Estimated total cost: $78.02. Estimated cost per request: $0.1560.

## How tokens are kept down

- The evidence pack is pre-joined and cutoff-tagged in code, so a typical case needs one retrieval call instead of many SQL round trips.
- Arithmetic, allocation and verification run in tools, not in model output.
- The system prompt is identical for every case and is served from the prompt cache (cache-read tokens above).
- Results are cached per case, so a resumed run never pays twice for an accepted plan.
