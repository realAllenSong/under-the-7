"""Where the downloaded assets are, which fonts exist on this machine, and which GPU Blender can use."""

import os

import bpy

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.abspath(os.environ.get("U7_ASSETS", os.path.join(REPO, "assets", "download")))
TEXTURES = os.path.join(ASSETS, "textures")
MODELS = os.path.join(ASSETS, "models")
LIBRARY = os.path.join(ASSETS, "library.blend")
WINDOWS = os.path.join(REPO, "assets", "windows")

MAC = "/System/Library/Fonts/"
MORE = MAC + "Supplemental/"
WIN = "C:/Windows/Fonts/"
LINUX = "/usr/share/fonts/truetype/"
# The film was made with the first font of each row. The others keep the scene rendering elsewhere; signs will look a little different.
FONTS = {
    "bold": (MORE + "Arial Bold.ttf", WIN + "arialbd.ttf", LINUX + "dejavu/DejaVuSans-Bold.ttf"),
    "narrow": (MORE + "Arial Narrow Bold.ttf", WIN + "ARIALNB.TTF", LINUX + "liberation/LiberationSansNarrow-Bold.ttf"),
    "impact": (MORE + "Impact.ttf", WIN + "impact.ttf"),
    "condensed": (MORE + "DIN Condensed Bold.ttf", WIN + "bahnschrift.ttf"),
    "marker": (MAC + "MarkerFelt.ttc", WIN + "segoepr.ttf"),
    "brush": (MORE + "Brush Script.ttf", WIN + "BRUSHSCI.TTF"),
    "signpainter": (MORE + "SignPainter.ttc", WIN + "segoesc.ttf"),
}


def font(name):
    """The first font of the row that this machine has, else the one built into Blender."""
    path = next((p for p in FONTS[name] if os.path.exists(p)), "<builtin>")
    return bpy.data.fonts.load(path, check_existing=True)


def use_gpu(scene):
    """Render on the GPU if Blender finds one, otherwise on the CPU."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
        except TypeError:  # this build of Blender does not know that kind
            continue
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type != "CPU"
            scene.cycles.device = "GPU"
            return kind
    scene.cycles.device = "CPU"
    return "CPU"
