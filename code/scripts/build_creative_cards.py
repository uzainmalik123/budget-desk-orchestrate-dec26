#!/usr/bin/env python3
"""Build one cached text description ("creative card") per media asset.

    python3 code/scripts/build_creative_cards.py                 # writes code/budget_desk/assets/creative_cards.json
    BUDGET_DESK_CARDS=1 python3 code/main.py --run cards1 ...     # planner reads cards instead of pixels where it can

Why: the same image or clip is inspected in many requests, and every inspection
pays for the image tokens again. A card is written once per asset by a model that
looks at the pixels, and later runs can read the card as text.

The cards are opt-in (BUDGET_DESK_CARDS=1). A card never replaces a look that a
claim depends on: inspect_creative still returns frames whenever the planner asks
for a time window or passes look=true, and each video card records which
timestamps it was written from.

Needs the Claude Code CLI (`claude`) and ffmpeg. Resumable: assets that already
have a card are skipped unless --force is given.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from budget_desk import data, tools  # noqa: E402

OUT = CODE / "budget_desk" / "assets" / "creative_cards.json"
SYSTEM = """You write a factual creative card for one advertising asset so that a budget analyst can rely on it without re-opening the file.
Call view_asset first. For a video, look at the whole clip, then look again at any stretch where the shot, caption or framing changes, until you can say what plays when.
Describe only what is visible in the frames or stated in the machine transcript. Quote on-screen text verbatim. Give timestamps as mm:ss.s from the frames you were shown.
Do not judge quality, guess intent, or infer what happens between frames; put anything you cannot determine in not_determinable.
Then call save_card once and reply "done"."""
_lock = threading.Lock()


def build_one(media_path: str, model: str, timeout: int = 600) -> tuple[dict | None, dict]:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "card.json"
        env = {"BUDGET_DESK_CARD_MEDIA": media_path, "BUDGET_DESK_CARD_OUT": str(out), "BUDGET_DESK_DATASET": str(data.DATASET_DIR)}
        if os.environ.get("FFMPEG"):
            env["FFMPEG"] = os.environ["FFMPEG"]
        cfg = Path(tmp) / "mcp.json"
        cfg.write_text(json.dumps({"mcpServers": {"cards": {"command": sys.executable, "args": [str(CODE / "budget_desk" / "card_server.py")], "env": env}}}))
        sysf = Path(tmp) / "system.md"
        sysf.write_text(SYSTEM, encoding="utf-8")
        cmd = ["claude", "-p", f"Write the creative card for {media_path}.", "--model", model, "--system-prompt-file", str(sysf),
               "--mcp-config", str(cfg), "--strict-mcp-config", "--tools", "",
               "--allowedTools", "mcp__cards__view_asset", "mcp__cards__save_card",
               "--output-format", "json", "--no-session-persistence", "--disable-slash-commands", "--setting-sources", ""]
        usage = {}
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=tmp, stdin=subprocess.DEVNULL)
            try:
                res = json.loads(p.stdout)
                usage = {"cost_usd": res.get("total_cost_usd"), "models": res.get("modelUsage", {})}
            except json.JSONDecodeError:
                pass
        except subprocess.TimeoutExpired:
            return None, usage
        if not out.exists():
            return None, usage
        card = json.loads(out.read_text(encoding="utf-8"))
        card["model"] = model
        return card, usage


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", nargs="*", help="media paths to build (default: every asset in the ads table)")
    args = ap.parse_args()
    if not tools.ffmpeg_path():
        sys.exit("ffmpeg is required to build cards for video assets")
    paths = args.only or sorted({r["media_path"] for r in data.rows("ads", "select media_path from ads where media_path <> ''")})
    cards = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    todo = [p for p in paths if args.force or p not in cards]
    print(f"{len(paths) - len(todo)} cached, {len(todo)} to build, model={args.model}", flush=True)
    cost = 0.0

    def job(path):
        card, usage = build_one(path, args.model)
        return path, card, usage

    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        for i, (path, card, usage) in enumerate(pool.map(job, todo), 1):
            cost += usage.get("cost_usd") or 0
            if card:
                with _lock:
                    cards[path] = card
                    OUT.parent.mkdir(parents=True, exist_ok=True)
                    OUT.write_text(json.dumps(cards, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
            print(f"[{i}/{len(todo)}] {path}: {'ok' if card else 'FAILED'} ${usage.get('cost_usd') or 0:.3f}", flush=True)
    missing = [p for p in paths if p not in cards]
    print(f"wrote {OUT}: {len(cards)} cards, {len(missing)} missing, cost ${cost:.2f}")
    if missing:
        sys.exit(1)


if __name__ == "__main__":
    main()
