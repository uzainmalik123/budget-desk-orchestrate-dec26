#!/usr/bin/env python3
"""Transcribe the audio track of every video ad once and store the result as JSON.

    pip install -r code/requirements-optional.txt       # faster-whisper, only needed for this script
    python3 code/scripts/transcribe_audio.py             # writes code/budget_desk/assets/audio_transcripts.json

The planner never needs the speech model at run time: ``inspect_creative`` reads
the JSON file and returns the lines spoken inside the requested window. Clips
whose audio is music or silence get an empty segment list, which the tool
reports as "no speech detected" so the agent does not guess.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from budget_desk import data, tools  # noqa: E402

OUT = CODE / "budget_desk" / "assets" / "audio_transcripts.json"


def load_audio(path: Path):
    """Decode the audio track to 16 kHz mono float32 with ffmpeg (the same binary inspect_creative uses)."""
    import numpy as np
    ff = tools.ffmpeg_path()
    if not ff:
        sys.exit("ffmpeg is required to decode the audio tracks")
    raw = subprocess.run([ff, "-hide_banner", "-loglevel", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="small", help="faster-whisper model size (tiny, base, small, medium) or a local model directory")
    ap.add_argument("--force", action="store_true", help="transcribe clips that already have an entry")
    args = ap.parse_args()
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper is not installed: pip install -r code/requirements-optional.txt")

    paths = sorted({r["media_path"] for r in data.rows("ads", "select media_path from ads where media_path like '%.mp4'")})
    done = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    model = WhisperModel(args.model, device="cpu", compute_type="int8")
    # --model may be a size name or a local model directory; record a short label either way.
    args.model = Path(args.model).name.replace("faster-whisper-", "")
    for i, rel in enumerate(paths, 1):
        if rel in done and not args.force:
            continue
        src = data.DATASET_DIR / rel
        if not src.exists():
            print(f"[{i}/{len(paths)}] missing {rel}", flush=True)
            continue
        # vad_filter drops music-only and silent stretches, which whisper otherwise fills with invented text.
        audio = load_audio(src)
        if audio.size == 0:
            done[rel] = {"model": f"faster-whisper/{args.model}", "language": None, "duration_ms": 0, "segments": []}
            continue
        segments, info = model.transcribe(audio, vad_filter=True, beam_size=5, condition_on_previous_text=False)
        segs = [{"start_ms": int(s.start * 1000), "end_ms": int(s.end * 1000), "text": s.text.strip(),
                 "no_speech_prob": round(s.no_speech_prob, 3)}
                for s in segments if s.text.strip()]
        done[rel] = {"model": f"faster-whisper/{args.model}", "language": info.language,
                     "language_probability": round(info.language_probability, 3),
                     "duration_ms": int(info.duration * 1000), "segments": segs}
        print(f"[{i}/{len(paths)}] {rel}: {len(segs)} segments, {info.language}", flush=True)
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(done, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({len(done)} clips)")


if __name__ == "__main__":
    main()
