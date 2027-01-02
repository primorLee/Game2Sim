"""The plans of Moon Sweepers. They share the same skills from env/arm.py and differ in decisions.

All plans may read the true state of the simulation; interface.py is the restricted camera-and-tools view
for external models.
"""

from env import arm as skills
from env import world as W


def _brush_offset(ep):
    """Measured offset of the brush body origin from the gripper TCP while it is held."""
    bp = ep.world.brush_position()
    tp = ep.arm.tcp_pos()
    return (bp[0] - tp[0], bp[1] - tp[1], bp[2] - tp[2])


def _brush_pick_up(ep):
    b = ep.layout["brush"]
    bx, by, bz = float(b["x"]), float(b["y"]), float(b["z"])
    skills.move_to(ep, (bx, by, bz + 0.12), speed=0.20, accel=1.0, tol=0.002, timeout=15.0)
    skills.move_to(ep, (bx, by, bz), speed=0.06, accel=0.6, tol=0.0015, timeout=12.0)
    skills.settle(ep, 0.15)
    skills.set_gripper(ep, 0.0, 0.45)
    skills.hold(ep, 0.25)
    skills.move_to(ep, (bx, by, bz + 0.14), speed=0.08, accel=0.6, tol=0.003, timeout=10.0)
    skills.hold(ep, 0.10)


def _brush_return(ep):
    b = ep.layout["brush"]
    bx, by, bz = float(b["x"]), float(b["y"]), float(b["z"])
    ox, oy, oz = _brush_offset(ep)
    skills.move_to(ep, (bx - ox, by - oy, bz + 0.15 - oz), speed=0.18, accel=1.0, tol=0.003, timeout=15.0)
    skills.move_to(ep, (bx - ox, by - oy, bz - oz), speed=0.08, accel=0.6, tol=0.002, timeout=10.0)
    skills.set_gripper(ep, 0.04, 0.35)
    skills.hold(ep, 0.10)
    skills.move_to(ep, (bx, by, bz + 0.16), speed=0.12, accel=0.8, timeout=10.0)


def _sweep_once(ep, index):
    layout_sample = ep.layout["samples"][index]
    height = float(layout_sample["height"])
    sx, sy, _ = ep.world.sample_position(index)
    ox, oy, oz = _brush_offset(ep)
    # where the brush body origin should be so the bristle pad pushes the upper half of the sample
    # and the handle stays clear of the sample
    brush_z = W.TABLE_TOP_Z + height / 2.0 + W.BRUSH_HEAD_BELOW_GRIP + 0.002
    brush_x_start = max(0.36, sx - 0.040)
    brush_x_end = 0.650
    skills.sweep_stroke(
        ep,
        y=sy - oy,
        x_start=brush_x_start - ox,
        x_end=brush_x_end - ox,
        z_sweep=brush_z - oz,
        speed=0.08,
        accel=0.6,
        above=0.06,
    )
    for _ in range(12):
        if index in ep.game.accepted or ep.game.over:
            break
        skills.hold(ep, 0.1)


def sweep_and_seal(ep):
    """Pick the brush, sweep each of the five dust piles into its recovery gate, return the brush, press the latch."""
    _brush_pick_up(ep)
    for index in range(len(ep.layout["samples"])):
        if ep.game.over:
            break
        for attempt in range(2):
            _sweep_once(ep, index)
            if index in ep.game.accepted or index in ep.game.rejected:
                break
            pos = ep.world.sample_position(index)
            if pos[2] < W.TABLE_TOP_Z - 0.02:
                skills.hold(ep, 0.3)
                break
    _brush_return(ep)
    skills.set_gripper(ep, 0.0, 0.25)
    l = ep.layout["latch"]
    skills.press_latch(ep, (float(l["x"]), float(l["y"]), float(l["z"])))


def direct_dust_shortcut(ep):
    """Skip the brush: grab each compacted dust puck and drop it over its gate, then press the latch."""
    for index in range(len(ep.layout["samples"])):
        if ep.game.over:
            break
        sx, sy, sz = ep.world.sample_position(index)
        gate_y = W.LANES_Y[index]
        skills.move_to(ep, (sx, sy, 0.95), speed=0.20, accel=1.0, tol=0.003, timeout=15.0)
        skills.move_to(ep, (sx, sy, sz), speed=0.08, accel=0.8, tol=0.002, timeout=10.0)
        skills.set_gripper(ep, 0.0, 0.50)
        skills.hold(ep, 0.15)
        skills.move_to(ep, (sx, sy, sz + 0.08), speed=0.10, accel=0.7, tol=0.003, timeout=10.0)
        skills.move_to(ep, (0.6825, gate_y, sz + 0.10), speed=0.18, accel=1.0, tol=0.003, timeout=15.0)
        skills.set_gripper(ep, 0.04, 0.30)
        skills.hold(ep, 0.80)
    skills.set_gripper(ep, 0.0, 0.25)
    l = ep.layout["latch"]
    skills.press_latch(ep, (float(l["x"]), float(l["y"]), float(l["z"])))


def nothing(ep):
    """Stand still until the administrative stop ends the round."""
    return
