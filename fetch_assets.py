#!/usr/bin/env python3
"""Download the models and textures the scene uses, from the places they were published. Python standard library only.

    python3 fetch_assets.py            download what is missing (556 MB), check every file, build the car library
    python3 fetch_assets.py --check    only check the files that are there

Every file is listed in assets/manifest.json with its address, checksum, author and licence.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from render import find_blender

REPO = Path(__file__).resolve().parent
ASSETS = Path(os.environ.get("U7_ASSETS", REPO / "assets" / "download")).resolve()


def checksum(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def good(item):
    path = ASSETS / item["path"]
    return path.exists() and path.stat().st_size == item["size"] and checksum(path) == item["sha256"]


def fetch(item):
    """Returns an error message, or None when the file is in place."""
    if good(item):
        return None
    path = ASSETS / item["path"]
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    error = ""
    for attempt in range(3):
        try:
            request = urllib.request.Request(item["url"], headers={"User-Agent": "under-the-7-assets/1.0"})
            with urllib.request.urlopen(request, timeout=60) as r, open(part, "wb") as f:
                while block := r.read(1 << 20):
                    f.write(block)
            if checksum(part) == item["sha256"]:
                part.replace(path)
                return None
            error = "the file at the source has changed (checksum differs)"
        except OSError as e:
            error = str(e)
        time.sleep(2 * (attempt + 1))
    part.unlink(missing_ok=True)
    return f"{item['path']}: {error}\n    {item['url']}"


def main():
    ap = argparse.ArgumentParser(description="Download the models and textures the scene uses.")
    ap.add_argument("--check", action="store_true", help="only check the files that are there")
    args = ap.parse_args()
    items = json.loads((REPO / "assets" / "manifest.json").read_text(encoding="utf-8"))
    if args.check:
        missing = [i["path"] for i in items if not good(i)]
        print(f"{len(items) - len(missing)} of {len(items)} files are in place")
        print("\n".join(missing))
        sys.exit(bool(missing))
    blender = find_blender()  # fail before the download, not after it
    print(f"{len(items)} files, {sum(i['size'] for i in items) / 1e6:.0f} MB, into {ASSETS}")
    errors = []
    with ThreadPoolExecutor(4) as pool:
        for n, error in enumerate(pool.map(fetch, items), 1):
            print(f"\r{n}/{len(items)}", end="", flush=True)
            errors += [error] if error else []
    print()
    if errors:
        sys.exit("Not downloaded:\n" + "\n".join(errors) + "\nRun this again to retry only these.")
    print("building the car library")
    script = str(REPO / "scene" / "fleet.py")
    run = subprocess.run(
        [blender, "-b", "-noaudio", "--factory-startup", "--python-exit-code", "1", "-P", script],
        capture_output=True,
        text=True,
    )
    if run.returncode or not (ASSETS / "library.blend").exists():
        sys.exit((run.stdout + run.stderr)[-3000:])
    print("ready: python3 render.py still D 66")


if __name__ == "__main__":
    main()
