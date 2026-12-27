#!/usr/bin/env python3
"""Render the street with Blender. Python standard library only.

    python3 render.py still D 66                 one picture, 1280 wide
    python3 render.py still D 66 --width 3840    the same frame as in the film
    python3 render.py shot C                     every frame of one shot, in 4K
    python3 render.py film                       all four shots (540 frames)
    python3 render.py stages                     the making-of layers: wireframe, clay, paint, lights

Frames that exist are skipped, so a run can be stopped and started again. Blender is started once per frame, because
memory piles up across frames otherwise.
"""

import argparse
import os
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent
FRAMES = Path(os.environ.get("U7_FRAMES", REPO / "frames")).resolve()

# One train, one continuous 22.5 seconds, four locked cameras, in the order they are cut. The train's nose is at
# y = 60 - 13 t; each shot starts it where it is at that moment. Rings (rain in a puddle) are x,y,period,phase.
SHOTS = {
    "C": (
        120,  # the kerb and the laundromat, 0-5 s
        "--px -4.9 --py 10.2 --pz .34 --yaw 19 --pitch 88 --lens 40 --focus 5.5 --fstop 11 --train 68 --trainv -13"
        " --sb 47,-5.5 --hero --rings -6.1,12.6,1.9,.3;-5.9,13.6,2.6,1.4;-5.7,11.9,3.1,2.2",
    ),
    "A": (
        144,  # under the tracks, 5-11 s
        "--px 2.4 --yaw 6 --lens 36 --focus 19 --fstop 5.6 --train 3 --trainv -13 --crossv -9 --arc 52,21"
        " --rings 1.9,5.3,2.3,.4;0.7,6.1,1.7,1.1;3.1,6.6,2.9,2.0",
    ),
    "D": (
        108,  # the deli corner, 11-15.5 s
        "--px 4.4 --py 1.6 --pz 1.35 --yaw 39 --pitch 90.6 --lens 58 --focus 19 --fstop 5.6 --train -75 --trainv -13"
        " --sb 29,-6 --hero --beads 0 --beam --coat .09 --clamp .8",
    ),
    "B": (
        168,  # the crossing and the train's tail, 15.5-22.5 s
        "--px -19 --py -1.5 --pz 1.5 --yaw -58 --pitch 99.5 --lens 30 --focus 18 --fstop 5.6 --train -101 --trainv -13"
        " --crossv -5 --beam --wear .55 --tanks 91,3;93,15",
    ),
}
# The making-of is shot A again, one layer at a time: first frame, last frame + 1, width, options
STAGES = {
    "wire": (-60, -12, 3840, "--stage wire --haze 0 --wirepx 1.6"),
    "clay": (-26, 20, 2560, "--stage clay --haze 0"),
    "paint": (4, 50, 2560, "--stage paint --stagesky 7 --dryroad --haze 0"),
    "lamps": (34, 114, 2560, "--stage lamps --dryroad --haze 0"),
}


def find_blender():
    places = (
        os.environ.get("BLENDER"),
        shutil.which("blender"),
        "/Applications/Blender.app/Contents/MacOS/Blender",
    )
    for place in places:
        if place and Path(place).exists():
            return place
    sys.exit("Blender not found. Install Blender 5.2 or set BLENDER to the program's path.")


def frame_path(folder, frame):
    return FRAMES / folder / f"f_{frame:04d}.exr"


def command(blender, folder, frame, width, samples, options):
    base = FRAMES / folder / "f.exr"
    head = [blender, "-b", "-noaudio", "--factory-startup", "--python-exit-code", "1"]
    script = ["-P", str(REPO / "scene" / "scene.py"), "--", str(base)]
    quality = ["--seedf", "--adapt", ".04", "--spp", str(samples), "--w", str(width)]
    return [*head, *script, *quality, *shlex.split(options), "--anim", f"{frame},{frame + 1},1"]


def render(blender, folder, frame, width, samples, options):
    """Render one frame unless it exists. Blender now and then aborts in its shader cache, so try three times."""
    path = frame_path(folder, frame)
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    log = FRAMES / "last.log"
    for _ in range(3):
        with open(log, "w") as f:
            cmd = command(blender, folder, frame, width, samples, options)
            code = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT).returncode
        if code == 0 and path.exists():
            return True
    tail = "\n".join(log.read_text(errors="replace").splitlines()[-15:])
    sys.exit(f"{folder} frame {frame} failed three times. The end of {log}:\n{tail}")


def many(blender, jobs, samples):
    start, new = time.time(), 0
    for n, (folder, frame, width, options) in enumerate(jobs, 1):
        new += render(blender, folder, frame, width, samples, options)
        each = (time.time() - start) / new if new else 0
        print(f"\r{n}/{len(jobs)}  {folder} {frame}  {each:.0f} s a frame ", end="", flush=True)
    print()


def shot_jobs(names, width):
    return [(f"film/{s}", f, width, SHOTS[s][1]) for s in names for f in range(SHOTS[s][0])]


def still(blender, args):
    count, options = SHOTS[args.shot]
    if not 0 <= args.frame < count:
        sys.exit(f"shot {args.shot} has frames 0 to {count - 1}")
    folder = f"stills/{args.shot}_{args.width}_{args.samples}"
    start = time.time()
    render(blender, folder, args.frame, args.width, args.samples, options)
    exr = frame_path(folder, args.frame)
    print(f"{exr}  ({time.time() - start:.0f} s)")
    jpg = exr.with_suffix(".jpg")
    ev = {"C": ".35", "A": ".45", "D": ".55", "B": ".40"}[args.shot]
    develop = [sys.executable, str(REPO / "finish" / "phone.py"), str(exr), str(jpg), ev]
    if subprocess.run(develop, capture_output=True).returncode:
        print("For a finished JPEG as well: pip install -r requirements.txt")
    else:
        print(jpg)


def main():
    ap = argparse.ArgumentParser(description="Render the street with Blender.")
    sub = ap.add_subparsers(dest="what", required=True)
    one = sub.add_parser("still", help="one picture")
    one.add_argument("shot", choices=SHOTS)
    one.add_argument("frame", type=int)
    one.add_argument("--width", type=int, default=1280)
    shot = sub.add_parser("shot", help="every frame of one shot")
    shot.add_argument("shot", choices=SHOTS)
    film = sub.add_parser("film", help="all four shots")
    stages = sub.add_parser("stages", help="the layers of the making-of")
    for p in (shot, film):
        p.add_argument("--width", type=int, default=3840)
    for p in (one, shot, film, stages):
        p.add_argument("--samples", type=int, default=24)
    args = ap.parse_args()
    if not (Path(os.environ.get("U7_ASSETS", REPO / "assets" / "download")) / "library.blend").exists():
        sys.exit("The models and textures are not here yet. Run: python3 fetch_assets.py")
    blender = find_blender()
    if args.what == "still":
        still(blender, args)
    elif args.what == "shot":
        many(blender, shot_jobs([args.shot], args.width), args.samples)
    elif args.what == "film":
        many(blender, shot_jobs(SHOTS, args.width), args.samples)
    else:
        jobs = [
            (f"stages/{k}", f, w, f"{o} {SHOTS['A'][1]}") for k, (a, b, w, o) in STAGES.items() for f in range(a, b)
        ]
        many(blender, jobs, args.samples)


if __name__ == "__main__":
    main()
