"""The RGB stage shared by live observations, stills and recorded trajectories."""

from env.architecture import airlocks, dressing, masonry, roof, sconces
from env.cameras import looking, rig
from env.channels import channel
from env.fixtures import INDEX, PIVOT_Z
from env.layout import LENGTH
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
    reliquary,
    socket,
)
from env.rules import BASINS, EXITS, GATES, GEMS, PLATES
from env.stuff import ROOT, known, photographs, sky


def lighting(draw, layout):
    draw.frame("/World/Light")
    draw.dome("/World/Light/Sky", (0.86, 0.918, 1.0), 186.0, "urban_courtyard_02")
    for i, x in enumerate(
        (1.48, 3.77, 5.88, 8.83, 10.22, 12.68, 14.28, 16.48, 18.78, 20.52, 22.8, 24.11)
    ):
        eye = (x + 0.36, 1.53 * (-1) ** i, 4.40)
        draw.panel(
            f"/World/Light/Clerestory{i}",
            eye,
            2.20,
            1.29,
            (0.772, 0.893, 1.0),
            1420.0 if i % 3 == 0 else 980.0,
            looking(eye, (x - 0.61, -0.70 * (-1) ** i, 0)),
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
            (LENGTH - 0.70, y, 2.40),
            0.092,
            ((1.0, 0.406, 0.144), (0.33, 0.641, 1.0))[i],
            30100,
        )

    for name, (a, b, c, d) in layout["pools"].items():
        warm = name.startswith("lava")
        toxic = name.startswith("goo")
        hue = (
            (1.0, 0.205, 0.028)
            if warm
            else ((0.28, 1.0, 0.065) if toxic else (0.10, 0.66, 1.0))
        )
        nx, ny = max(1, round((b - a) / 0.75)), max(1, round((d - c) / 0.88))
        for j in range(nx):
            for i in range(ny):
                x, y = a + (j + 0.5) * (b - a) / nx, c + (i + 0.5) * (d - c) / ny
                draw.lamp(
                    f"/World/Light/{name}{i}_{j}",
                    (x, y, -0.050),
                    0.072,
                    hue,
                    12300.0 if warm else 6200.0 if toxic else 9100.0,
                )
        if not warm:
            draw.panel(
                "/World/Light/Well_" + name,
                ((a + b) / 2, (c + d) / 2, 3.82),
                (b - a) * 0.72,
                (d - c) * 0.72,
                (0.66, 0.92, 0.64) if toxic else (0.58, 0.84, 1.0),
                1240.0,
            )
    for i, name in enumerate(BASINS):
        x, y = layout["stations"][name]
        eye = (x - 0.29, y - 0.38, 2.48)
        draw.panel(
            f"/World/Light/Tray{i}",
            eye,
            0.54,
            0.31,
            (1.0, 0.76, 0.52) if i % 2 == 0 else (0.55, 0.76, 1.0),
            4730.0,
            looking(eye, (x, y, 0.71)),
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
            draw.model(f"/World/Plant/Tray{i}", reliquary(i), (*s[BASINS[i]], 0.0))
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
