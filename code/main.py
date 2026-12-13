#!/usr/bin/env python3
"""Budget Desk entry point.

    python3 code/main.py                      # plan the 500 scored requests, write ./output.csv
    python3 code/main.py --set sample         # plan the 37 sample requests, write runs/<run>/sample_output.csv
    python3 code/main.py --cases case_36 case_37

Runs are cached per case under code/runs/<run>/ and resume where they stopped.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from budget_desk import data, runner, verify  # noqa: E402

REPO = Path(__file__).resolve().parents[1]


def cell(v):
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))


def num(v):
    return str(int(v)) if float(v) == int(v) else f"{v:.2f}".rstrip("0").rstrip(".")


def write_csv(case_ids, run_dir: Path, dest: Path) -> list[str]:
    missing = []
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(verify.COLUMNS)
    for cid in case_ids:
        rec = runner.load(run_dir, cid)
        if not rec or not rec.get("accepted"):
            missing.append(cid)
            continue
        p = rec["plan"]
        w.writerow([cid, cell(p["allocations_json"]), num(p["unallocated_budget_usd"]), cell(p["decision_metrics_json"]),
                    cell(p["creative_recommendations_json"]), cell(p["comparisons_json"]), cell(p["evidence_refs_json"]),
                    " ".join(p["rationale"].split())])
    dest.write_text(buf.getvalue(), encoding="utf-8", newline="")
    return missing


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", choices=["scored", "sample"], default="scored")
    ap.add_argument("--cases", nargs="*")
    ap.add_argument("--run", default="final", help="run name (cache folder under code/runs/)")
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--force", action="store_true", help="ignore cached results")
    ap.add_argument("--backend", choices=["cli", "sdk"], default="cli",
                    help="cli: Claude Code CLI with the MCP tool server (default, used for the submitted run). "
                         "sdk: Anthropic Python SDK, needs `pip install anthropic` and ANTHROPIC_API_KEY")
    ap.add_argument("--keep", metavar="NAME", help="with --force: copy each replaced accepted record to runs/<run>/<NAME>/ first")
    ap.add_argument("--csv-only", action="store_true", help="only rebuild the CSV from cached results")
    args = ap.parse_args()

    ids = args.cases or data.case_ids(args.set)
    run_dir = Path(__file__).resolve().parent / "runs" / args.run
    if not args.csv_only:
        runner.run_many(ids, run_dir, args.model, workers=args.workers, force=args.force,
                        keep_dir=run_dir / args.keep if args.keep else None, backend=args.backend)
    dest = REPO / "output.csv" if args.set == "scored" and not args.cases else run_dir / f"{args.set}_output.csv"
    missing = write_csv(ids, run_dir, dest)
    print(f"wrote {dest} with {len(ids) - len(missing)} of {len(ids)} rows")
    if missing:
        print("no accepted plan for:", " ".join(missing))
        sys.exit(1)


if __name__ == "__main__":
    main()
