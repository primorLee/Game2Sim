"""The camera-and-tools interface for policies without simulator state."""


class Player:
    def __init__(self, robot):
        self._robot = robot

    def observe(self, view="sensor"):
        image = self._robot.rgb(view)
        game = self._robot.game
        return {
            "rgb": image,
            "grid_mw": game.capacity,
            "limit_s": game.deadline_seconds,
            "smelter": game.smelter,
            "constructor": game.constructor,
            "plates": game.plates,
            "ingots": game.ingots,
            "fault": game.expired or game.tripped,
            "time_s": game.time,
            "done": self._robot.done,
        }

    def move(self, x, y, z, seconds=1.0):
        self._robot.action = "move"
        self._robot.move((x, y, z), seconds)

    def grip(self, width):
        self._robot.action = "grip"
        self._robot.grip(width)

    def slide(self, name):
        self._robot.slide(name)

    def press(self, name):
        self._robot.press(name)

    def wait(self, seconds):
        self._robot.action = "wait"
        self._robot.wait(seconds)
