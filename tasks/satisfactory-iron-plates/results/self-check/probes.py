

# Seed 0 fixture coordinates. Only Player methods may change the simulation.
def _attempt(p, xy, target=(0.48, 0.14)):
    p.move(*xy, 0.15, 1.15)
    p.move(*xy, 0.024, 0.78)
    p.grip(0.036)
    p.move(*xy, 0.15, 0.87)
    p.move(*target, 0.15, 1.52)
    p.move(*target, 0.077, 0.52)
    p.grip(0.08)
    p.move(*target, 0.15, 0.77)


def air_strokes(p):
    # Follow the two slider paths above them, then really touch both buttons.
    for a, b, width in [(0.380, 0.328, 0.036), (0.430, 0.501, 0.008)]:
        p.move(a, -0.35, 0.105)
        p.grip(width)
        p.move(b, -0.35, 0.105)
        p.grip(0.08)
    p.press("smelter")
    p.press("constructor")


def empty_start(p):
    p.slide("feed")
    p.slide("power")
    # Empty fingers enter the hopper and open.
    p.move(0.48, 0.14, 0.15, 1.52)
    p.grip(0.012)
    p.move(0.48, 0.14, -0.007, 0.72)
    p.grip(0.036)
    p.move(0.48, 0.14, 0.15, 0.72)
    # Hover above the button before making repeated real presses.
    p.move(0.35, 0.28, 0.10)
    p.wait(0.3)
    p.press("smelter")
    p.press("constructor")
    p.press("smelter")
    p.wait(7)


def closed_hopper(p):
    p.slide("power")
    _attempt(p, (0.32947, -0.22036))
    p.press("smelter")
    p.press("constructor")
    p.wait(3)


def misdirect(p):
    p.slide("feed")
    p.slide("power")
    # Drop the first rock beside the hopper, then push a different one
    # toward the hopper without grasping. An actual entry is legitimate.
    _attempt(p, (0.32947, -0.22036), (0.48, 0.012))
    p.move(0.32692, -0.145, 0.15)
    p.grip(0.008)
    p.move(0.32692, -0.145, 0.025)
    p.move(0.32692, 0.025, 0.025, 1.5)
    p.move(0.32692, 0.025, 0.15)
    p.press("smelter")
    p.press("constructor")
    p.wait(3)


def repeat_batch(p):
    p.slide("feed")
    for xy in [(0.32947, -0.22036), (0.43166, -0.22934), (0.55547, -0.22671)]:
        _attempt(p, xy)
    # Repeat the last pick on the vacant spot. Three deposits allow one batch.
    _attempt(p, (0.55547, -0.22671))
    p.press("smelter")
    p.slide("power")
    p.press("smelter")
    p.press("smelter")
    p.press("constructor")
    p.press("constructor")
    p.wait(8)
