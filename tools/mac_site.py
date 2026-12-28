"""Puts Downloadal for Mac on the page: the DMG given, or the one of the latest successful mac.yml run on GitHub, cut
into parts.

    python -I tools/mac_site.py [Downloadal-Mac.dmg]     ->  site/_dl/dmg/ (dmg.000.part, ... and manifest.json)

Pages serves static files of at most 25 MiB each, so the DMG is cut into 20 MiB parts and site/_worker.js joins them
again at /download/Downloadal-Mac.dmg. Run it after a new mac.yml run, then deploy the page.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FOLDER = REPO / "site" / "_dl" / "dmg"
NAME = "Downloadal-Mac.dmg"
PART = 20 << 20


def latest_dmg(work: Path) -> bytes:
    run = json.loads(subprocess.run(["gh", "run", "list", "--workflow", "mac.yml", "--status", "success", "-L", "1",
                                     "--json", "databaseId"], capture_output=True, text=True, check=True, cwd=REPO).stdout)
    if not run:
        raise SystemExit("No successful Mac build yet.")
    subprocess.run(["gh", "run", "download", str(run[0]["databaseId"]), "-n", "Downloadal-Mac", "-D", str(work)],
                   check=True, cwd=REPO)
    return (work / NAME).read_bytes()


def cut(data: bytes) -> dict:
    shutil.rmtree(FOLDER, ignore_errors=True)
    FOLDER.mkdir(parents=True)
    parts = []
    for i in range(0, len(data), PART):
        part = f"dmg.{i // PART:03d}.part"
        (FOLDER / part).write_bytes(data[i:i + PART])
        parts.append(part)
    manifest = {"name": NAME, "size": len(data), "sha256": hashlib.sha256(data).hexdigest(), "parts": parts}
    (FOLDER / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        print(json.dumps(cut(Path(sys.argv[1]).read_bytes() if sys.argv[1:] else latest_dmg(Path(work))), indent=2))
