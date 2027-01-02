"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator. So the rules can be tested in a second, and
they stay the same when the robot or the simulator changes. RULES.md says where each number comes from.
"""

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "block_points": (500, 500, "points", "source: wiki, Old Wood, and materials.xml of V3.5.0, Mwood_shapes"),
    "repair_points": (400, 400, "points per blow", "source: items.xml of V3.5.0, Repair_amount of the claw hammer"),
    "wood_per_block": (3, 1, "wood in the game, panels here", "source: blocks.xml of V3.5.0, RepairItems. Own choice here: one panel of three planks stands for the wood of one block"),
    "moon_seconds": (600.0, 410.0, "s", "source: wiki, Blood Moon Horde and Server, 18:00 to 22:00 at 150 s per hour. Measured here: between the slowest win, 367 s, and the fastest loss, 452 s, of whole evenings on seeds 100 to 115 and 200 to 215"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "blood_moon": "the level ends when the horde arrives",
    "repair_needs_wood": "a blow repairs nothing unless a panel stands on the ledge of this block, and a block is whole only with its panel driven home",
}


class Game:
    def __init__(self, missing, off=(), moon_seconds=None):  # moon_seconds 0 is an evening without an end
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        if moon_seconds is not None:
            self.number["moon_seconds"] = moon_seconds
        self.missing = list(missing)  # points that each block lacks
        self.start = sum(self.missing)
        self.wood = []  # the panels that stand on the robot
        self.laid = {}  # block: the panel that stands on its ledge
        self.home = set()  # the blocks whose panel is driven home
        self.seconds, self.score = 0.0, 0.0  # the score is the points repaired
        self.over = self.completed = self.timed_out = False
        self.events = []

    def tell(self, event, **facts):
        """Every event goes into the trace, with the score after it. A reviewer replays a trial from this."""
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score})

    def whole(self, block):
        """A block is whole when it has its points, and its panel is part of the wall."""
        return self.missing[block] == 0 and (block in self.home or "repair_needs_wood" in self.off)

    def done(self):
        """The benchmark score: whole blocks out of 100."""
        return 100 * sum(self.whole(k) for k in range(len(self.missing))) / len(self.missing)

    def happen(self, event, **facts):
        """The detectors call this."""
        if self.over:
            return
        if event == "loaded":  # a panel has come to rest on the robot
            if facts["panel"] not in self.wood:
                self.wood.append(facts["panel"])
        elif event == "left_the_robot":  # a panel is no longer in its place on the robot: the hand took it, or it fell
            if facts["panel"] in self.wood:
                self.wood.remove(facts["panel"])
        elif event == "laid":  # a panel has come to rest on the ledge of a block
            self.laid[facts["block"]] = facts["panel"]
        elif event == "fell_out":  # and it has left the ledge again
            self.laid.pop(facts["block"], None)
            self.home.discard(facts["block"])
        elif event == "driven_home":  # the panel on the ledge of a block lies flat against the wall, under the clips
            self.home.add(facts["block"])
        elif event == "came_loose":
            self.home.discard(facts["block"])
        elif event == "blow":  # the head of the hammer has struck the panel on a ledge, or the bare ledge
            block = facts["block"]
            if self.missing[block] == 0:
                event = "struck_full_block"
            elif block not in self.laid and "repair_needs_wood" not in self.off:
                event = "struck_without_wood"
            else:
                gain = min(self.number["repair_points"], self.missing[block])
                self.missing[block] -= gain
                self.score += gain
                event = "repaired"
                facts["left"] = self.missing[block]
        self.tell(event, **facts)
        if all(self.whole(k) for k in range(len(self.missing))):
            self.over = self.completed = True
            self.tell("wall_whole")

    def tick(self, dt):
        """Call once per step."""
        if self.over:
            return
        self.seconds += dt
        end = self.number["moon_seconds"]
        if end and self.seconds >= end and "blood_moon" not in self.off:
            self.over = self.timed_out = True
            self.tell("horde_arrived", why="the Blood Moon horde came before the wall was whole")
