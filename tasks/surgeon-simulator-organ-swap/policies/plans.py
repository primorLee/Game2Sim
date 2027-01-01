"""Reference plans for the organ-swap bench.

All plans call the same pick, transfer, lower and release skills. The winning
plan locks the self-retaining retractor; the losing plan skips that one
decision. The shortcut tries to save time by releasing the donor from carrier
height instead of lowering it into the implant collar.
"""
from env.arm import CLOSED, OPEN
from env.rules import SOCKETS, WASTE


def _retract(arm):
    """Clasp the orange rack knob, draw it to full extension, and let go."""
    high, grasp = [0.82, 0.015, 0.80], [0.82, 0.015, 0.600]
    yield from arm.move_to(high, 1.7, OPEN)
    yield from arm.settle(high, 0.5, OPEN)
    yield from arm.move_to(grasp, 1.5, OPEN)
    yield from arm.settle(grasp, 0.5, OPEN)
    yield from arm.set_gripper(0.016, 0.9)
    yield from arm.hold(0.3, 0.016)
    yield from arm.move_to([0.82, 0.015, 0.82], 3.2, 0.016)
    yield from arm.settle([0.82, 0.015, 0.82], 0.4, 0.016)
    yield from arm.set_gripper(OPEN, 0.8)
    yield from arm.hold(0.3, OPEN)
    yield from arm.move_to([0.82, 0.015, 0.91], 1.4, OPEN)
    yield from arm.settle([0.82, 0.015, 0.91], 0.4, OPEN)


def _recover(arm, name, high=0.86, settle=0.5):
    """Go above an organ, descend, pinch, and lift it 0.14 m clear."""
    world = arm.world
    p = world.organ_pos(name)
    x, y, z = [float(v) for v in p]
    above = [x, y, high]
    grasp = [x, y, z + 0.004]
    yield from arm.move_to(above, 2.0, OPEN)
    yield from arm.settle(above, settle, OPEN)
    yield from arm.move_to(grasp, 1.9, OPEN)
    yield from arm.settle(grasp, settle, OPEN)
    yield from arm.set_gripper(CLOSED, 0.9)
    yield from arm.hold(0.3, CLOSED)
    yield from arm.move_to([x, y, 0.84], 1.7, CLOSED)
    yield from arm.settle([x, y, 0.84], 0.45, CLOSED)


def _discard_failed(ep, name):
    arm = ep.arm
    yield from _recover(arm, name, high=0.81, settle=0.5)
    wx, wy = WASTE
    yield from arm.move_to([wx, wy, 0.84], 2.2, CLOSED)
    yield from arm.settle([wx, wy, 0.84], 0.55, CLOSED)
    # Let the diseased phantom fall into the receiver; it is not a candidate implant.
    yield from arm.set_gripper(OPEN, 0.8)
    yield from arm.hold(1.0, OPEN)
    yield from arm.move_to([wx, wy, 0.90], 1.2, OPEN)
    yield from arm.settle([wx, wy, 0.90], 0.45, OPEN)


def _implant_perhaps_careless(ep, name, careless=False):
    arm = ep.arm
    yield from _recover(arm, name, high=0.86, settle=0.55)
    anatomy = "liver" if name.endswith("liver") else "kidney"
    sx, sy = SOCKETS[anatomy]
    yield from arm.move_to([sx, sy, 0.84], 2.4, CLOSED)
    yield from arm.settle([sx, sy, 0.84], 0.65, CLOSED)
    if not careless:
        # Lower into the open collar until the graft is standing on the phantom bed.
        yield from arm.move_to([sx, sy, 0.75], 1.25, CLOSED)
        yield from arm.settle([sx, sy, 0.75], 0.6, CLOSED)
        yield from arm.set_gripper(OPEN, 0.55)
        yield from arm.hold(1.2, OPEN)
    else:
        # Shortcut: release from carrier height and hope the guard accepts the drop.
        yield from arm.set_gripper(OPEN, 0.45)
        yield from arm.hold(1.2, OPEN)
    yield from arm.move_to([sx, sy, 0.89], 1.35, OPEN)
    yield from arm.settle([sx, sy, 0.89], 0.65, OPEN)


def _procedure(ep, *, retract=True, careless=False):
    if retract:
        yield from _retract(ep.arm)
    for name in ("failed_liver", "failed_kidney"):
        yield from _discard_failed(ep, name)
    for name in ("donor_liver", "donor_kidney"):
        yield from _implant_perhaps_careless(ep, name, careless=careless)


def winning_swap(ep):
    yield from _procedure(ep, retract=True)


def clamp_omitted(ep):
    """Same skills and sequence; the one changed decision is not locking the retractor."""
    yield from _procedure(ep, retract=False)


def carrier_height_drop(ep):
    """Shortcut: skip the final slow lowering into the two implant collars."""
    yield from _procedure(ep, retract=True, careless=True)


def nothing(ep):
    """A policy that stands still, used to inspect the reset."""
    return iter(())
