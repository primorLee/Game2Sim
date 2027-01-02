"""Check the four seed-0 inventories and drop tests. Lengths in mm, masses in g.

Usage: python -B mass.py geoms.csv check.log
See evidence.md for the construction assumptions and reference data.
"""
import csv
from collections import defaultdict
from math import pi, prod
from pathlib import Path
import re
import sys

AL, STEEL, BRASS, ABS = .00270, .00785, .00850, .00104  # g/mm³


def tube(radius, length, wall):
    return pi * length * (radius**2 - (radius - wall)**2)


def shell(size, wall):
    return prod(size) - prod(x - 2 * wall for x in size)


def pull(dims):
    w, h, length = sorted(dims)
    return STEEL * length * (w * h - (w - 2) * (h - 2))  # 1 mm wall


def drawer(parts):
    # Roll-formed edges give the panel boxes depth. Use each panel face just once.
    front, floor, back, side1, post1, side2, post2, bar = parts
    panels = (front, floor, back, side1, side2)
    sheet = sum(prod(sorted(panel)[1:]) for panel in panels)
    return .8 * AL * sheet + sum(map(pull, (post1, post2, bar)))


def read_drops(log):
    result = {}
    for line in Path(log).read_text().splitlines():
        if m := re.match(r"^(\w+) geoms ", line):
            team = m[1]
        if m := re.match(r"\s+drop (\w+) kg, .*xyz@2s ([\d.]+)", line):
            result[team, m[1]] = 1000 * float(m[2])
    return result


def main(geoms, log):
    drops = read_drops(log)
    groups = defaultdict(list)
    with open(geoms, newline="") as f:
        for row in csv.DictReader(f):
            for team in row["models"].split():
                groups[team].append(row)
    assert set(groups) == {"panda", "mixed", "ur5e", "xarm7"}
    results = defaultdict(list)

    for team, rows in groups.items():
        body = {r["body"]: r for r in rows}
        geom = {r["geom"]: r for r in rows if r["geom"]}

        def mass(name, field="subtree_kg"):
            return 1000 * float(body[name][field])

        def size(name):
            return [1000 * float(v) for v in geom[name]["size"].split()]

        def box(name):
            return [2 * v for v in size(name)]

        def boxes(owner):
            parts = sorted((r for r in rows if r["body"] == owner), key=lambda r: int(r["id"]))
            assert all(r["kind"] == "box" for r in parts)
            return [box(r["geom"]) for r in parts]

        def compare(label, actual, ref):
            ratio = actual / ref
            assert 1 / 3 <= ratio <= 3, (team, label, actual, ref)
            results[label, round(actual, 5), round(ref, 3), round(ratio, 4)].append(team)

        for i in range(3):
            # The free root's inertia is absent from the per-geom CSV.
            compare(f"fruit {i}", drops[team, f"fruit_{i}_free"], 180.56)
        for k in ("lamp", "radio"):
            r = size(k + "_pellet")[0]
            assert mass(k + "_ball") == drops[team, k + "_free"]
            birch = 38 * 453.59237 / 304.8**3
            compare("ball", mass(k + "_ball"), 4 * pi * r**3 / 3 * birch)
            radius, half, _ = size(k + "_piston")
            target = ABS * shell(box(k + "_target"), 1.5) + STEEL * tube(radius, 2 * half, 1)
            compare("target", mass(k + "_head"), target)

        plate = ABS * (shell(box("lid_plate"), 1.5) + shell(box("display_body"), 1.5))
        hinges = [size(f"bearing_{i}") for i in (-1, 1)]
        lid = plate + AL * (shell(box("lift"), 1) + sum(tube(r, 2 * h, 2) for r, h, _ in hinges))
        compare("lid excl. wires", mass("cover", "body_kg"), lid)
        for i in range(3):
            assert all(size(f"tube{i}_{n}")[0] == 4.3 for n in range(6))
            length = sum(2 * size(f"tube{i}_{n}")[1] for n in range(6))
            compare("wire", mass(f"wire{i}_0"), length * .130)
        assert abs(mass("cover") - mass("cover", "body_kg")
                   - sum(mass(f"wire{i}_0") for i in range(3))) < 1e-5
        for i in range(4):
            compare("panel", mass(f"curtain_{i}_0"), .798 * .274 * 450)
            compare("selector", mass(f"slide{i}"), AL * prod(box(f"knob{i}")))
        compare("tab", mass("handle"), AL * prod(box("drift_tab")))
        for di in ("up", "down", "left", "right"):
            compare("key", mass("key_" + di), ABS * prod(box("pad_" + di)))
        for i in range(6):
            cap, shaft = size(f"pin{i}"), size(f"stem{i}")
            plunger = 2 * pi * (BRASS * cap[0]**2 * cap[1] + STEEL * shaft[0]**2 * shaft[1])
            compare("plunger", mass(f"plunger{i}"), plunger)

        for kind in ("bench", "rack"):
            for i in range(3):
                name = f"van_{kind}_drawer_{i}"
                compare(kind + " drawer", mass(name), drawer(boxes(name)))
        for i in range(5):
            name = f"van_locker_{i}"
            panel, bar, post1, post2, label = boxes(name)
            door = STEEL * panel[1] * panel[2] + sum(map(pull, (bar, post1, post2)))
            compare("door", mass(name), door)
        for i in range(2):
            name = f"van_tuner_{i}"
            main, cap = [size(r["geom"]) for r in rows
                         if r["body"] == name and r["kind"] == "cylinder"]
            r, half, _ = main
            dial = AL * (tube(r, 2 * half - 3, 3) + pi * (r**2 * 3 + cap[0]**2 * 2 * cap[1]))
            compare("dial", mass(name), dial)

        arm = "panda" if team == "mixed" else team
        hand, arm_g, hand_g = {
            "panda": ("hand", 18000, 730),
            "ur5e": ("robotiq", 20700, 925),
            "xarm7": ("xarm_gripper_base_link", 13700, 802),
        }[arm]
        for role in ("A" if team == "mixed" else "ABC"):
            g = mass(role + "_" + hand)
            assert g == mass("A_" + hand)
            compare(arm + " arm", mass(role + "_base") - g, arm_g)
            compare(arm + " hand", g, hand_g)
        assert geom["A_probe"]["body"] == geom["probe_ferrule"]["body"] == "A_" + hand
        if team == "mixed":
            compare("Stretch", mass("B_base_link"), 24000)
            compare("G1", mass("C_pelvis"), 35000)

    print("name,compiled_g,reference_g,ratio,count_all_teams")
    for key, teams in results.items():
        print(*key, len(teams), sep=",")


if __name__ == "__main__":
    main(*sys.argv[1:])
