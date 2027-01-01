"""RTX presentation. The same scene and mounted optics serve replay and live RGB."""

from env import architecture, equipment, guard, housing, loading
from env.bank_scene import PATHS
from env.cameras import (
    EYE,
    HEAD_EYE,
    HEAD_TURN,
    WRIST_EYE,
    WRIST_OPTICAL,
    WRIST_TURN,
    looking,
)
from env.dressing import dressing
from env.isaac.robot import FINGER_PATHS
from env.isaac.security import CCTV, DOOR
from env.isaac.security import ROOT as SECURITY
from env.layout import BAY_X
from env.materials import AMBER, GREEN, RUBBER, Parts
from env.robot import ROOT
from env.turns import quat_of


def lighting(draw, l):
    m = l["mirror"]
    draw.frame("/World/Light")
    draw.dome("/World/Light/Evening", (1, 1, 1), 188, "modern_evening_street")
    for i, x in enumerate((4.86, 6.28, 7.72, 9.16, 10.59)):
        for j, y in enumerate((-1.10, 1.74)):
            draw.panel(f"/World/Light/Well{i}_{j}", (x, y * m, 3.724), 0.30, 0.30, (1.0, 0.806, 0.586), 10800)
    for i, y in enumerate((-1.83, 0.99, 3.24)):
        draw.panel(f"/World/Light/Cove{i}", (7.7, y * m, 3.438), 6.95, 0.102, (1.0, 0.766, 0.512), 2540)
    for i, x in enumerate((4.68, 6.39, 8.34)):
        draw.panel(f"/World/Light/Service{i}", (x, -2.929 * m, 2.878), 0.131, 1.17, (0.56, 0.78, 1.0), 3450)
    for j, s in enumerate((-1, 1)):
        draw.lamp(f"/World/Light/Laser{j}", (6.36, (-2.93 + s * 0.64) * m, 1.04), 0.021, (1, 0.002, 0.002), 7900)
    for i, x in enumerate((12.48, 14.28)):
        for j, y in enumerate((-1.90, 0, 1.90)):
            draw.panel(f"/World/Light/Vault{i}_{j}", (x, y, 3.44), 0.352, 1.15, (1.0, 0.935, 0.855), 4360)
    for j, s in enumerate((-1, 1)):
        at = (13.47, s * 3.65, 2.62)
        draw.panel(
            f"/World/Light/WallPack{j}", at, 3.49, 0.154, (0.58, 0.787, 1.0), 3580, looking(at, (14.33, 0, 0.92))
        )
    at = (11.631, 0, 2.96)
    draw.panel("/World/Light/Workbench", at, 6.8, 0.175, (1, 0.89, 0.738), 2890, looking(at, (14.24, 0, 0.94)))
    draw.panel("/World/Light/VaultDoor", (11.09, l["door_y"], 2.62), 0.128, 1.85, (1, 0.847, 0.685), 3480)
    at = (10.485, l["pivot"][1] - 0.22 * m, 1.77)
    draw.panel("/World/Light/Handle", at, 0.24, 0.38, (1, 0.786, 0.564), 2170, looking(at, l["pivot"]))
    draw.panel("/World/Light/Teller", (7.45, 2.72 * m, 2.38), 5.53, 0.104, (1, 0.82, 0.625), 2180)
    draw.panel("/World/Light/Counter", (7.45, 3.088 * m, 2.345), 5.33, 0.145, (1.0, 0.846, 0.678), 2470)
    for i, (x, y, z, width) in enumerate(((2.223, 3.055, 2.486, 2.0), (13.597, 3.08, 1.862, 2.4))):
        draw.panel(f"/World/Light/Rack{i}", (x, y * m, z), width, 0.052, (0.773, 0.888, 1.0), 1630)
    for i, x in enumerate((0.30, 2.15, 3.76)):
        for j, y in enumerate((-2.09, 0.46, 2.83)):
            draw.panel(f"/World/Light/Dock{i}_{j}", (x, y, 3.371), 0.156, 1.26, (0.58, 0.775, 1.0), 2650)
    for i, x in enumerate((-0.44, -1.32, -2.21)):
        draw.panel(f"/World/Light/Van{i}", (BAY_X + x, l["van_y"], 2.287), 0.125, 0.735, (0.81, 0.90, 1.0), 2860)


