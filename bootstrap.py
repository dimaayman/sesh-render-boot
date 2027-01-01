#!/usr/bin/env python3
"""Render.com launcher: fetch the private SESH bot bundle and run it.

The public repo only carries this launcher + requirements. At start it downloads
the private code repo (GITHUB_TOKEN, SESH_CODE_REPO) into ./app and hands over
to app/sesh_render_boot.py, which restores the runtime state from the private
state repo and starts the bot.
"""
from __future__ import annotations

import io
import os
import shutil
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = os.environ.get("SESH_CODE_REPO", "dimaayman/sesh-render").strip()
REF = os.environ.get("SESH_CODE_REF", "main").strip() or "main"
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
DEST = ROOT / "app"


def log(msg: str) -> None:
    print(f"[bootstrap] {msg}", flush=True)


def fetch_tarball() -> bytes:
    url = f"https://codeload.github.com/{REPO}/tar.gz/refs/heads/{REF}"
    req = urllib.request.Request(
        url,
        headers={"Authorization": "Bearer " + TOKEN, "User-Agent": "SESH-bootstrap"},
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        return resp.read()


def extract(data: bytes) -> None:
    if DEST.exists():
        shutil.rmtree(DEST)
    DEST.mkdir(parents=True)
    dest_real = DEST.resolve()
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
        for member in tf.getmembers():
            parts = Path(member.name).parts[1:]  # strip the GitHub top-level folder
            if not parts or any(p in ("", ".", "..") or "\\" in p or ":" in p for p in parts):
                continue
            target = DEST.joinpath(*parts).resolve()
            if dest_real not in target.parents:
                continue
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                target.parent.mkdir(parents=True, exist_ok=True)
                src = tf.extractfile(member)
                if src is None:
                    continue
                target.write_bytes(src.read())
                if member.mode & 0o111:
                    os.chmod(target, 0o755)


def main() -> int:
    if not TOKEN:
        log("GITHUB_TOKEN is missing")
        return 2
    log(f"fetching {REPO}@{REF}")
    data = fetch_tarball()
    extract(data)
    entry = DEST / "sesh_render_boot.py"
    if not entry.is_file():
        log("bundle is missing sesh_render_boot.py")
        return 3
    os.chdir(DEST)
    os.execv(sys.executable, [sys.executable, "-u", str(entry)])


if __name__ == "__main__":
    raise SystemExit(main())
