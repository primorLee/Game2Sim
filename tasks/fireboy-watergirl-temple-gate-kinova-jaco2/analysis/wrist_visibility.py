"""Check line of sight to all three fingers and the quartz during pickup and release.

Project the original triangles at the native camera resolution and at the
actual inset pixel centres. Test colour and contrast on the decoded films.
This geometric check includes the moving arm, camera and specimen. Review
the frames separately for visibility in the rest of the scene.
"""

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_erosion

from analysis.audit import OUT, check
from analysis.audit_media import DOWNLOADS, FPS, wrist_windows
from analysis.hand_clearance import camera_mesh, usd_visuals
from analysis.pad_geometry import REPORT, joint_poses, matrix
from analysis.release import sha256
from env.metalwork import gem
from env.recording import read
from env.render import Track
from env.rules import GEMS, ROBOTS
from env.shapes import join, rounded_block
from env.shots import Edit

NATIVE, INSET = (640, 360), (380, 208)
FINGERS = (1, 2, 3)


def clip(tri, near=0.010):
    """Clip to the sensor near plane. Retriangulate a clipped quadrilateral."""
    inside = tri[:, :, 2] >= near
    if inside.all():
        return tri
    count = inside.sum(axis=1)
    pieces = [tri[count == 3]]

    def cut(a, b):
        return a + ((near - a[:, 2:]) / (b[:, 2:] - a[:, 2:])) * (b - a)

    for n in (1, 2):
        mask = count == n
        if not mask.any():
            continue
        # Pick the lone vertex on one side of the plane as A.
        subset = tri[mask]
        pivot = (inside[mask] if n == 1 else ~inside[mask]).argmax(axis=1)
        a, b, c = (subset[np.arange(len(pivot)), (pivot + i) % 3] for i in range(3))
        e, f = cut(a, b), cut(a, c)
        triangles = [(a, e, f)] if n == 1 else [(b, c, e), (e, c, f)]
        pieces.extend(np.stack(t, axis=1) for t in triangles)
    return np.concatenate(pieces)


def raster(vertices, indices, size, focal):
    """Nearest reciprocal depth at each pixel centre. Zero for a miss."""
    width, height = size
    depth = np.zeros((height, width))
    tri = clip(vertices[indices])
    inv = 1 / tri[:, :, 2]
    uv = tri[:, :, :2] * inv[:, :, None] * focal + (np.array(size) - 1) / 2

    # Enumerate candidate pixels in each projected triangle's bounding box.
    low = np.maximum(0, np.ceil(uv.min(axis=1)).astype(int))
    high = np.minimum(np.array(size) - 1, np.floor(uv.max(axis=1)).astype(int))
    spans = np.maximum(0, high - low + 1)
    count = spans[:, 0] * spans[:, 1]
    index = np.repeat(np.arange(len(tri)), count)
    offset = np.arange(len(index)) - (np.cumsum(count) - count)[index]
    x = low[index, 0] + offset % spans[index, 0]
    y = low[index, 1] + offset // spans[index, 0]

    # Barycentric interpolation of 1/Z is exact in screen coordinates.
    a, b, c = uv.transpose(1, 2, 0)
    ax, ay = a - c
    bx, by = b - c
    den = (ax * by - ay * bx)[index]
    dx, dy = x - c[0, index], y - c[1, index]
    with np.errstate(invalid="ignore", divide="ignore"):
        u = (by[index] * dx - bx[index] * dy) / den
        v = (ax[index] * dy - ay[index] * dx) / den
        w = 1 - u - v
    keep = (u >= 0) & (v >= 0) & (w >= 0)
    weights = np.column_stack((u[keep], v[keep], w[keep]))
    values = (weights * inv[index[keep]]).sum(axis=1)
    np.maximum.at(depth, (y[keep], x[keep]), values)
    return depth


def project(objects, size, camera):
    # The inset compositor scales to fill the width, then crops top and bottom equally.
    focal = camera["height"] / (2 * np.tan(np.deg2rad(camera["vertical_fov_deg"]) / 2))
    focal *= size[0] / camera["width"]
    lanes = {name: raster(*mesh, size, focal) for name, mesh in objects.items()}
    depth = np.stack(list(lanes.values()))
    nearest = depth.argmax(axis=0)
    visible = depth.max(axis=0) > 0
    masks = {name: (nearest == i) & visible for i, name in enumerate(lanes)}
    if size == INSET:
        for name, mask in masks.items():
            if name.startswith(("quartz", "pad_", "link_finger_tip_")):
                check(not mask[:28, :138].any(), "camera badge covers " + name)
            mask[:28, :138] = False
    quartz = int(masks["quartz"].sum())
    total = int((lanes["quartz"] > 0).sum())
    check(quartz > 0 and quartz >= 0.99 * total, "obscured specimen")
    for group in ("link_finger_", "link_finger_tip_", "pad_"):
        check(all(masks[group + str(j)].any() for j in FINGERS), f"hidden {group}")
    return masks, total - quartz


