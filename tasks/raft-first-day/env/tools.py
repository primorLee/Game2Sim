"""How a model plays the castaway's robot. It gets pictures and the numbers that the game shows, and it acts through tools.

    def my_model(me):
        return play(me, decide)

`decide` gets an observation and returns the name of a tool and its arguments, such as ("pour", {"into": "purifier"}).
It is asked again when the tool is done, or when the shark bites a foundation. The day stands still while it thinks.
"""

from env.rules import TILES

TOOLS = {
    "take_cup": "Takes the cup, wherever it is",
    "scoop": "Fills the cup in the sea. The cup has to be in the hand",
    "pour": "Pours the cup out. into: purifier, canteen. The castaway drinks what is in the canteen, and sea water makes the thirst worse",
    "set_cup": "Puts the cup under the spout of the purifier. Clean water runs only into a cup that stands there",
    "take_plate": "Takes an armor plate from the bench. number: 1, 2",
    "lay_plate": "Lays the plate in the hand on the edge of a foundation. foundation: " + ", ".join(TILES),
    "take_hammer": "Takes the hammer from the bench",
    "nail": "Drives in both nails of the plate on a foundation. foundation: " + ", ".join(TILES),
    "put_hammer": "Puts the hammer back on the bench",
    "take_hook": "Takes the long hook",
    "catch_barrel": "Waits for the next barrel and pulls it to the raft. The hook has to be in the hand",
    "put_hook": "Puts the hook back",
    "take_potato": "Takes the potato, wherever it is",
    "grill_potato": "Puts the potato on the grill",
    "serve_potato": "Puts the potato on the dish. The castaway eats it if it is cooked",
    "let_go": "Opens the hand where it is",
    "leave": "Drives off a foundation. foundation: " + ", ".join(TILES),
    "wait": "Stands still. seconds: how long",
}


class Observation:
    """What a model knows. All places are in the drawing of env/scene.py, in m. Nobody tells it when the next attack comes, or which foundation the shark takes. The plans know when, and not which."""

    def __init__(self, me, last):
        game, water = me.game, me.game.water
        x, y, heading = me.pose()
        self.screen = {"thirst": round(game.thirst, 1), "hunger": round(game.hunger, 1), "seconds until the sunset": round(game.daylight()), "score": game.score,
                       "the shark bites": game.bitten, "armored": sorted(game.armoured), "lost": sorted(game.lost)}
        self.things = {"cup": {"full": round(water.cup, 2), "water": water.kind if water.cup else None, "under the spout": water.standing}, "purifier works": water.left is not None,
                       "clean water waits": water.tank > 0, "potato": game.potato, "potato is on the grill": game.grilling, "on the sea bed": sorted(game.sunk), "barrel": [round(v, 2) for v in game.barrel]}
        if hasattr(game, "shark"):
            self.things["shark"] = [round(game.shark.x, 2), round(game.shark.y, 2)]
        self.self = {"x": round(x, 2), "y": round(y, 2), "heading": round(heading, 2), "foundation": me.place(), "in the hand": me.holding}
        self.last = last
        self._see = getattr(me, "see", None)

    def picture(self, camera="wrist"):
        """What a camera of the robot sees now, as an array of height, width, and RGB. camera: wrist, base"""
        return self._see(camera)


def _tool(me, name, arguments):
    if name not in TOOLS:
        raise KeyError(name)
    return getattr(me, name)(*arguments.values())


def play(me, decide):
    last = "start"
    while True:
        name, arguments = decide(Observation(me, last))
        bitten = me.game.bitten
        try:
            moves, last = _tool(me, name, arguments), f"{name}: done"
            for _ in moves:
                if me.game.bitten != bitten and me.game.bitten:
                    last = f"{name}: stopped, the shark bites the foundation {me.game.bitten}"
                    break
                yield
        except (KeyError, TypeError, ValueError) as error:
            last = f"{name}: there is no such tool or argument, {error}"
        yield
