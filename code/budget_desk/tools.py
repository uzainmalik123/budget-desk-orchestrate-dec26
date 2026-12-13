"""The planner's tools. Pure functions over the dataset; no model calls here."""
from __future__ import annotations

import ast
import base64
import functools
import hashlib
import json
import math
import operator as op
import os
import re
import shutil
import subprocess
from pathlib import Path

from . import data, verify

CACHE_DIR = Path(os.environ.get("BUDGET_DESK_CACHE", Path(__file__).resolve().parents[1] / ".cache"))

ASSETS_DIR = Path(__file__).resolve().parent / "assets"

# --------------------------------------------------------------------------- calc

_BIN = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv, ast.FloorDiv: op.floordiv,
        ast.Mod: op.mod, ast.Pow: op.pow}
_CMP = {ast.Lt: op.lt, ast.LtE: op.le, ast.Gt: op.gt, ast.GtE: op.ge, ast.Eq: op.eq, ast.NotEq: op.ne}
_FUNCS = {"floor": math.floor, "ceil": math.ceil, "round": round, "min": min, "max": max, "abs": abs, "sum": sum}


def _ev(node):
    if isinstance(node, ast.Expression):
        return _ev(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN:
        return _BIN[type(node.op)](_ev(node.left), _ev(node.right))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        v = _ev(node.operand)
        return -v if isinstance(node.op, ast.USub) else v
    if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in _CMP:
        return _CMP[type(node.ops[0])](_ev(node.left), _ev(node.comparators[0]))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS and not node.keywords:
        return _FUNCS[node.func.id](*[_ev(a) for a in node.args])
    if isinstance(node, (ast.List, ast.Tuple)):
        return [_ev(e) for e in node.elts]
    raise ValueError("only numbers, + - * / // % **, comparisons, and floor/ceil/round/min/max/abs/sum are allowed")


def calc(expressions: list[str]) -> list[dict]:
    out = []
    for e in expressions:
        try:
            v = _ev(ast.parse(e, mode="eval"))
            if isinstance(v, float):
                v = round(v, 6)
            out.append({"expression": e, "value": v})
        except Exception as exc:  # noqa: BLE001 - report to the model
            out.append({"expression": e, "error": str(exc)})
    return out


# --------------------------------------------------------------------------- allocate

def allocate(case_id: str, candidates: list[dict], budget: float | None = None) -> dict:
    """Greedy fill in the given priority order under scope caps, in-force ad limits and budget."""
    pack = data.evidence_pack(case_id)
    scopes = {s["scope_id"]: s for s in pack["scopes"]}
    total_budget = float(pack["request"]["budget_usd"]) if budget is None else float(budget)
    left = total_budget
    scope_used: dict[str, float] = {}
    allocations, notes = [], []
    for c in candidates:
        ad, sid = c.get("ad_id") or c.get("ad_variant_id"), c.get("scope_id")
        if sid not in scopes:
            notes.append(f"{ad}/{sid}: unknown scope, skipped")
            continue
        s = scopes[sid]
        if not s["eligible"]:
            notes.append(f"{ad}/{sid}: scope not eligible, skipped")
            continue
        ceilings = [("remaining budget", left)]
        if s["max_spend_usd"] is not None:
            ceilings.append((f"scope cap ${s['max_spend_usd']:g} less ${scope_used.get(sid, 0):g} already placed", s["max_spend_usd"] - scope_used.get(sid, 0)))
        for lim in s["ad_limits"]:
            if lim["ad_id"] == ad and lim["state"] == "in_force" and lim["max_spend_usd"] is not None:
                ceilings.append((f"{lim['limit_id']} ad limit ${lim['max_spend_usd']:g}", lim["max_spend_usd"]))
        if c.get("cap_usd") is not None:
            ceilings.append(("caller cap", float(c["cap_usd"])))
        name, amt = min(ceilings, key=lambda x: x[1])
        amt = math.floor(max(amt, 0) * 100 + 1e-6) / 100
        if amt <= 0:
            notes.append(f"{ad}/{sid}: no room ({name})")
            continue
        amt = int(amt) if amt == int(amt) else amt
        allocations.append({"ad_variant_id": ad, "scope": {"scope_id": sid}, "allocation_usd": amt})
        notes.append(f"{ad}/{sid}: ${amt:g}, bound by {name}")
        left = round(left - amt, 2)
        scope_used[sid] = scope_used.get(sid, 0) + amt
    left = int(left) if left == int(left) else left
    return {"allocations_json": allocations, "unallocated_budget_usd": left, "budget_usd": total_budget, "notes": notes}


# --------------------------------------------------------------------------- SQL

_FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|attach|detach|pragma|replace|vacuum)\b", re.I)


def query(sql: str, max_rows: int = 200) -> dict:
    if _FORBIDDEN.search(sql) or not sql.lstrip().lower().startswith(("select", "with")):
        return {"error": "read-only: one SELECT statement"}
    try:
        cur = data.all_connection().execute(sql)
        cols = [c[0] for c in cur.description]
        got = cur.fetchmany(max_rows + 1)
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc), "tables": list(data.DBS)}
    return {"columns": cols, "rows": [list(r) for r in got[:max_rows]], "truncated": len(got) > max_rows}


