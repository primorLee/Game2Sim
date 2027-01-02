"""An original maintenance crossing with a finite UV reserve."""

from math import hypot
from random import Random

CAP = 13.4
REFILL = 7.0
LIMIT = 46.0
GOAL_X = 12.7
MARKERS = ("pad1", "gate1", "pad2", "gate2")
FIXTURES = MARKERS + ("face1", "face2")
WALL = {"light": 0.0008, "nominal": 0.0012, "heavy": 0.0018}
GOAL = "Press both floor plates, use your hand to push each marked panel, and stop at the landing before collapse."


def layout(seed, mirror=False, profile="nominal"):
    rng = Random(seed)
    sign = (-1 if seed % 2 == 0 else 1) * (-1 if mirror else 1)
    return dict(
        version=2,
        wall_m=WALL[profile],
        pad1=round(rng.uniform(1.15, 1.45), 4),
        gate1=round(rng.uniform(2.37, 2.60), 4),
        pad2=round(rng.uniform(8.11, 8.40), 4),
        gate2=round(rng.uniform(10.41, 10.65), 4),
        uv=[round(rng.uniform(5.80, 6.12), 4), sign * round(rng.uniform(0.87, 1.12), 4)],
        radius=round(rng.uniform(0.45, 0.55), 4),
        end=GOAL_X,
    )


def inside(p, start):
    x, y = start["uv"]
    return hypot(p[0] - x, p[1] - y) <= start["radius"]


def advance(charge, health, lit, dt, off=()):
    if lit:
        return min(CAP, charge + REFILL * dt), health
    if "dark_decay" in off:
        return charge, health
    spent = max(0.0, dt - charge)
    # Remove floating-point residues at an exact tick boundary.
    return max(0.0, round(charge - dt, 12)), max(0.0, round(health - spent, 12))


def finish(events, off=()):
    if not set(("gate1", "gate2")) <= set(events):
        return "missed_gate"
    if "pad1" not in events or ("pad2" not in events and "second_plate" not in off):
        return "missed_plate"
    return "escaped"


def faults(scene):
    failures = []
    x, y = scene["uv"]
    r = scene["radius"]
    if not (
        scene["pad1"] + 0.42 < scene["gate1"] - 0.074
        and scene["pad2"] + 0.42 < scene["gate2"] - 0.074
    ):
        failures.append("tread overlaps gate")
    if not (scene["gate1"] + 2.14 < x - r < x + r < scene["pad2"] - 0.42):
        failures.append("light or fixture overlap")
    if not (0 < r < abs(y) and abs(y) + r + 0.42 < 2.155):
        failures.append("bay on centreline or too close to rail")
    if scene["gate2"] + 2.0 >= scene["end"]:
        failures.append("insufficient stopping distance")
    return failures


def loaded_plate(last, count, total, peak, step, impulse, travel_mm, dt):
    """Use a contiguous support interval. Sum all sole shapes for each step."""
    if step != last + 1:
        count, total, peak = 0, 0.0, 0.0
    peak = max(peak, impulse / dt)
    count += 1
    total += impulse
    valid = travel_mm > 1.2 and peak > 25.0 and total >= 0.05 and count * dt >= 0.006
    return (step, count, total, peak), valid


def valid_press(impulse, held_s, travel, advance_m, angle):
    """Evidence is physical. Calling a named high-level tool gives no credit."""
    return (
        impulse >= 0.50
        and held_s >= 0.006
        and travel >= 2.0
        and advance_m >= 0.060
        and angle > 25.0
    )
