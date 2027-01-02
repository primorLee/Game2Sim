"""Registered color and axial depth from a single onboard camera draw."""

import numpy as np


def capture(view, name="eyes"):
    camera = view.model.camera(name).id
    rgb = view.eyes(camera=name)
    return {
        "rgb": rgb,
        "depth_m": view.depth(),
        "focal": rgb.shape[0] / 2 / np.tan(np.deg2rad(view.model.cam_fovy[camera] / 2)),
        "rotation": view.data.cam_xmat[camera].reshape(3, 3).copy(),
        "origin": view.data.cam_xpos[camera].copy(),
    }