# --------------------------------------------------------------------------- creatives

def ffmpeg_path() -> str | None:
    cands = [os.environ.get("FFMPEG"), shutil.which("ffmpeg")]
    for c in cands:
        if c and Path(c).exists():
            return c
    return None


def video_duration_ms(path: Path) -> int | None:
    ff = ffmpeg_path()
    if not ff:
        return None
    err = subprocess.run([ff, "-hide_banner", "-i", str(path)], capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", err)
    if not m:
        return None
    return int((int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) * 1000)


def _fmt_ts(ms: int) -> str:
    s = ms / 1000
    return f"{int(s // 60):02d}:{s % 60:04.1f}"


def _frame(path: Path, ms: int, width: int) -> bytes | None:
    ff = ffmpeg_path()
    key = hashlib.sha1(f"{path}|{ms}|{width}".encode()).hexdigest()[:16]
    out = CACHE_DIR / "frames" / f"{path.stem[:40]}_{ms}_{key}.jpg"
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([ff, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{ms / 1000:.3f}", "-i", str(path),
                        "-frames:v", "1", "-vf", f"scale={width}:-2", "-q:v", "5", str(out)], capture_output=True)
    return out.read_bytes() if out.exists() and out.stat().st_size else None


def _image_for_model(path: Path, width: int) -> bytes:
    """Downscale a still through ffmpeg when available; otherwise send the file as is."""
    ff = ffmpeg_path()
    if not ff:
        return path.read_bytes()
    key = hashlib.sha1(f"{path}|{width}".encode()).hexdigest()[:16]
    out = CACHE_DIR / "frames" / f"{path.stem[:40]}_still_{key}.jpg"
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", str(path), "-vf",
                        f"scale='min({width},iw)':-2", "-q:v", "4", str(out)], capture_output=True)
    return out.read_bytes() if out.exists() and out.stat().st_size else path.read_bytes()


@functools.lru_cache(maxsize=None)
def _asset_json(name: str) -> dict:
    """Optional pre-built asset files (audio transcripts, creative cards). Missing file means feature off."""
    p = ASSETS_DIR / name
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def audio_transcript(media_path: str, lo_ms: int | None = None, hi_ms: int | None = None) -> dict | None:
    """Speech in a clip, from assets/audio_transcripts.json (built by scripts/transcribe_audio.py).

    Returns None when the clip was never transcribed, so the caller can say audio is unavailable.
    """
    t = _asset_json("audio_transcripts.json").get(media_path)
    if t is None:
        return None
    segs = [g for g in t["segments"] if (hi_ms is None or g["start_ms"] < hi_ms) and (lo_ms is None or g["end_ms"] > lo_ms)]
    return {
        "source": f"machine transcript ({t.get('model', 'speech model')}), language {t.get('language')}; may contain errors, "
                  "so quote it as a machine transcript and prefer on-screen text when the two differ",
        "speech_in_window": [{"start": _fmt_ts(g["start_ms"]), "end": _fmt_ts(g["end_ms"]), "start_ms": g["start_ms"],
                              "end_ms": g["end_ms"], "text": g["text"]} for g in segs],
        "speech_elsewhere_in_clip": len(t["segments"]) - len(segs),
        "note": None if segs else "no speech detected in this window (music, ambient sound or silence)",
    }


def creative_card(media_path: str) -> dict | None:
    """A cached text description of one asset, from assets/creative_cards.json (scripts/build_creative_cards.py)."""
    return _asset_json("creative_cards.json").get(media_path)


def cards_enabled() -> bool:
    return os.environ.get("BUDGET_DESK_CARDS", "") == "1"


