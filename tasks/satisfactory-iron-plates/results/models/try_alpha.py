class Station:
    """Expose the same measured-pose transfer skill for both independent players."""

    def __init__(self, player):
        self.transfer = player._robot.transfer
        self.press = player.press
        self.slide = player.slide
        self.wait = player.wait


def alpha(arm):
    arm.slide("power")
    arm.slide("feed")
    for i in range(6):
        arm.transfer(i)

    arm.press("smelter")
    # Finish all six ingots before enabling the second 4 MW load.
    arm.wait(14)
    arm.press("constructor")
    arm.wait(14)


def try_alpha(player):
    alpha(Station(player))
