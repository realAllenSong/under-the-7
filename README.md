<h1 align="center">under-the-7</h1>

<p align="center">
  A street under the elevated 7 train in Queens, after rain. It doesn't exist.<br/>
  Python builds it in Blender: the steel, the train, the wet road and every light.<br/>
  Fetch the assets, render one frame, then change whatever you like.
</p>

<p align="center">
  <b>3,315 lines of Python, 13.8 million polygons, no video model.</b><br/>
  540 frames in 4K took about nine hours on an M3 Max laptop.
</p>

<p align="center">
  <a href="README.zh.md">中文文档</a> · <a href="#install">Install</a> · <a href="#how-the-street-is-built">How it is built</a> · <a href="CREDITS.md">Credits</a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-AGPL--3.0-blue.svg" alt="License: AGPL-3.0" /></a>
  <img src="https://img.shields.io/badge/Blender-5.2-orange" alt="Blender 5.2" />
  <a href="https://github.com/realAllenSong/under-the-7/actions/workflows/ci.yml"><img src="https://github.com/realAllenSong/under-the-7/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
</p>

<p align="center">
  <img src="docs/images/hero.webp" width="800" alt="The same street as wireframe, clay, paint and lights, then wet after a taxi drives past" />
  <br/><sub>One locked shot, one layer at a time. Every layer is a render of the same scene; the wipes between them are editing.</sub>
</p>

---

The scene is plain Python for Blender's Cycles renderer. The cars, bins and hydrants are models by
other people, and the shop interiors are photos; [CREDITS.md](CREDITS.md) names everyone.

| | |
|---|---|
| ![The kerb](docs/images/kerb.jpg) | ![The deli corner](docs/images/deli.jpg) |
| ![Under the tracks](docs/images/tracks.jpg) | ![The crossing](docs/images/crossing.jpg) |

## Install

You need [Blender 5.2](https://www.blender.org/download/), Python 3.11 or newer, `ffmpeg`, and about 1 GB of disk.

```bash
git clone https://github.com/realAllenSong/under-the-7.git
cd under-the-7
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 fetch_assets.py
```

`fetch_assets.py` downloads 107 files (556 MB) from Poly Haven and the Objaverse copy on Hugging Face, and checks each one against
[assets/manifest.json](assets/manifest.json). If Blender is somewhere unusual, set `BLENDER` to its path.

## Use

```bash
python3 render.py still D 66                # one picture, 1280 wide
python3 render.py still D 66 --width 3840   # the same frame as in the film
python3 render.py film                      # all 540 frames in 4K
python3 render.py stages                    # the making-of layers
```

The shots are `C` (the kerb), `A` (under the tracks), `D` (the deli corner) and `B` (the crossing). Their cameras and options are at
the top of [render.py](render.py). A stopped run carries on where it was.

With every frame rendered, turn them into the film:

```bash
mkdir -p out
python3 finish/sound.py out/mix.wav
python3 finish/film.py out/film.mp4 out/mix.wav
python3 finish/making_sound.py out/mix.wav out/making.wav
python3 finish/making.py out/making.mp4 out/making.wav
```

## How the street is built

| File | What it does |
|---|---|
| [scene/scene.py](scene/scene.py) | the street itself: buildings, shops, signs, viaduct, cameras, lights |
| [scene/mats.py](scene/mats.py) | materials: wet asphalt, rusty painted steel, brick, rain rings, glass |
| [scene/street.py](scene/street.py) | the parts of the elevated line: rivets, beams, columns, ties; traffic lights |
| [scene/train.py](scene/train.py) | the train |
| [scene/fleet.py](scene/fleet.py), [scene/hero.py](scene/hero.py) | bring the car models to one scale and place them; the SUV that drives past |
| [finish/steady.py](finish/steady.py) | takes out shimmer |
| [finish/phone.py](finish/phone.py) | makes a clean render look like a phone on a tripod |
| [finish/making.py](finish/making.py) | the layer-by-layer shot above |

Three things made the most difference:

- **Nothing needs UVs.** Materials are projected in world space, so dirt and rust never repeat from one object to the next.
- **Shimmer is noise that changes.** Each frame gets new render noise, and `steady.py` averages every still pixel over seven frames.
  The camera is locked, so the wet road can be found by geometry and averaged as well, except around the rain rings.
- **Clean looks fake.** `phone.py` adds glare around lamps, sensor noise, and the way a phone lifts shadows.

## Limitations

- Tested on macOS with Apple silicon only. Other GPUs are picked automatically but nobody has tried them yet.
- Without the macOS fonts the shop signs use other fonts.
- Four fixed cameras. Look elsewhere and you will find streets with nothing in them.
- Moving headlights on the wet road still flicker a little.
- The city bed and water drops in the film's sound come from Apple's library and can't be shared. `sound.py` takes your own
  recordings with `--city` and `--drip`.

## FAQ

**Can I use it in my own film?** Yes. Keep the credits in [CREDITS.md](CREDITS.md) for the models and photos you show.

**Do I need a fast computer?** Not for one picture: 1280 wide takes about 20 seconds on an M3 Max, 4K about a minute. For the whole film, plan a night.

**Can I use the code in a closed-source product?** Write to song@entropinia.com for a commercial licence.

## License

The code is [AGPL-3.0](LICENSE): use it, change it, share it; if you distribute it or a work based on it, share your source under the
same licence and keep the attribution in [NOTICE](NOTICE). Models, photos, textures and sounds keep their own licences, CC BY or CC0,
listed in [CREDITS.md](CREDITS.md).
