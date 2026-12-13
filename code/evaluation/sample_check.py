"""Compare a sample-set run with the worked plans in dataset/sample_output.csv."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from budget_desk import data, runner  # noqa: E402


def alloc_set(a):
    return sorted((x["ad_variant_id"], x["scope"]["scope_id"], round(float(x["allocation_usd"]), 2)) for x in a)


def compare(run_dir: Path) -> dict:
    gold = {r["case_id"]: r for r in csv.DictReader(open(data.DATASET_DIR / "sample_output.csv", newline="", encoding="utf-8"))}
    rows = []
    for cid, g in gold.items():
        rec = runner.load(run_dir, cid)
        if not rec or not rec.get("accepted"):
            rows.append({"case_id": cid, "match": False, "note": "no accepted plan"})
            continue
        ga, pa = alloc_set(json.loads(g["allocations_json"])), alloc_set(rec["plan"]["allocations_json"])
        gc = [c.get("status") for c in json.loads(g["comparisons_json"])]
        pc = [c.get("status") for c in rec["plan"]["comparisons_json"]]
        rows.append({"case_id": cid, "match": ga == pa, "gold": ga, "plan": pa,
                     "unalloc_match": abs(float(g["unallocated_budget_usd"]) - float(rec["plan"]["unallocated_budget_usd"])) < 0.01,
                     "comparison_statuses_match": sorted(gc) == sorted(pc), "gold_cmp": gc, "plan_cmp": pc,
                     "creative_gold": len(json.loads(g["creative_recommendations_json"])), "creative_plan": len(rec["plan"]["creative_recommendations_json"])})
    return {"n": len(rows), "allocation_match": sum(r["match"] for r in rows), "rows": rows}


if __name__ == "__main__":
    res = compare(Path(sys.argv[1]))
    print(f"allocation match {res['allocation_match']}/{res['n']}")
    for r in res["rows"]:
        if not r["match"] or not r.get("comparison_statuses_match", True) or r.get("creative_gold") != r.get("creative_plan"):
            print(json.dumps(r))
