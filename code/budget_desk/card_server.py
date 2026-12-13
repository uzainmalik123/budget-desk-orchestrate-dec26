"""MCP stdio server used only by scripts/build_creative_cards.py.

It shows one media asset to a describing agent (view_asset) and stores the
description it writes (save_card). The asset is fixed by BUDGET_DESK_CARD_MEDIA,
the output file by BUDGET_DESK_CARD_OUT. Standard library only.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from budget_desk import data, tools  # noqa: E402

MEDIA = os.environ.get("BUDGET_DESK_CARD_MEDIA", "")
OUT = os.environ.get("BUDGET_DESK_CARD_OUT")
IS_VIDEO = MEDIA.lower().endswith(".mp4")

CARD_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string", "description": "Two or three sentences: what a viewer sees, in order."},
        "on_screen_text": {"type": "array", "items": {"type": "string"}, "description": "Every caption, headline, price, badge or logo text that is legible, verbatim."},
        "people_and_setting": {"type": "string"},
        "product_visibility": {"type": "string", "description": "Where and how clearly the product appears."},
        "timeline": {"type": "array", "description": "Video only: one entry per frame you were shown.",
                     "items": {"type": "object", "properties": {"at": {"type": "string", "description": "mm:ss.s"}, "shows": {"type": "string"}}, "required": ["at", "shows"]}},
        "spoken_lines": {"type": "array", "items": {"type": "string"}, "description": "Video only: lines from the machine transcript, with timestamps, if any."},
        "not_determinable": {"type": "string", "description": "What cannot be told from these frames (for example anything between sampled frames)."},
    },
    "required": ["summary", "on_screen_text", "people_and_setting", "product_visibility", "not_determinable"],
}

TOOLS = [
    {"name": "view_asset",
     "description": "Show the asset: the still image, or frames sampled across a time window of the video with timestamps and any machine transcript. For video call it for the whole clip first (no arguments), then again with start_ms/end_ms for any stretch you need to see more closely.",
     "inputSchema": {"type": "object", "properties": {"start_ms": {"type": "integer"}, "end_ms": {"type": "integer"}, "frames": {"type": "integer"}}}},
    {"name": "save_card", "description": "Store the finished creative card for this asset. Call once.",
     "inputSchema": {"type": "object", "properties": {"card": CARD_SCHEMA}, "required": ["card"]}},
]
_seen: list[int] = []


def _ad_for_media() -> str | None:
    r = data.rows("ads", "select ad_id from ads where media_path=? order by ad_id limit 1", (MEDIA,))
    return r[0]["ad_id"] if r else None


def call_tool(name: str, args: dict) -> list[dict]:
    if name == "view_asset":
        ad = _ad_for_media()
        if not ad:
            return [{"type": "text", "text": json.dumps({"error": f"no ad uses {MEDIA}"})}]
        content = tools.inspect_creative(ad, args.get("start_ms"), args.get("end_ms"), args.get("frames") or 10, look=True)
        try:
            _seen.extend(json.loads(content[0]["text"]).get("frame_timestamps_ms") or [])
        except (ValueError, KeyError):
            pass
        return content
    if name == "save_card":
        card = args.get("card")
        if isinstance(card, str):
            card = json.loads(card)
        missing = [k for k in CARD_SCHEMA["required"] if not (card or {}).get(k) and k != "on_screen_text"]
        if not isinstance(card, dict) or missing:
            return [{"type": "text", "text": json.dumps({"saved": False, "error": f"card is missing {missing}"})}]
        card["kind"] = "video" if IS_VIDEO else "image"
        if IS_VIDEO:
            card["frames_seen_ms"] = sorted(set(_seen))
        if OUT:
            Path(OUT).write_text(json.dumps(card, ensure_ascii=False), encoding="utf-8")
        return [{"type": "text", "text": json.dumps({"saved": True, "message": "Card stored. Reply 'done' and stop."})}]
    return [{"type": "text", "text": json.dumps({"error": f"unknown tool {name}"})}]


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        mid, method = msg.get("id"), msg.get("method")
        if method == "initialize":
            result = {"protocolVersion": msg.get("params", {}).get("protocolVersion", "2024-11-05"),
                      "capabilities": {"tools": {}}, "serverInfo": {"name": "budget-desk-cards", "version": "1.0.0"}}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            p = msg.get("params", {})
            try:
                result = {"content": call_tool(p.get("name", ""), p.get("arguments") or {}), "isError": False}
            except Exception as exc:  # noqa: BLE001 - surface to the model, keep serving
                result = {"content": [{"type": "text", "text": json.dumps({"error": f"{type(exc).__name__}: {exc}"})}], "isError": True}
        elif method == "ping":
            result = {}
        elif mid is None:
            continue
        else:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "method not found"}}) + "\n")
            sys.stdout.flush()
            continue
        if mid is not None:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": mid, "result": result}, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
