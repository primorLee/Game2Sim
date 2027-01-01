"""The RGB stage shared by live observations, stills and recorded trajectories."""

from env.architecture import airlocks, dressing, masonry, roof, sconces
from env.cameras import looking, rig
from env.channels import channel
from env.fixtures import INDEX, PIVOT_Z
from env.metalwork import (
    ballast,
    gate,
    gem,
    grip_roller,
    guides,
    iron_fork,
    lever_case,
    pedestal,
    plate,
    socket,
)
from env.rules import EXITS, GATES, GEMS, PLATES
from env.stuff import ROOT, known, photographs, sky


def lighting(draw, layout):
    draw.frame("/World/Light")
    draw.dome("/World/Light/Sky", (0.86, 0.918, 1.0), 186.0, "urban_courtyard_02")
    for i, x in enumerate((1.41, 3.73, 6.25, 8.75, 10.56, 12.64)):
        eye = (x + 0.36, 1.14, 3.955)
        draw.panel(
            f"/World/Light/Clerestory{i}",
            eye,
            1.69,
            0.89,
            (0.772, 0.893, 1.0),
            1610.0 if i in (0, 2, 4) else 1100.0,
            looking(eye, (x - 0.61, -1.21, 0)),
        )
    for i, (pos, yaw) in enumerate(sconces()):
        x, y, z = pos
        draw.lamp(
            f"/World/Light/Wall{i}",
            (x, y - 0.154 * (1 if y > 0 else -1), z),
            0.062,
            (1.0, 0.475, 0.176),
            36500,
        )
    for i, name in enumerate(EXITS):
        _, y = layout["stations"][name]
        draw.lamp(
            f"/World/Light/Exit{i}",
            (13.10, y, 2.40),
            0.092,
            ((1.0, 0.406, 0.144), (0.33, 0.641, 1.0))[i],
            30100,
        )
    a, b, c, d = layout["pools"]["lava_pool"]
    for i in range(5):
        draw.lamp(
            f"/World/Light/Furnace{i}",
            ((a + b) / 2, c + (i + 0.5) * (d - c) / 5, -0.046),
            0.085,
            (1.0, 0.218, 0.039),
            10900,
        )
    a, b, c, d = layout["pools"]["water_pool"]
    for i in range(4):
        eye = (a + 0.081, c + (i + 0.5) * (d - c) / 4, -0.139)
        draw.panel(
            f"/World/Light/Drain{i}",
            eye,
            0.41,
            0.027,
            (0.38, 0.68, 0.79),
            5450,
            looking(eye, (b, eye[1], -0.18)),
        )
    draw.panel(
        "/World/Light/Well",
        ((a + b) / 2, (c + d) / 2, 3.671),
        0.51,
        2.25,
        (0.701, 0.865, 1.0),
        1470,
    )
    x, y = layout["stations"]["temple_lever"]
    eye = (x - 0.392, y - 0.23, 1.672)
    draw.panel(
        "/World/Light/Inspection",
        eye,
        0.279,
        0.113,
        (1.0, 0.811, 0.61),
        28800.0,
        looking(eye, (x, y, 0.919)),
    )
    for i, name in enumerate(GEMS):
        x, y = layout["stations"][name]
        draw.panel(
            f"/World/Light/Specimen{i}",
            (x - 0.165, y, 2.81),
            0.42,
            0.21,
            (1.0, 0.89, 0.74),
            4300.0 if i % 2 == 0 else 6800.0,
        )


def check_assets():
    catalogue = known()
    missing = [k for k in catalogue["surfaces"] if not photographs(k)]
    missing.extend(
        k
        for k, item in catalogue["models"].items()
        if not (ROOT / item["file"]).is_file()
    )
    if missing or not sky("urban_courtyard_02"):
        raise FileNotFoundError(
            f"Run python -m env.get_assets before rendering. Missing {missing} or sky."
        )


class Temple:
    def __init__(self, draw, layout, cameras):
        check_assets()
        draw.frame("/World/Plant")
        for name, parts in (
            ("Shell", masonry(layout)),
            ("Roof", roof()),
            ("Ends", airlocks(layout)),
            ("Equipment", dressing(layout)),
        ):
            draw.model("/World/Plant/" + name, parts)
        lighting(draw, layout)
        s = layout["stations"]
        for name, rect in layout["pools"].items():
            a, b, c, d = rect
            draw.model(
                "/World/Plant/" + name,
                channel(name, rect),
                ((a + b) / 2, (c + d) / 2, 0),
            )
        for i, name in enumerate(GEMS):
            draw.model("/World/Plant/Stand" + str(i), pedestal(i), (*s[name], 0.0))
            draw.model(f"/World/{name}/Quartz", gem(i))
        for i, name in enumerate(PLATES):
            draw.model("/World/Plant/Socket" + str(i), socket(), (*s[name], 0.0))
            draw.model(f"/World/{name}/Tread", plate())
        for i, name in enumerate(GATES):
            x, y, width = layout["doors"][name]
            draw.model(f"/World/{name}/Bars", gate(width))
            draw.model("/World/Plant/Guides" + str(i), guides(width), (x, y, 0.0))
        draw.model("/World/stone_crate/Ballast", ballast())
        draw.model("/World/temple_lever/Fork", iron_fork())
        draw.model("/World/handle/Roller", grip_roller())
        draw.model(
            "/World/Plant/Backplate", lever_case(), (*s["temple_lever"], PIVOT_Z)
        )
        self.camera_paths = {}
        for name, (width, height) in cameras.items():
            path, at, turn, fov = rig(name, layout)
            draw.camera(path, at, turn, fov, width / height)
            self.camera_paths[name] = path
        self.visible = {}
        self.time = 0.0

    def update(self, t, hud, poses):
        self.time = t
        self.visible = {name: bool(poses[INDEX[name]][2] > 1.58) for name in GATES}
