# Contributing to under-the-7

Bug reports, fixes for Windows and Linux, and new things to put on the street are all welcome.

## Getting started

```bash
git clone https://github.com/realAllenSong/under-the-7.git
cd under-the-7
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt pytest ruff
.venv/bin/python -m pytest -q
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

The tests need neither Blender nor the downloaded assets. To see a change in the picture:

```bash
python3 fetch_assets.py
python3 render.py still D 66
```

## Pull requests

- Open an issue first for larger changes.
- A change to the scene needs a before and an after picture of the same frame.
- New models, textures, photos or sounds must be CC0 or CC BY. Add them to `assets/manifest.json` and `CREDITS.md`.

## License and contributor agreement

under-the-7 is offered under the [GNU AGPL v3](LICENSE) (with the attribution terms in [NOTICE](NOTICE)) and,
separately, under commercial licences. So that both stay possible, every contributor signs the
[Contributor License Agreement](CLA.md) once: you assign the copyright in your contributions to the project's owner
(or, where that is not possible, grant a licence that allows relicensing), and confirm the work is yours to give.
When you open your first pull request, a bot asks you to sign by posting a comment; a pull request cannot be merged
before that.

## Questions

Open an issue, or write to song@entropinia.com.
