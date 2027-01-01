"""Scene parameters are chosen at reset, never passed to a camera policy."""

import random
from math import cos, sin, radians, sqrt
from env.finishes import textures


def sample(seed):
    rng = random.Random(94713 + seed)
    mats = [
        (0.11, 0.29, 0.27),
        (0.19, 0.20, 0.23),
        (0.28, 0.16, 0.11),
        (0.18, 0.27, 0.16),
    ]
    v = dict(
        mat=mats[seed % 4],
        exposure=rng.uniform(0.63, 1.12),
        temperature=rng.uniform(-0.13, 0.13),
        roll=rng.uniform(-5.0, 5.0),
        eye_x=rng.uniform(-0.115, 0.115),
        eye_y=rng.uniform(-0.145, -0.025),
        distance=rng.uniform(1.04, 1.13),
        fovy=rng.uniform(37.5, 40.5),
        tire=rng.uniform(0.85, 1.15),
        pad=rng.uniform(1.1, 1.6),
        density=rng.uniform(480.0, 585.0),
    )

    # Out-of-distribution appearance set. Mechanical parameters still use the
    # same distribution as every other run. No policy sees this index.
    if 300 <= seed <= 315:
        v.update(
            mat=[
                (0.36, 0.27, 0.36),
                (0.36, 0.37, 0.51),
                (0.42, 0.36, 0.22),
                (0.38, 0.45, 0.45),
            ][seed % 4],
            roll=(-1 if seed % 2 else 1) * rng.uniform(6.0, 9.0),
            exposure=rng.choice([0.54, 1.19]),
            temperature=rng.choice([-0.17, 0.17]),
            distance=rng.uniform(1.12, 1.18),
        )
    return v


def configure(model, seed):
    import numpy as np

    textures(model)
    v = sample(seed)
    idx = model.camera("survey").id
    eye = np.array([v["eye_x"], v["eye_y"], v["distance"]])
    # Look at the center of the work surface, then roll the image plane.
    z = eye - np.array([0, 0, 0.03])
    z /= np.linalg.norm(z)
    x = np.cross([0, 1, 0], z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    s, c = sin(radians(v["roll"])), cos(radians(v["roll"]))
    R = np.column_stack((c * x + s * y, -s * x + c * y, z))
    w = sqrt(1 + np.trace(R)) * 0.5
    model.cam_quat[idx] = [
        w,
        (R[2, 1] - R[1, 2]) / (4 * w),
        (R[0, 2] - R[2, 0]) / (4 * w),
        (R[1, 0] - R[0, 1]) / (4 * w),
    ]
    model.cam_pos[idx] = eye
    model.cam_fovy[idx] = v["fovy"]
    model.mat_rgba[model.material("mat").id, :3] = v["mat"]
    mul = v["exposure"] * np.array([1 + v["temperature"], 1, 1 - v["temperature"]])
    model.light_diffuse[:] *= mul
    model.vis.headlight.ambient[:] *= mul
    model.vis.headlight.diffuse[:] *= mul
    for i in range(4):
        model.geom(f"tire{i}").friction[0] = v["tire"]
    for side in ["left", "right"]:
        model.geom(side + "pad").friction[0] = v["pad"]
    return v
