

# Append to policies/plans.py in a disposable Panda copy. All moves use the
# existing controller. Fixed choices below are test vectors for seed 0 or 2.
def lid_wait(team):
    team.sim.open()
    team.sim.hold(40)


def near_miss(team):
    from env.scene import PADS
    s = team.sim
    s.open()
    x = s.slots[0]
    for y, z in [(-.052, .166), (-.052, .125), (.013, .125), (.013, .16)]:
        s.move("A", (x, y, z), .4)
    x, y = PADS["up"]
    for z in (.16, .11, .16):
        s.move("A", (x + .035, y, z), .4)


def repeat_slot(team):
    s = team.sim
    s.open()
    s.bank(0, "up")
    # Nudge the cap back toward neutral so this is a second physical stroke.
    for y, z in [(.063, .166), (.063, .078), (.021, .078), (.021, .159)]:
        s.move("A", (s.slots[0], y, z), .4)
    s.bank(0, "up")


def hold_key(team):
    from env.scene import PADS
    s = team.sim
    s.open()
    for z in (.16, .102, .094):
        s.move("A", (*PADS["up"], z), .4)
    s.hold(4)


def repeat_key(team):
    s = team.sim
    s.open()
    for _ in range(3):
        s.press("up")


def blind_sweep(team):
    s = team.sim
    s.open()
    for i in range(4):
        s.bank(i, "up")
    for direction in ("left", "right", "up", "down"):
        s.press(direction)


def helper_key(team):
    s = team.sim
    s.open()
    s.move("A", (-.162, -.154, .191), .68)
    for _ in range(3):
        s.press("up", "B")


def helper_tab(team):
    # Use seed 2, with the middle service slider in B's reach.
    s = team.sim
    s.open()
    s.move("A", (-.162, -.154, .191), .68)
    for pt in [(.278, -.046, .238), (.02, .06, .17), (.02, .06, .078),
               (.02, -.07, .078)]:
        s.move("B", pt, .65)


def repair_only(team):
    s = team.sim
    s.open()
    for _ in range(3):
        s.hold(12)
        s.service()
    s.recover("lamp")
    s.recover("radio")