def inspect_creative(ad_id: str, start_ms: int | None = None, end_ms: int | None = None, frames: int = 6,
                     look: bool = False) -> list[dict]:
    """Return MCP content blocks: a text header, then the image or sampled video frames.

    With BUDGET_DESK_CARDS=1 and a cached creative card, a call without a time window and without
    look=true returns the card as text only (no image tokens). A window or look=true always returns pixels.
    """
    ad = data.rows("ads", "select * from ads where ad_id=?", (ad_id,))
    if not ad:
        return [{"type": "text", "text": json.dumps({"error": f"unknown ad {ad_id}"})}]
    ad = ad[0]
    header = {"ad_id": ad_id, "brand": ad["brand"], "ad_source": ad["ad_source"], "ad_copy": ad["ad_copy"], "cta": ad["cta"],
              "media_path": ad["media_path"] or None}
    if not ad["media_path"]:
        header["media"] = "none: this ad is text only (copy and CTA are the whole creative)"
        return [{"type": "text", "text": json.dumps(header, ensure_ascii=False)}]
    # media_path holds one file, or several newline-separated files for a carousel ad.
    rel_paths = [p.strip() for p in ad["media_path"].splitlines() if p.strip()]
    paths = [data.DATASET_DIR / p for p in rel_paths]
    if not paths or any(not p.exists() for p in paths):
        header["error"] = "media file missing: " + ", ".join(r for r, p in zip(rel_paths, paths) if not p.exists())
        return [{"type": "text", "text": json.dumps(header, ensure_ascii=False)}]
    if len(paths) > 1:
        header["media_path"] = rel_paths
    path = paths[0]
    card = creative_card(ad["media_path"]) if cards_enabled() else None
    if card and not look and start_ms is None and end_ms is None:
        header["media"] = ("creative card (cached description of this asset, written once from the pixels). "
                           "Call again with look=true, or with start_ms/end_ms for a video window, to see the pixels yourself "
                           "before citing a timestamp or a detail the card does not state.")
        header["creative_card"] = card
        return [{"type": "text", "text": json.dumps(header, ensure_ascii=False)}]
    if all(p.suffix.lower() in (".jpg", ".jpeg", ".png") for p in paths):
        if len(paths) == 1:
            header["media"] = "still image follows"
            img = _image_for_model(path, 768)
            return [{"type": "text", "text": json.dumps(header, ensure_ascii=False)},
                    {"type": "image", "data": base64.b64encode(img).decode(), "mimeType": "image/jpeg"}]
        header["media"] = f"carousel of {len(paths)} still images follows, in the order viewers swipe through them"
        content = [{"type": "text", "text": json.dumps(header, ensure_ascii=False)}]
        for i, (rel, p) in enumerate(zip(rel_paths, paths), 1):
            content.append({"type": "text", "text": f"image {i} of {len(paths)}: {rel}"})
            content.append({"type": "image", "data": base64.b64encode(_image_for_model(p, 640)).decode(), "mimeType": "image/jpeg"})
        return content
    if len(paths) > 1:
        header["error"] = "mixed or multi-file video media is not supported; only the first file is shown"
    if not ffmpeg_path():
        header["error"] = ("video frames unavailable: ffmpeg not found (install ffmpeg or set FFMPEG=/path/to/ffmpeg). "
                           "Do not describe what the video shows; rely on copy, CTA and segment metrics, and say the footage was not inspected.")
        return [{"type": "text", "text": json.dumps(header, ensure_ascii=False)}]
    dur = video_duration_ms(path) or 0
    lo = max(0, int(start_ms or 0))
    hi = min(dur, int(end_ms)) if end_ms else dur
    if hi <= lo:
        hi = dur
    n = max(1, min(int(frames or 6), 10))
    if n == 1:
        stamps = [lo]
    else:
        last = max(lo, hi - 120)
        stamps = sorted({int(lo + (last - lo) * i / (n - 1)) for i in range(n)})
    header.update({"media": "video frames follow, each labelled with its timestamp from the start of the linked original video",
                   "video_duration_ms": dur, "window_ms": [lo, hi], "frame_timestamps_ms": stamps,
                   "note": "Timestamps are positions in the original file."})
    speech = audio_transcript(ad["media_path"], lo, hi)
    if speech is None:
        header["audio"] = "No audio transcript is available for this clip. Do not state what is said in it."
    else:
        header["audio"] = speech
    content = [{"type": "text", "text": json.dumps(header, ensure_ascii=False)}]
    for ms in stamps:
        img = _frame(path, ms, 448)
        if img:
            content.append({"type": "text", "text": f"frame at {_fmt_ts(ms)} ({ms} ms)"})
            content.append({"type": "image", "data": base64.b64encode(img).decode(), "mimeType": "image/jpeg"})
    return content


# --------------------------------------------------------------------------- submit

BLOCKING_WARNINGS = {
    "funded_without_delivery", "funded_without_passing_secondary", "funded_without_confirmed_outcome",
    "secondary_provenance", "primary_provenance", "test_budget", "comparison_unused", "primary_name", "secondary_name",
    "primary_unit", "evidence_coverage", "allocation_extra_keys", "unknown_id_in_text", "rationale_length",
}


def submit_plan(case_id: str, plan: dict, confirm_warnings: bool = False) -> dict:
    plan = dict(plan)
    plan["case_id"] = case_id
    rep = verify.verify_plan(case_id, plan)
    blocking = [w for w in rep.warnings if w["code"] in BLOCKING_WARNINGS]
    info = [w for w in rep.warnings if w["code"] not in BLOCKING_WARNINGS]
    if rep.errors:
        return {"accepted": False, "errors": rep.errors, "warnings": blocking + info,
                "next": "Fix every error and call submit_plan again with the full corrected plan."}
    if blocking and not confirm_warnings:
        return {"accepted": False, "errors": [], "warnings": blocking + info,
                "next": "Review each warning against the evidence. Fix the ones that are real problems. If a warning describes something you intend, call submit_plan again with confirm_warnings=true and make sure the rationale explains it."}
    return {"accepted": True, "plan": plan, "warnings": blocking + info, "checks_passed": rep.checks}
