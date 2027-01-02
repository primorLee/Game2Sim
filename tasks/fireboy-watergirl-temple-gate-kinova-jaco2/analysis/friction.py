"""Negative control for the empty-room lift. The scored environment never imports this file."""

import argparse
import hashlib
import json
import struct
from unittest.mock import patch

from analysis.audit import OUT, ROOT, check
from analysis.rerun import invoke
from env.bench import Stand
from env.fixtures import GRIP_Z, PLINTH_Z
from env.robot import CARRY_Z, JOINTS, pads, root
from env.rules import GEMS, ROBOTS, value

REPORT = OUT / "friction.json"
RATES = (200, 400)


def measure(hz, smooth):
    from env.isaac.app import launch

    launch()
    from pxr import PhysxSchema, UsdPhysics, UsdShade

    from env.isaac.stage import FRICTION
    from env.robot import TIPS

    # Combine by minimum in the control only. Leaving the default maximum
    # would give the contacts the crystal's nonzero coefficient.
    material = (0.0, "min") if smooth else FRICTION["rubber"]
    with patch.dict(FRICTION, rubber=material):
        room = Stand(20, 1 / hz)
    world = room._world
    for robot in ROBOTS:
        for tip in TIPS:
            pad = world.draw.prim(f"{root(robot)}/arm/{tip}/pad")
            mat, _ = UsdShade.MaterialBindingAPI(pad).ComputeBoundMaterial("physics")
            usd = UsdPhysics.MaterialAPI(mat.GetPrim())
            physx = PhysxSchema.PhysxMaterialAPI(mat.GetPrim())
            check(
                usd.GetStaticFrictionAttr().Get()
                == usd.GetDynamicFrictionAttr().Get()
                == material[0]
                and physx.GetFrictionCombineModeAttr().Get() == material[1],
                "unexpected friction on a fingertip",
            )
    targets = hashlib.sha256()
    tick = struct.Struct("<" + "d" * (2 * len(JOINTS)))

    def lift(arm):
        for command in arm.grasp(GEMS[arm.index]):
            targets.update(tick.pack(*command.q, *command.dq))
            yield command

    hands = [dict(peak_weakest_N=0.0, peak_lift_mm=0.0) for _ in ROBOTS]

    def observe(_):
        for i, row in enumerate(hands):
            force = float(world.forces[i, pads(i)].min())
            rise = 1000 * (float(world.poses[i, 2]) - PLINTH_Z)
            row["peak_weakest_N"] = max(row["peak_weakest_N"], force)
            row["peak_lift_mm"] = max(row["peak_lift_mm"], rise)
            row.update(final_weakest_N=force, final_lift_mm=rise)

    room._monitor = observe
    room.run(*(lift(arm) for arm in room.arms))
    for row, robot in zip(hands, world.robots):
        row["final_grip_height_mm"] = 1000 * float(robot.grip().at[2])
    return dict(
        hz=hz,
        coefficient=material[0],
        combine=material[1],
        ticks=room.ticks,
        commands_sha256=targets.hexdigest(),
        hands=hands,
    )


def verify(rows):
    check(len(rows) == 4, "expected four stand runs")
    check(
        len({(r["ticks"], r["commands_sha256"]) for r in rows}) == 1,
        "lift commands differ",
    )
    expected = 1000 * (CARRY_Z - GRIP_Z - PLINTH_Z)
    for row, hz, mu in zip(rows, (200, 200, 400, 400), (2, 0, 2, 0)):
        check(
            row["hz"] == hz and row["coefficient"] == mu, "missing friction condition"
        )
        check(row["combine"] == ("max" if mu else "min"), "unexpected contact mode")
        check(len(row["hands"]) == 2, "missing hand")
        for hand in row["hands"]:
            check(
                hand["peak_weakest_N"] > value("finger_contact"),
                "no three-finger pinch",
            )
            check(
                abs(hand["final_grip_height_mm"] - 1000 * CARRY_Z) < 1,
                "incomplete lift",
            )
            if mu:
                check(abs(hand["final_lift_mm"] - expected) < 3, "specimen slipped")
                check(
                    hand["final_weakest_N"] > value("finger_contact"), "lost a contact"
                )
            else:
                check(
                    hand["peak_lift_mm"] < 1000 * value("gem_lift"),
                    "lifted without friction",
                )
                check(abs(hand["final_lift_mm"]) < 1, "specimen left the plinth")
                check(
                    hand["final_weakest_N"] < value("finger_contact"), "still touching"
                )
    print(
        "Identical references in four runs. Both specimens lift only with friction at both rates."
    )


def run():
    rows = []
    for hz in RATES:
        for surface in ("rubber", "smooth"):
            name = f"friction-{hz}-{surface}"
            invoke(name, "-m", "analysis.friction", "--stand", str(hz), surface)
            rows.append(
                json.loads((ROOT / "recordings" / (name + ".json")).read_text())
            )
    verify(rows)
    REPORT.write_text(json.dumps(rows, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--run", action="store_true", help="rebuild the four isolated stand tests"
    )
    modes.add_argument("--stand", nargs=2, help=argparse.SUPPRESS)
    options = parser.parse_args()
    if options.stand:
        rate, kind = options.stand
        check(int(rate) in RATES and kind in ("rubber", "smooth"), "unknown stand test")
        result = measure(int(rate), kind == "smooth")
        path = ROOT / "recordings" / f"friction-{rate}-{kind}.json"
        path.write_text(json.dumps(result, allow_nan=False))
    elif options.run:
        run()
    else:
        verify(json.loads(REPORT.read_text()))
