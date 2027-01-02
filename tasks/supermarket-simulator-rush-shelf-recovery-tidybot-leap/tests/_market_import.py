"""Load the real pure Market methods without constructing texture assets."""
import importlib
import importlib.util
import sys
from types import ModuleType
from unittest.mock import patch


def pure_market():
    """Only isolate the unavailable optional image dependency in static CI.

    Never mock simulation or motion logic. Any attempt to generate textures
    without Pillow must fail; native tests always use the real dependency.
    """
    if importlib.util.find_spec("PIL") is not None:
        return importlib.import_module("env.market")
    graphics = ModuleType("env.graphics")

    def no_textures(*args, **kwargs):
        raise RuntimeError("Texture generation requires Pillow")

    graphics.scene_assets = no_textures
    with patch.dict(sys.modules, {"env.graphics": graphics}):
        return importlib.import_module("env.market")
