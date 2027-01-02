"""Choose a display-free context before importing MuJoCo on unaccelerated Linux."""

import os
import sys

if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
    os.environ.setdefault("MUJOCO_GL", "osmesa")
