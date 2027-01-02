"""All plans share transfer and press. These privileged scripted baselines know cup colours."""

from env.layout import RECIPE


def assignments(plan, L):
    if plan not in ("win", "lose", "wrong_color", "shortcut"):
        raise ValueError(plan)
    target = RECIPE[L["request"]]
    if plan == "wrong_color":
        target = RECIPE["wood" if L["request"] == "ore" else "ore"]
    available = list(range(6))
    picked = []
    for hue in target:
        i = next(j for j in available if L["colors"][j] == hue)
        picked.append(i)
        available.remove(i)
    if plan == "shortcut":
        return [(picked[0], 0), (picked[1], 1), (picked[0], 2), (picked[1], 3)]
    slots = (0, 2, 1, 3) if plan == "lose" else (0, 1, 2, 3)
    return list(zip(picked, slots))


def execute(name, robot):
    robot.open_lid()
    robot.select(robot.layout["request"])
    for cup, slot in assignments(name, robot.layout):
        robot.transfer(cup, slot)
    robot.press()
    robot.wait_for_end()


def win(robot):
    execute("win", robot)


def lose(robot):
    execute("lose", robot)


def nothing(tools):
    tools.wait(180)


def shortcut(robot):
    execute("shortcut", robot)


def wrong_color(robot):
    execute("wrong_color", robot)


def rgb(tools):
    """Single-frame example for the calibrated overhead camera, independent of the seed."""
    import numpy as np

    from env.layout import SOURCES

    obs = tools.observe()
    tools.open_lid()
    tools.select(obs["request"])
    im = obs["rgb"].astype(float)
    # Project each nominal rack centre to a small ROI at the lid surface.
    scale = 180 / np.tan(np.deg2rad(18)) / (0.84 - 0.053)
    candidates = []
    for x, y in SOURCES:
        v = round(179.5 + (x - 0.319) * scale)
        u = round(319.5 + y * scale)
        r, g, b = im[v - 18 : v + 19, u - 18 : u + 19].transpose(2, 0, 1)
        # Lids are brightly lit, with red and green both near clipping on
        # yellow. Exclude darker side walls, then fit the square lid footprint.
        red = (r > 110) & (r > 2 * g) & (r > 2 * b)
        yellow = (r > 195) & (g > 185) & (g > 2 * b)
        blue = (b > 178) & (b > 1.28 * g) & (b > 1.55 * r)
        color, mask = max(
            zip("RYB", (red, yellow, blue)), key=lambda item: item[1].sum()
        )
        if mask.sum() < 40:
            return
        window = np.lib.stride_tricks.sliding_window_view(mask, (24, 24))
        votes = window.sum(axis=(-2, -1))
        rows, cols = np.nonzero(votes >= votes.max() * 0.98)
        cx = 0.319 + (v - 18 + rows.mean() + 11.5 - 179.5) / scale
        cy = (u - 18 + cols.mean() + 11.5 - 319.5) / scale
        candidates.append((color, cx, cy))
    for slot, hue in enumerate(obs["recipe"], start=1):
        cup = next((c for c in candidates if c[0] == hue), None)
        if cup is None:
            return
        tools.pick_place(*cup[1:], slot)
        candidates.remove(cup)
    tools.press()
