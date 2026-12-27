"""Checks that run without Blender and without the downloaded assets."""

import ast
import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(REPO), str(REPO / "finish")]
import audio  # noqa: E402
import fetch_assets  # noqa: E402
import phone  # noqa: E402
import render  # noqa: E402
import steady  # noqa: E402

MANIFEST = json.loads((REPO / "assets" / "manifest.json").read_text(encoding="utf-8"))
CREDITS = (REPO / "CREDITS.md").read_text(encoding="utf-8")


def test_every_file_parses():
    for path in [*REPO.glob("*.py"), *REPO.glob("scene/*.py"), *REPO.glob("finish/*.py")]:
        ast.parse(path.read_text(encoding="utf-8"), str(path))


def test_manifest_is_complete_and_safe():
    paths = [i["path"] for i in MANIFEST]
    assert len(paths) == len(set(paths))
    for item in MANIFEST:
        assert item["url"].startswith("https://")
        assert re.fullmatch(r"[0-9a-f]{64}", item["sha256"])
        assert ".." not in Path(item["path"]).parts and not Path(item["path"]).is_absolute()


def test_every_model_and_photo_is_credited():
    for item in MANIFEST:
        if item["path"].startswith("models/"):
            assert item["page"] in CREDITS and item["author"] in CREDITS
        else:
            assert f"polyhaven.com/a/{item['source']}" in CREDITS
    assert len(list((REPO / "assets" / "windows").glob("*.jpg"))) == CREDITS.count("commons.wikimedia.org/wiki/File:")


def test_scene_only_names_assets_in_the_manifest():
    cars = re.search(r"CARS = dict\((.*?)\n\)", (REPO / "scene" / "fleet.py").read_text(), re.S)[1]
    names = re.findall(r"^\s+(\w+)=\(", cars, re.M)
    assert len(names) == 12
    assert {f"models/{n}.glb" for n in names} <= {i["path"] for i in MANIFEST}


def test_shots_make_the_film():
    assert sum(count for count, _ in render.SHOTS.values()) == 540
    cmd = render.command("blender", "film/D", 66, 3840, 24, render.SHOTS["D"][1])
    assert cmd[-2:] == ["--anim", "66,67,1"]
    rings = cmd = render.command("blender", "film/C", 0, 640, 8, render.SHOTS["C"][1])
    assert rings[rings.index("--rings") + 1].count(";") == 2  # one argument, not split at the semicolons


def test_frame_names_sort_and_allow_negative_numbers():
    assert render.frame_path("stages/wire", -60).name == "f_-060.exr"
    assert render.frame_path("film/A", 7).name == "f_0007.exr"


def test_fetch_refuses_a_file_with_the_wrong_content(tmp_path, monkeypatch):
    source = tmp_path / "source.bin"
    source.write_bytes(b"not the model")
    monkeypatch.setattr(fetch_assets, "ASSETS", tmp_path / "assets")
    monkeypatch.setattr(fetch_assets.time, "sleep", lambda s: None)
    item = {"path": "models/x.glb", "url": source.as_uri(), "size": 13, "sha256": "0" * 64}
    assert "checksum differs" in fetch_assets.fetch(item)
    assert not list((tmp_path / "assets").rglob("*.*"))
    item["sha256"] = fetch_assets.checksum(source)
    assert fetch_assets.fetch(item) is None and fetch_assets.good(item)


def test_steady_removes_noise_and_keeps_what_moves():
    rng = np.random.default_rng(1)
    frames = []
    for i in range(7):
        x = np.full((270, 480, 3), 0.2, np.float32) * rng.normal(1, 0.05, (270, 480, 1)).astype(np.float32)
        x[100:160, 60 * i : 60 * i + 50] = (0.05, 0.1, 2.0)  # a red block that drives past
        frames.append(steady.prep(x))
    out = steady.steady(frames, 3)
    still = np.s_[200:260, 20:460]
    assert out[still].std() < 0.6 * frames[3][0][still].std()
    assert np.allclose(out[110:150, 190:220], (0.05, 0.1, 2.0), rtol=0.1)


def test_develop_gives_a_picture():
    out = phone.develop(np.full((90, 160, 3), 0.18, np.float32), seed=3)
    assert out.shape == (90, 160, 3) and out.min() >= 0 and out.max() <= 255
    assert np.array_equal(out, phone.develop(np.full((90, 160, 3), 0.18, np.float32), seed=3))


@pytest.mark.parametrize(("at", "expected"), [(0.5, 24000), (-0.5, 0)])
def test_place_puts_sound_at_the_right_time(at, expected):
    buf = np.zeros((audio.SR, 2))
    audio.place(buf, np.ones((audio.SR, 2)), at)
    assert np.flatnonzero(buf[:, 0])[0] == expected
