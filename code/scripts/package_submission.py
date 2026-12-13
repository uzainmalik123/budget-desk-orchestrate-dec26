#!/usr/bin/env python3
"""Build the upload artifacts described in SUBMISSION.md.

    python3 code/scripts/package_submission.py                      # code.zip and chat_transcript.zip at the repository root
    python3 code/scripts/package_submission.py --redact me@example.com

What it does:
- stages code/ into submission-stage/ without caches, bytecode and scratch logs, and zips its contents as code.zip
  (solution files at the archive root, no nested archive);
- copies the Claude Code session files for this checkout into agent-trace/claude-code/, replaces every --redact string,
  and zips them as agent-trace.zip;
- zips log.txt and agent-trace.zip as chat_transcript.zip (both at the archive root);
- lists and tests each archive.

It does not touch output.csv: that file is written by code/main.py only.

The session trace of a conversation is complete only after that conversation is closed.
Run this again from a plain shell after closing the last coding session, then upload.
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CODE = REPO / "code"
SKIP_DIRS = {"__pycache__", ".cache", ".git", "node_modules", ".venv", "venv", "smoke"}
SKIP_SUFFIXES = {".pyc", ".log", ".zip"}


def stage_code(stage: Path) -> int:
    if stage.exists():
        shutil.rmtree(stage)
    n = 0
    for src in sorted(CODE.rglob("*")):
        rel = src.relative_to(CODE)
        if src.is_dir() or any(part in SKIP_DIRS for part in rel.parts) or src.suffix in SKIP_SUFFIXES or src.name.startswith(".env"):
            continue
        dst = stage / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        n += 1
    return n


def zip_dir(src: Path, dest: Path, prefix: str = "") -> None:
    if dest.exists():
        dest.rename(dest.with_name(f"{dest.stem}.{int(time.time())}.old{dest.suffix}"))
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(src.rglob("*")):
            if f.is_file():
                z.write(f, prefix + str(f.relative_to(src)))


def check(path: Path, must_have: list[str]) -> None:
    with zipfile.ZipFile(path) as z:
        bad = z.testzip()
        names = set(z.namelist())
    missing = [m for m in must_have if m not in names]
    print(f"{path.name}: {len(names)} files, {path.stat().st_size / 1e6:.1f} MB, integrity {'ok' if bad is None else 'BAD ' + bad}"
          + (f", MISSING {missing}" if missing else ""))
    if bad or missing:
        sys.exit(1)
    if path.stat().st_size > 50e6:
        sys.exit(f"{path.name} is over the 50 MB upload limit")


def stage_traces(dest: Path, session_dirs: list[Path], redact: list[str]) -> int:
    if dest.exists():
        shutil.rmtree(dest)
    out = dest / "claude-code"
    out.mkdir(parents=True)
    n = 0
    for d in session_dirs:
        if not d.exists():
            print(f"no session folder at {d}")
            continue
        for f in sorted(d.rglob("*")):
            rel = f.relative_to(d)
            if f.is_dir() or rel.parts[0] == "memory":
                continue
            target = out / d.name / rel if len(session_dirs) > 1 else out / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            text = f.read_text(encoding="utf-8", errors="replace")
            for r in redact:
                text = text.replace(r, "[redacted]")
            target.write_text(text, encoding="utf-8")
            n += 1
    return n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sessions", nargs="*", type=Path,
                    help="Claude Code project history folders to include (default: the folder for this checkout under ~/.claude/projects)")
    ap.add_argument("--redact", nargs="*", default=[], help="strings to replace with [redacted] in the staged traces (for example an email address)")
    ap.add_argument("--code-only", action="store_true")
    args = ap.parse_args()

    n = stage_code(REPO / "submission-stage")
    zip_dir(REPO / "submission-stage", REPO / "code.zip")
    print(f"staged {n} files from code/")
    check(REPO / "code.zip", ["README.md", "main.py", "requirements.txt", "evaluation/evaluation.md", "evaluation/usage_report.md",
                              "budget_desk/prompts/system.md", "runs/final/case_36.json"])
    if args.code_only:
        return

    if not (REPO / "log.txt").exists():
        sys.exit("log.txt is missing next to AGENTS.md")
    default = Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(REPO))
    n = stage_traces(REPO / "agent-trace", args.sessions or [default], args.redact)
    if n == 0:
        sys.exit("no session files were staged; pass --sessions")
    zip_dir(REPO / "agent-trace", REPO / "agent-trace.zip", prefix="agent-trace/")
    check(REPO / "agent-trace.zip", [])
    dest = REPO / "chat_transcript.zip"
    if dest.exists():
        dest.rename(dest.with_name(f"chat_transcript.{int(time.time())}.old.zip"))
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(REPO / "log.txt", "log.txt")
        z.write(REPO / "agent-trace.zip", "agent-trace.zip")
    check(dest, ["log.txt", "agent-trace.zip"])
    print(f"staged {n} trace files. Upload code.zip, output.csv and chat_transcript.zip.")


if __name__ == "__main__":
    main()