def optics(draw):
    base, hand = ROOT + "/base_link", ROOT + "/panda_hand"
    draw.repaint(base + "/visuals", housing.BASE_PAINTS)
    draw.model(base + "/deck_hardware", housing.deck_hardware())
    draw.model(base + "/mast_visual", housing.mast())
    draw.model(base + "/head", housing.head_model(), EYE, quat_of(HEAD_TURN))
    draw.model(hand + "/bracket", housing.wrist_adapter())
    draw.model(hand + "/lens", housing.lens_model(), WRIST_EYE + 0.014 * WRIST_TURN[:, 2], quat_of(WRIST_TURN))
    # Flush task light at the three existing LEDs on the wrist bracket.
    lamp = WRIST_EYE + WRIST_TURN @ (0.0, 0.0215, 0.0085)
    draw.panel(hand + "/task_light", lamp, 0.024, 0.006, (0.90, 0.95, 1.0), 8500, WRIST_TURN)
    for path, sign in zip(FINGER_PATHS, (-1, 1)):
        pad = Parts()
        pad.box(RUBBER, (0, sign * 0.0015, 0.042), (0.014, 0.0015, 0.014), 0.0014)
        draw.model(path + "/pad_visual", pad.done())
    for link in [*(f"panda_link{i}" for i in range(8)), "panda_hand", "panda_leftfinger", "panda_rightfinger"]:
        draw.repaint(ROOT + "/" + link + "/visuals", housing.ARM_PAINTS)


def overview(l):
    m = l["mirror"]
    return (3.90, -1.56 * m, 2.56), (8.09, 0.02 * m, 1.04), 63


class Bank:
    def __init__(self, draw, layout, cameras):
        self.draw = draw
        self.camera_paths = {}
        lighting(draw, layout)
        optics(draw)
        for f in (
            architecture.finishes,
            architecture.frontage,
            architecture.curtain_wall,
            architecture.service,
            architecture.envelope,
            architecture.teller,
            architecture.vault,
            loading.loading,
            loading.panel_van,
            dressing,
            equipment.laser_gate,
        ):
            draw.model("/World/interior/" + f.__name__, f(layout))
        for i, path in enumerate(PATHS[:5]):
            draw.model(path + "/shell", equipment.duffel(i))
        draw.model(PATHS[-1] + "/casting", equipment.lever())
        draw.model(DOOR + "/face", equipment.door(layout["door_width"], layout["mirror"]))
        draw.model(CCTV + "/lens", equipment.camera())
        guard.mount(draw, SECURITY)
        for state, mat in (("open", GREEN), ("closed", AMBER)):
            p = Parts()
            p.box(mat, (11.166, layout["door_y"], 2.753), (0.006, 0.274, 0.009))
            x, y, z = layout["pivot"]
            p.disc(
                mat,
                (x + 0.026, y + (-1 if state == "open" else 1) * 0.161, z + 0.012),
                0.011,
                0.004,
                axis=(1, 0, 0),
            )
            draw.model("/World/status/" + state, p.done())
        self.opened = None
        self.update({"opened": False})
        for name, (width, height) in cameras.items():
            if name == "overview":
                at, target, fov = overview(layout)
                turn = looking(at, target)
                path = "/World/Overview"
            elif name == "robot_head":
                at, turn, fov = HEAD_EYE, HEAD_TURN, 58.0
                path = ROOT + "/base_link/head_camera"
            elif name == "robot_wrist":
                at, turn, fov = WRIST_EYE, WRIST_OPTICAL, 77.0
                path = ROOT + "/panda_hand/wrist_camera"
            else:
                raise KeyError(name)
            draw.camera(path, at, turn, fov, width / height)
            self.camera_paths[name] = path

    def update(self, hud):
        if hud["opened"] != self.opened:
            self.opened = hud["opened"]
            self.draw.show("/World/status/open", self.opened)
            self.draw.show("/World/status/closed", not self.opened)
