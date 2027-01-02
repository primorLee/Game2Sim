"""Five approaches to one metal receiving terminal. Layout generation needs only the standard library."""

from math import atan, cos, sin
from random import Random
from xml.etree.ElementTree import SubElement as add

LANES = (1.16, 0.0, -1.16)
STOPS = (10.0, 20.0, 30.0, 40.0, 50.0)
DOCK = STOPS[-1]
GATE = 1.2
RUN = 1.55


def layout(seed):
    rng = Random(seed)
    paths = []
    hazards = {}
    for i, stop in enumerate(STOPS):
        x = round(stop - 5 + rng.uniform(-0.14, 0.14), 3)
        safe = rng.choice([0, 2])
        rises = [round(rng.uniform(0.36, 0.48), 3)] * 3
        rises[1] = round(rng.uniform(0.05, 0.075), 3)
        rises[safe] = round(rng.uniform(0.085, 0.114), 3)
        if i in (1, 2):
            hazards[i] = [1, 2 - safe]
        elif i == 3 or rng.random() < 0.48:
            rises[1], rises[safe] = rises[safe], rises[1]
            if i == 3:
                rises[1] = round(rng.uniform(0.32, 0.39), 3)
        paths.append((x, rises))
    return {
        "version": 8,
        "bends": [round(rng.uniform(-0.14, 0.14), 3) for _ in STOPS],
        "paths": paths,
        "hazards": hazards,
        "masses": [1.8] * 6,
        "gravel": [
            [round(rng.uniform(0.009, 0.019), 3) for _ in range(4)] for j in LANES
        ],
        "banks": [
            0,
            0,
            0,
            0,
            0.038,
        ],
    }


def describe(seed):
    plan = layout(seed)
    problems = []
    for i, (x, rises) in enumerate(plan["paths"]):
        clear = [
            j
            for j, h in enumerate(rises)
            if h < 0.16 and j not in plan["hazards"].get(i, [])
        ]
        if not clear:
            problems.append("no gentle clear lane")
    return {
        "objects": 6,
        "max_bank": abs(plan["banks"][4]),
        "max_rise_m": max(max(r) for _, r in plan["paths"]),
        "layout": plan,
        "problems": problems,
    }


def scene(seed):
    from env.porter import pack_xml

    plan = layout(seed)
    xml = pack_xml(plan["masses"])
    world = xml.find("worldbody")
    # The gap under the fourth crossing is real. Only the hinged ladder spans it.
    mid = plan["paths"][3][0]
    for k, (left, right) in enumerate([(-6, mid - 1.31), (mid + 1.31, 57)]):
        add(
            world,
            "geom",
            name=f"road{k}",
            type="box",
            pos=f"{(left + right) / 2} 0 -.21",
            size=f"{(right - left) / 2} 2.02 .21",
            rgba=".43 .42 .34 1",
        )
    for i, (x, rises) in enumerate(plan["paths"]):
        for j, (y, h) in enumerate(zip(LANES, rises)):
            y += plan["bends"][i]
            if i == 3:
                continue
            for sign in [-1, 1]:
                add(
                    world,
                    "geom",
                    name=f"stripe{i}_{j}_{sign}",
                    type="box",
                    size=".025 .035 .003",
                    pos=f"{x} {y + sign * 0.35} {h + 0.001}",
                    rgba=".08 .78 .85 1",
                    contype="0",
                    conaffinity="0",
                )
            for s in (-1, 1):
                span = RUN if i != 4 else RUN + s * 0.23
                angle = s * atan(h / span)
                width = 0.37 if i == 3 else 0.579
                add(
                    world,
                    "geom",
                    type="box",
                    name=f"hill{i}_{j}_{s}",
                    size=f"{span / 2 / cos(angle)} {width} .045",
                    pos=f"{x + s * span / 2 + 0.045 * sin(angle)} {y} {h / 2 - 0.045 * cos(angle)}",
                    euler=f"{plan['banks'][i]} {angle} 0",
                    rgba=".44 .43 .38 1",
                )
            if i == 1:
                for k, rise in enumerate(plan["gravel"][j]):
                    dx = (k - 1.5) * 0.66
                    z = h * (1 - abs(dx) / RUN)
                    add(
                        world,
                        "geom",
                        name=f"shale{j}_{k}",
                        type="box",
                        pos=f"{x + dx} {y + (-1) ** k * 0.075} {z + rise - 0.033}",
                        size=".145 .36 .033",
                        euler=f".016 {atan(h / RUN) * (1 if dx > 0 else -1)} {(-1) ** k * 0.10}",
                        rgba=".33 .36 .36 1",
                    )
            if h > 0.3:
                for k in (-1, 1):
                    add(
                        world,
                        "geom",
                        name=f"stone{i}_{j}_{k}",
                        type="box",
                        size=".23 .42 .12",
                        pos=f"{x + k * 0.71} {y - k * 0.09} {h * 0.5}",
                        euler=f".08 {k * 0.22} .16",
                        rgba=".32 .37 .36 1",
                    )
    gate = add(world, "body", name="gate", pos=f"{GATE} -1 .97")
    add(
        gate,
        "joint",
        name="swing",
        type="hinge",
        axis="0 0 -1",
        range="0 1.7",
        damping=".05",
        stiffness=".08",
    )
    add(
        gate,
        "geom",
        name="rail",
        type="box",
        pos="0 .79 0",
        size=".026 .79 .099",
        mass=".18",
        rgba=".89 .31 .09 1",
    )
    # Flat hazard paint belongs to the rock surface, not a free-standing post.
    for i, lanes in plan["hazards"].items():
        x, rises = plan["paths"][i]
        for lane in lanes:
            y = LANES[lane] + plan["bends"][i]
            for j in (-1, 0, 1):
                dx = -0.35 + 0.105 * j
                h = rises[lane]
                add(
                    world,
                    "geom",
                    name=f"warning{i}_{lane}_{j}",
                    type="box",
                    pos=f"{x + dx} {y} {h * (1 + dx / RUN) + 0.002}",
                    size=".021 .23 .001",
                    euler=f"0 {-atan(h / RUN)} 0",
                    rgba=".96 .44 .08 1",
                    contype="0",
                    conaffinity="0",
                )
    # One motorized receiving bed indexes the delivered cases down the hall.
    bed = add(world, "body", name="conveyor", pos=f"{DOCK + 0.44} -.8 .485")
    add(
        bed,
        "joint",
        name="index",
        type="slide",
        axis="-1 0 0",
        range="0 1.62",
        damping="90",
    )
    add(
        bed,
        "geom",
        name="mat0",
        type="box",
        size="1.24 .343 .035",
        mass="3.2",
        rgba=".07 .39 .42 1",
        priority="1",
        solref=".012 1",
    )
    add(
        xml.find("actuator"),
        "position",
        joint="index",
        kp="1300",
        ctrlrange="0 1.6",
        forcerange="-40 40",
    )
    for i, x in enumerate([DOCK]):
        panel = add(world, "body", name=f"terminal{i}", pos=f"{x + 0.11} .329 .78")
        add(
            panel,
            "joint",
            name=f"switch{i}",
            type="slide",
            axis="0 1 0",
            range="0 .32",
            damping="2",
            stiffness="15",
        )
        add(
            panel,
            "geom",
            name=f"receipt{i}",
            type="box",
            size=".22 .015 .19",
            mass=".11",
            rgba=".03 .72 .68 1",
        )
    from env.encounters import equipment

    equipment(xml, plan)
    from env.look import fixtures

    fixtures(xml, seed)
    return xml
