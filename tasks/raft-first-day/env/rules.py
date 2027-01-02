"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator. So the rules can be tested in a second, and
they stay the same when the robot or the simulator changes. RULES.md says where each number comes from.
"""

SCALE = 0.6  # one factor for all times of the game on Normal mode, so that a day fits into 8 minutes
TILES = ("purifier", "grill", "bench", "spare")  # the four foundations, by what stands on them

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "attack": (300.0, 300.0 * SCALE, "s", "source: https://gamerempire.net/raft-how-to-stop-shark-attacks/, Normal mode"),
    "bite": (None, 12.0, "s", "own choice: how long the shark needs to bite a foundation through"),
    "thirst": (909.0, 909.0 * SCALE, "s", "source: https://raft.fandom.com/wiki/Thirst?oldid=7825, from 100 to 0 in 15 min 9 s"),
    "hunger": (1111.0, 1111.0 * SCALE, "s", "source: https://raft.gamepedia.com/Hunger?oldid=8381, from 100 to 0 in 18 min 31 s"),
    "day": (800.0, 800.0 * SCALE, "s", "source: https://steamcommunity.com/app/648800/discussions/0/5673948479042064974, a player measured 13 min 15 s from waking up until one can sleep again"),
    "purify": (30.0, 30.0 * SCALE, "s", "source: https://gamerempire.net/raft-how-to-get-water/"),
    "cook": (50.0, 50.0 * SCALE, "s", "source: https://raft.fandom.com/wiki/Raw_Potato"),
    "cup": ("15 to 50", 18.0, "points of thirst", "source: https://raft.fandom.com/wiki/Cup_of_Fresh_Water?oldid=4697, and own choice within it"),
    "full": (None, 0.7, "cups", "own choice: from here on it counts as a whole cup. With less, the purifier does not start, and a drink gives its share and no point"),
    "salt": (None, 10.0, "points of thirst", "own choice: what a cup of sea water costs. In the game it makes thirst worse"),
    "meal": (15, 50.0, "points of hunger", "own choice: one potato stands for all meals of the day"),
    "nails": (2, 2, "nails", "source: the page on shark attacks"),
    "edge": (None, 0.20, "m", "own choice: a robot whose middle is closer to open water falls in"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "shark": "the shark bites a foundation without armor through, and everything on it is lost. Off: it comes and bites, and nothing breaks",
    "thirst": "the castaway gets thirsty and dies of it. Off: the thirst stays as it is",
    "nails": "a foundation is armored when its plate is nailed down. Off: the plate alone is enough",
}
START = {"bites": TILES, "thirst": 30.0, "hunger": 50.0}


class Game:
    """What a plan may read: `thirst` and `hunger` from 100 to 0, `seconds`, `score`, `lost`, `armoured`, `bitten`, `sunk`, `potato`, `cups`, and daylight().
    The trial adds `water`, `shark`, and `barrel`, the place of the barrel in the drawing."""

    def __init__(self, off=(), start=START):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.seconds, self.score = 0.0, 0.0
        self.over = self.completed = self.timed_out = False
        self.thirst, self.hunger = start["thirst"], start["hunger"]
        self.bites = tuple(start["bites"])  # the order in which the shark likes the foundations. No plan reads it
        self.lost, self.armoured = set(), set()
        self.bitten, self.bite_at, self.attack_at = None, None, self.number["attack"]  # the foundation under attack, since when, and when the next attack begins
        self.laid, self.nailed = {}, {}  # the plate that lies on each foundation, and the nails that hold each plate
        self.cups, self.barrels = 0, 0
        self.potato, self.cooked_s, self.grilling = None, 0.0, False  # None, "raw", "cooked", "eaten", or "lost"
        self.sunk = set()  # the things that lie on the sea bed
        self.events = []

    def tell(self, event, **facts):
        """Every event goes into the trace, with the score after it. A reviewer replays a trial from this."""
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score})

    def daylight(self):
        """The seconds until the sunset."""
        return max(0.0, self.number["day"] - self.seconds)

    def prey(self):
        """The foundation that the shark takes next: the first one it likes that is there and has no armor."""
        return next((tile for tile in self.bites if tile not in self.lost | self.armoured), None)

    def _point(self, event, **facts):
        self.score += 1
        self.tell(event, **facts)

    def _end(self, event, **facts):
        self.over = True
        self.tell(event, **facts)

    def _armour(self):
        """Looks for a foundation whose plate is fastened now. Armor stays for good."""
        for tile, plate in self.laid.items():
            if tile not in self.lost | self.armoured and ("nails" in self.off or len(self.nailed.get(plate, ())) >= self.number["nails"]):
                self.armoured.add(tile)
                self._point("foundation armored", tile=tile)
                if self.bitten == tile:
                    self.bitten = None
                    self.tell("shark gives up", tile=tile)

    def _lose(self, tile):
        """A foundation is bitten through, and what is built on it goes down with it."""
        self.lost.add(tile)
        self.laid.pop(tile, None)
        if tile == "grill":
            self.grilling = False
            if self.potato in ("raw", "cooked"):
                self.potato = "lost"
        self.tell("foundation lost", tile=tile)

    def happen(self, event, **facts):
        """The detectors call this."""
        if self.over:
            return
        self.tell(event, **facts)
        if event == "plate laid":
            self.laid[facts["tile"]] = facts["plate"]
        elif event == "plate moved" and facts["tile"] not in self.armoured:  # its nails have come out of the wood
            self.laid.pop(facts["tile"], None)
            self.nailed.pop(facts["plate"], None)
        elif event == "nail in" and facts["plate"] in self.laid.values():  # a nail that is driven in on the bench holds nothing
            self.nailed.setdefault(facts["plate"], set()).add(facts["nail"])
        elif event == "drink" and facts["water"] == "salt":
            self.thirst -= self.number["salt"] * facts["amount"]
        elif event == "drink":
            whole = facts["amount"] >= self.number["full"]
            self.thirst = min(100.0, self.thirst + self.number["cup"] * (1 if whole else facts["amount"]))
            if whole:
                self.cups += 1
                self._point("cup drunk", cup=self.cups)
        elif event == "barrel in" and not self.barrels:
            self.barrels, self.potato = 1, "raw"
            self._point("barrel opened", holds="potato")
        elif event == "potato on grill":
            self.grilling = True
        elif event == "potato off grill":
            self.grilling = False
        elif event == "potato on dish" and self.potato == "cooked":
            self.potato = "eaten"
            self.hunger = min(100.0, self.hunger + self.number["meal"])
            self._point("meal eaten")
        elif event == "sank":
            self.sunk.add(facts["thing"])
        elif event == "overboard":
            self._end("robot fell in", why=f"its middle was less than {self.number['edge']} m from open water")
            return
        self._armour()

    def tick(self, dt):
        """Call once per step."""
        if self.over:
            return
        self.seconds += dt
        if self.grilling and self.potato == "raw":
            self.cooked_s += dt
            if self.cooked_s >= self.number["cook"]:
                self.potato = "cooked"
                self._point("potato cooked")
        if self.bitten and self.seconds >= self.bite_at + self.number["bite"]:
            tile, self.bitten = self.bitten, None
            self.tell("shark gives up", tile=tile) if "shark" in self.off else self._lose(tile)
        elif self.seconds >= self.attack_at:
            self.attack_at += self.number["attack"]
            self.bitten, self.bite_at = self.prey(), self.seconds
            self.tell("shark bites", tile=self.bitten) if self.bitten else self.tell("shark finds only armor")
        if "thirst" not in self.off:
            self.thirst -= 100.0 * dt / self.number["thirst"]
        self.hunger -= 100.0 * dt / self.number["hunger"]
        if self.daylight() == 0.0 and min(self.thirst, self.hunger) > 0:
            self.completed = True
            self.score += 1
            self._end("sunset", why="the castaway has lived through the first day")
        elif self.thirst <= 0:
            self._end("died of thirst", why="no fresh water in time")
        elif self.hunger <= 0:
            self._end("died of hunger", why="no meal in time")