def contrast(masks, image, role):
    """Exclude edge pixels before sampling the compressed colour and brightness."""

    def inner(name):
        pixels = image[binary_erosion(masks[name])]
        check(len(pixels), "empty interior of " + name)
        return pixels.astype(float)

    def brightness(name):
        return np.median(inner(name).mean(axis=1))

    stone = inner("quartz")
    colour = np.median((stone[:, 0] - stone[:, 2]) * (1 - 2 * role))
    separation = min(
        brightness(f"link_finger_{j}")
        - max(brightness(f"link_finger_tip_{j}"), brightness(f"pad_{j}"))
        for j in FINGERS
    )
    check(colour > 15, "incorrect or obscured crystal colour")
    check(separation > 30, "indistinct finger or tread in wrist inset")
    return colour, separation


def panels(path, windows):
    """Decode only frames in the audited windows. The two insets are four rows apart."""
    intervals = [(w["first_frame"], w["last_frame"]) for w in windows]
    indices = sorted({i for a, b in intervals for i in range(a, b + 1)})
    select = "+".join(f"between(n,{a},{b})" for a, b in intervals)
    args = [
        "ffmpeg",
        "-nostdin",
        "-xerror",
        "-threads",
        "1",
        "-filter_threads",
        "1",
        "-loglevel",
        "error",
        "-i",
        str(path),
        "-vf",
        f"select='{select}',crop=380:420:900:72",
        "-fps_mode",
        "passthrough",
        "-threads",
        "1",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-",
    ]
    raw = subprocess.check_output(args)
    frames = np.frombuffer(raw, np.uint8).reshape(len(indices), 420, 380, 3)
    return dict(zip(indices, frames))


def optical_meshes(poses, meshes, camera, k):
    origin, rotation = poses["link_7"]
    eye = origin[k] + rotation[k] @ camera["eye_m"]
    axes = rotation[k] @ camera["right_up_back_columns"] * (1, -1, -1)
    for name, (offset, frame) in poses.items():
        xyz, faces = meshes[name]
        view = (xyz @ frame[k].T + offset[k] - eye) @ axes
        if view[:, 2].max() >= 0.010:
            yield name, (view, faces)


def inspect(path, geometry, meshes):
    key = path.stem
    media = json.loads((OUT / "media.json").read_text())[path.name]
    check(sha256(path) == media["sha256"], "film changed")
    data = read(OUT / "games" / (key + "-0.json.gz"))
    track = Track(data)
    edit = Edit(track)
    times = list(edit.times(FPS))
    windows = wrist_windows(track, edit, times)
    check(windows == media["realtime_wrist_windows"], "edit changed")
    pixels = panels(path, windows)
    counts = {NATIVE: [], INSET: []}
    levels = []
    for w in windows:
        camera = data["cameras"][w["camera"]]
        check((camera["width"], camera["height"]) == NATIVE, "unexpected resolution")
        role = ROBOTS.index("jaco_" + w["camera"].removesuffix("_wrist"))
        i = GEMS.index(w["gem"])
        start = w["first_frame"]
        film = [track.sample(t) for t, _ in times[start : w["last_frame"] + 1]]
        poses = dict(joint_poses(np.array([f["q"][role] for f in film]), geometry))
        stone = np.array([f["bodies"][i] for f in film])
        poses["quartz"] = (stone[:, :3], matrix(stone[:, 3:]))
        for k in range(len(film)):
            objects = dict(optical_meshes(poses, meshes, camera, k))
            for size, rows in counts.items():
                masks, hidden = project(objects, size, camera)
                pads = [masks[f"pad_{j}"].sum() for j in FINGERS]
                rows.append([*pads, masks["quartz"].sum(), hidden])
                if size == INSET:
                    y = 212 * role
                    levels.append(contrast(masks, pixels[start + k][y : y + 208], role))
    for size, rows in counts.items():
        a, b, c, quartz, _ = np.min(rows, axis=0)
        hidden = max(row[-1] for row in rows)
        print(
            f"{key} {size}, {len(rows)} views. Minimum pixels per pad {a}/{b}/{c}, "
            f"quartz {quartz}. Maximum hidden quartz pixel count {hidden}."
        )
    colour, brightness = np.min(levels, axis=0)
    print(f"Minimum colour difference {colour:.1f}, finger contrast {brightness:.1f}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DOWNLOADS)
    args = parser.parse_args()
    geometry = json.loads(REPORT.read_text())["geometry"]
    meshes = usd_visuals()
    meshes["link_7"] = join(meshes["link_7"], camera_mesh())
    meshes["quartz"] = gem(0)[0].mesh
    for j in FINGERS:
        meshes[f"pad_{j}"] = rounded_block(geometry["half_size"], geometry["bevel"])
    for name in ("win.mp4", "lose.mp4"):
        inspect(args.source / name, geometry, meshes)


if __name__ == "__main__":
    main()
