"""Evidence retrieval for one marketing request.

Everything here is deterministic and cutoff-aware: every record that carries a
date is tagged with whether it was visible at the request's ``as_of`` date, so
the planner and the verifier share one definition of "evidence available".
"""
from __future__ import annotations

import csv
import functools
import os
import re
import sqlite3
from pathlib import Path

DATASET_DIR = Path(os.environ.get("BUDGET_DESK_DATASET", Path(__file__).resolve().parents[2] / "dataset"))

DBS = {
    "case_scopes": "case_scopes",
    "ad_limits": "ad_limits",
    "ads": "ads",
    "delivery_report": "delivery_report",
    "outcome_reports": "outcome_reports",
    "secondary_reports": "secondary_reports",
    "ab_tests": "ab_tests",
    "video_segment_metrics": "video_segment_metrics",
}


def _connect(name: str) -> sqlite3.Connection:
    con = sqlite3.connect(f"file:{DATASET_DIR / (name + '.sqlite')}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def rows(db: str, sql: str, args: tuple = ()) -> list[dict]:
    con = _connect(db)
    try:
        return [dict(r) for r in con.execute(sql, args)]
    finally:
        con.close()


@functools.lru_cache(maxsize=None)
def all_connection() -> sqlite3.Connection:
    """One in-memory connection with every table attached, for ad hoc SQL."""
    # uri=True is required for the read-only "file:...?mode=ro" ATTACH below on SQLite builds
    # that do not enable URI filenames by default.
    con = sqlite3.connect(":memory:", check_same_thread=False, uri=True)
    con.row_factory = sqlite3.Row
    for name in DBS:
        con.execute(f"ATTACH DATABASE 'file:{DATASET_DIR / (name + '.sqlite')}?mode=ro' AS {name}_db")
    con.execute("PRAGMA query_only = ON")
    return con


@functools.lru_cache(maxsize=None)
def requests() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for fname, kind in (("sample_marketing_requests.csv", "sample"), ("marketing_requests.csv", "scored")):
        with open(DATASET_DIR / fname, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                r["_set"] = kind
                out[r["case_id"]] = r
    return out


def case_ids(kind: str) -> list[str]:
    return [c for c, r in requests().items() if r["_set"] == kind]


@functools.lru_cache(maxsize=None)
def briefs() -> dict[str, dict]:
    out = {}
    for p in sorted((DATASET_DIR / "campaign_briefs").glob("*.md")):
        text = p.read_text(encoding="utf-8")
        m = re.search(r"`(campaign_\d+)`", text)
        if m:
            out[m.group(1)] = {"file": f"campaign_briefs/{p.name}", "text": text.strip()}
    return out


def _num(v):
    if v is None or v == "":
        return None
    f = float(v)
    return int(f) if f == int(f) else f


def _r(v, n=2):
    return None if v is None else round(v, n)


def id_num(source_id: str) -> int:
    m = re.search(r"(\d+)$", source_id)
    return int(m.group(1)) if m else 0


def limit_states(limits: list[dict], as_of: str) -> list[dict]:
    """Tag each ad limit row with the state it had on ``as_of``.

    in_force      latest version by effective date among rows already reported and effective
    superseded    reported and effective, but a later version replaced it
    not_yet_effective  reported by the cutoff, takes effect after it (next window)
    after_cutoff  not published by the cutoff, so it did not exist for this decision
    """
    out = []
    live: dict[tuple, dict] = {}
    for lim in limits:
        lim = dict(lim)
        if lim["reported_on"] > as_of:
            lim["state"] = "after_cutoff"
        elif lim["effective_on"] > as_of:
            lim["state"] = "not_yet_effective"
        else:
            lim["state"] = "superseded"
            key = (lim["scope_id"], lim["ad_id"])
            cur = live.get(key)
            rank = (lim["effective_on"], lim["reported_on"], id_num(lim["limit_id"]))
            if cur is None or rank > cur["_rank"]:
                live[key] = lim
                lim["_rank"] = rank
        out.append(lim)
    for lim in live.values():
        lim["state"] = "in_force"
    for lim in out:
        lim.pop("_rank", None)
    return out


def rate_pct(num, den):
    if num is None or den in (None, 0):
        return None
    return 100.0 * num / den


def meets(value, operator: str, limit: float):
    if value is None:
        return None
    # Compare on exact fractions where possible; guard float noise at the boundary.
    eps = 1e-9
    if operator == "<=":
        return value <= limit + eps
    if operator == ">=":
        return value >= limit - eps
    if operator == "<":
        return value < limit - eps
    if operator == ">":
        return value > limit + eps
    raise ValueError(f"unknown operator {operator}")


def evidence_pack(case_id: str) -> dict:
    req = requests()[case_id]
    as_of = req["as_of"]
    success_event = req["success_event"]
    sec_metric = req["secondary_metric"]
    operator = req["secondary_operator"]
    limit = float(req["secondary_limit_pct"])

    scopes = rows("case_scopes", "select * from case_scopes where case_id=? order by scope_id", (case_id,))
    scope_ids = [s["scope_id"] for s in scopes]
    ph = ",".join("?" * len(scope_ids)) or "''"
    limits = limit_states(
        rows("ad_limits", f"select * from ad_limits where scope_id in ({ph}) order by scope_id, ad_id, effective_on", tuple(scope_ids)),
        as_of,
    )
    deliveries = rows("delivery_report", f"select * from delivery_report where scope_id in ({ph}) order by delivery_id", tuple(scope_ids))
    del_ids = [d["delivery_id"] for d in deliveries]
    dph = ",".join("?" * len(del_ids)) or "''"
    outcomes = rows("outcome_reports", f"select * from outcome_reports where delivery_id in ({dph}) order by reported_on, report_id", tuple(del_ids))
    secondaries = rows("secondary_reports", f"select * from secondary_reports where delivery_id in ({dph}) order by reported_on, report_id", tuple(del_ids))
    ab = rows("ab_tests", f"select * from ab_tests where delivery_id in ({dph}) order by comparison_id, arm_id, delivery_id", tuple(del_ids))
    segs = rows("video_segment_metrics", f"select * from video_segment_metrics where delivery_id in ({dph}) order by delivery_id, segment_start_ms", tuple(del_ids))
    ads = rows("ads", "select * from ads where campaign_id=? order by ad_id", (req["campaign_id"],))
    ad_by_id = {a["ad_id"]: a for a in ads}

    def vis(date):
        return "visible" if date <= as_of else "after_cutoff"

    pack_scopes = []
    candidates = []
    for s in scopes:
        sd = []
        for d in [x for x in deliveries if x["scope_id"] == s["scope_id"]]:
            d_out = [o for o in outcomes if o["delivery_id"] == d["delivery_id"]]
            d_sec = [o for o in secondaries if o["delivery_id"] == d["delivery_id"]]
            out_rows = []
            for o in d_out:
                out_rows.append({
                    "report_id": o["report_id"], "event": o["event"], "stage": o["stage"], "count": o["count"],
                    "reported_on": o["reported_on"], "settles_on": o["settles_on"],
                    "measurement_definition": o["measurement_definition"], "visibility": vis(o["reported_on"]),
                    "is_success_event": o["event"] == success_event and o["stage"] == "outcome",
                })
            sec_rows = []
            for o in d_sec:
                sec_rows.append({
                    "report_id": o["report_id"], "metric": o["metric"], "numerator": o["numerator"],
                    "denominator": o["denominator"], "rate_pct": _r(rate_pct(o["numerator"], o["denominator"]), 4),
                    "window_days": o["window_days"], "reported_on": o["reported_on"], "settles_on": o["settles_on"],
                    "visibility": vis(o["reported_on"]), "is_request_metric": o["metric"] == sec_metric,
                })
            # Latest visible snapshot of the qualifying outcome and of the request's secondary metric.
            cur_out = [o for o in out_rows if o["is_success_event"] and o["visibility"] == "visible"]
            cur_out = cur_out[-1] if cur_out else None
            cur_sec = [o for o in sec_rows if o["is_request_metric"] and o["visibility"] == "visible"]
            cur_sec = cur_sec[-1] if cur_sec else None
            spend = d["spend_usd"]
            q = cur_out["count"] if cur_out else None
            if cur_out is None:
                p_status = "unavailable"
            elif q is None:
                p_status = "pending"
            else:
                p_status = "confirmed"
            if cur_sec is None:
                s_status, s_val = "unavailable", None
            elif cur_sec["numerator"] is None:
                s_status, s_val = "pending", None
            elif not cur_sec["denominator"]:
                s_status, s_val = "unavailable", None
            else:
                s_status, s_val = "confirmed", rate_pct(cur_sec["numerator"], cur_sec["denominator"])
            current = {
                "note": "Latest snapshot visible at as_of. Read measurement_definition notes before trusting it; a note can make another row the controlling one.",
                "delivery_visible": d["delivery_date"] <= as_of,
                "outcome_report_id": cur_out["report_id"] if cur_out else None,
                "qualifying_outcomes": q,
                "primary_status": p_status,
                "outcome_settles_on": cur_out["settles_on"] if cur_out else None,
                "cost_per_outcome_usd": _r(spend / q, 4) if q else None,
                "outcomes_per_100_usd": _r(100 * q / spend, 4) if q is not None and spend else None,
                "secondary_report_id": cur_sec["report_id"] if cur_sec else None,
                "secondary_numerator": cur_sec["numerator"] if cur_sec else None,
                "secondary_denominator": cur_sec["denominator"] if cur_sec else None,
                "secondary_rate_pct": _r(s_val, 4),
                "secondary_status": s_status,
                "secondary_settles_on": cur_sec["settles_on"] if cur_sec else None,
                "meets_limit": meets(s_val, operator, limit),
            }
            ad = ad_by_id.get(d["ad_id"], {})
            entry = {
                "delivery_id": d["delivery_id"], "ad_id": d["ad_id"], "ad_source": ad.get("ad_source"),
                "delivery_date": d["delivery_date"], "impressions": d["impressions"], "clicks": d["clicks"],
                "interactions": d["interactions"], "video_starts": d["video_starts"], "spend_usd": _num(d["spend_usd"]),
                "ctr_pct": _r(rate_pct(d["clicks"], d["impressions"]), 3),
                "outcome_reports": out_rows, "secondary_reports": sec_rows, "current": current,
                "comparison_arms": [f'{a["comparison_id"]}/{a["arm_id"]}' for a in ab if a["delivery_id"] == d["delivery_id"]],
                "video_segments": [
                    {
                        "segment_report_id": g["segment_report_id"], "start_ms": g["segment_start_ms"], "end_ms": g["segment_end_ms"],
                        "playbacks_at_start": g["playbacks_at_start"], "playbacks_at_end": g["playbacks_at_end"],
                        "cta_clicks": g["cta_clicks"],
                        "cta_clicks_per_100_playbacks_at_start": _r(rate_pct(g["cta_clicks"], g["playbacks_at_start"]), 3),
                        "retention_pct": _r(rate_pct(g["playbacks_at_end"], g["playbacks_at_start"]), 2),
                        "reported_on": g["reported_on"], "visibility": vis(g["reported_on"]),
                    }
                    for g in segs if g["delivery_id"] == d["delivery_id"]
                ],
            }
            sd.append(entry)
            candidates.append((s, entry))
        pack_scopes.append({
            "scope_id": s["scope_id"],
            "eligible": bool(s["eligible"]),
            "max_spend_usd": _num(s["max_spend_usd"]),
            "cap_note": (
                "not eligible, cannot be funded" if not s["eligible"]
                else "no scope cap recorded; the request budget and any ad limit are the ceiling" if s["max_spend_usd"] is None
                else "closed, zero room" if s["max_spend_usd"] == 0 else "scope cap applies across all ads in this scope"
            ),
            "market": {k: s[k] for k in ("country", "region", "audience", "platform", "channel", "device", "os", "language", "age_band")},
            "ad_limits": [
                {k: lim[k] for k in ("limit_id", "ad_id", "max_spend_usd", "remaining_capacity", "effective_on", "reported_on", "state", "reason")}
                for lim in limits if lim["scope_id"] == s["scope_id"]
            ],
            "deliveries": sd,
        })

    comparisons: dict[str, dict] = {}
    for a in ab:
        c = comparisons.setdefault(a["comparison_id"], {"comparison_id": a["comparison_id"], "arms": {}})
        arm = c["arms"].setdefault(a["arm_id"], {"arm_id": a["arm_id"], "deliveries": []})
        arm["deliveries"].append({
            "delivery_id": a["delivery_id"], "assignment_method": a["assignment_method"],
            "changed_element": a["changed_element"], "held_fixed": a["held_fixed"],
            "reported_on": a["reported_on"], "visibility": vis(a["reported_on"]),
        })
    comp_list = []
    for c in comparisons.values():
        c["arms"] = list(c["arms"].values())
        c["visibility"] = "visible" if all(d["visibility"] == "visible" for arm in c["arms"] for d in arm["deliveries"]) else "after_cutoff (not a completed comparison at as_of)"
        comp_list.append(c)

    used_ads = {d["ad_id"] for d in deliveries}
    brief = briefs().get(req["campaign_id"], {})
    return {
        "request": {k: (v if v != "" else None) for k, v in req.items() if not k.startswith("_")},
        "brief": brief,
        "ads": [
            {"ad_id": a["ad_id"], "ad_source": a["ad_source"], "brand": a["brand"], "ad_copy": a["ad_copy"], "cta": a["cta"],
             "media_path": a["media_path"] or None, "delivered_in_this_case": a["ad_id"] in used_ads}
            for a in ads
        ],
        "scopes": pack_scopes,
        "comparisons": comp_list,
        "peer_note": "Peer ads are listed under ads with ad_source=peer. Their deliveries, if any, are reachable with query_performance (peer scopes have case_id NULL).",
    }


def peer_evidence(campaign_id: str, as_of: str) -> list[dict]:
    """Peer deliveries for a campaign's peer ads, with their reports."""
    ads = rows("ads", "select * from ads where campaign_id=? and ad_source='peer'", (campaign_id,))
    out = []
    for a in ads:
        dels = rows("delivery_report", "select * from delivery_report where ad_id=?", (a["ad_id"],))
        for d in dels:
            sc = rows("case_scopes", "select * from case_scopes where scope_id=?", (d["scope_id"],))
            if sc and sc[0]["case_id"] is not None:
                continue
            d = dict(d)
            d["scope"] = {k: v for k, v in (sc[0] if sc else {}).items() if v is not None}
            d["outcome_reports"] = [
                dict(o, visibility="visible" if o["reported_on"] <= as_of else "after_cutoff")
                for o in rows("outcome_reports", "select * from outcome_reports where delivery_id=? order by reported_on", (d["delivery_id"],))
            ]
            d["secondary_reports"] = [
                dict(o, visibility="visible" if o["reported_on"] <= as_of else "after_cutoff")
                for o in rows("secondary_reports", "select * from secondary_reports where delivery_id=? order by reported_on", (d["delivery_id"],))
            ]
            d["brand"] = a["brand"]
            out.append(d)
    return out


def known_ids(case_id: str) -> dict[str, dict]:
    """Every source ID a plan for this case may cite, with its date for cutoff checks."""
    pack = evidence_pack(case_id)
    req = pack["request"]
    ids: dict[str, dict] = {case_id: {"kind": "request", "date": None}, req["campaign_id"]: {"kind": "brief", "date": None}}
    for a in pack["ads"]:
        ids[a["ad_id"]] = {"kind": "ad", "date": None}
    for s in pack["scopes"]:
        ids[s["scope_id"]] = {"kind": "scope", "date": None}
        for lim in s["ad_limits"]:
            ids[lim["limit_id"]] = {"kind": "ad_limit", "date": lim["reported_on"], "state": lim["state"]}
        for d in s["deliveries"]:
            ids[d["delivery_id"]] = {"kind": "delivery", "date": d["delivery_date"]}
            for o in d["outcome_reports"]:
                ids[o["report_id"]] = {"kind": "outcome_report", "date": o["reported_on"]}
            for o in d["secondary_reports"]:
                ids[o["report_id"]] = {"kind": "secondary_report", "date": o["reported_on"]}
            for g in d["video_segments"]:
                ids[g["segment_report_id"]] = {"kind": "video_segment", "date": g["reported_on"]}
    for c in pack["comparisons"]:
        dates = [d["reported_on"] for arm in c["arms"] for d in arm["deliveries"]]
        ids[c["comparison_id"]] = {"kind": "comparison", "date": max(dates) if dates else None}
    for d in peer_evidence(req["campaign_id"], req["as_of"]):
        ids[d["delivery_id"]] = {"kind": "peer_delivery", "date": d["delivery_date"]}
        ids[d["scope_id"]] = {"kind": "peer_scope", "date": None}
        for o in d["outcome_reports"] + d["secondary_reports"]:
            ids[o["report_id"]] = {"kind": "peer_report", "date": o["reported_on"]}
    return ids
