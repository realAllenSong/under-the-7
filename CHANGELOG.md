# Changelog

## 1.0.0 (2026-12-27)

The code behind the 22.5 second film, cleaned up so it runs on another machine.

- **Scene:** the street, the elevated line, the train, the wet road and the lights, in Python for Blender 5.2.
- **`fetch_assets.py`:** downloads the 107 model and texture files (556 MB) from their publishers and checks each one.
- **`render.py`:** one picture, one shot, the whole film or the making-of layers. A stopped run carries on where it was.
- **Finishing:** shimmer removal for a locked camera, a phone-camera look, the making-of and the sound mix.
- **Not only a Mac:** the GPU is picked from Metal, OptiX, CUDA, HIP and oneAPI, and missing macOS fonts are replaced.
  Only macOS on Apple silicon has been tested.
