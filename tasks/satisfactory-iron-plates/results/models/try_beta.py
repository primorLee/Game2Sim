class Station:
    """Expose the same measured-pose transfer skill for both independent players."""

    def __init__(self, player):
        self.transfer = player._robot.transfer
        self.press = player.press
        self.slide = player.slide
        self.wait = player.wait


def beta(arm):
    arm.slide("power")
    arm.slide("feed")
    arm.press("smelter")
    for i in range(6):
        arm.transfer(i)
        arm.wait(7.6)
    arm.press("constructor")
    arm.wait(12.0)
    arm.wait(12.0)
    arm.wait(12.0)
    arm.wait(12.0)
    arm.wait(12.0)
    arm.wait(12.0)
    arm.wait(12.0)
    arm.wait(12.0)
    arm.wait(12.0)
    arm.wait(12.0)
    arm.wait(12.0)
    arm.wait(12.0)
    arm.wait(12.0)
    arm.wait(12.0)


def try_beta(player):
    beta(Station(player))
