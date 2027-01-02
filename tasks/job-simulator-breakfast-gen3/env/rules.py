"""The rules of the Classic Breakfast order. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator. So the rules can be tested in a second, and
they stay the same when the robot or the simulator changes. RULES.md says where each number comes from.

Events that the detectors send, with their facts:
    "ticket pulled"
    "dial on", "dial off"
    "on grill" / "off grill"    item="bacon" or "egg"
    "egg hit"                   speed=m/s, at=(x, y, z)
    "on plate" / "off plate"    item="bacon" or "egg"
    "bell pressed"

When a rule makes a thing appear or vanish, it goes into `changes`, and the trial does it in the scene:
the whole egg becomes a fried egg, the bell comes up or goes down, the food leaves when it is served.
"""

# Every time of the game is multiplied by one factor, lambda = T_r / T_g: the winning plan with the robot,
# over the same plan in the recording. `python -m env.time_factor` measures it. The Kinova Gen3 with the Allegro Hand needs
# 60.1 s from the ticket to the bell, the player 54.5 s, so the factor is 1.10. (The Franka Panda of the
# first task folder needs 52.0 s, and uses 1.)
TIME_FACTOR = 1.1

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "time_factor": (1.0, TIME_FACTOR, "x",
                    "measured: 60.1 s with the robot (plan win, build seeds 20-35) over 54.5 s in the JD Quad video "
                    "(ticket 0:35.5 to bell 1:36.5, less 6.5 s of looking around at 0:43.5)"),
    "bacon_cooked": (2.0, 2.0 * TIME_FACTOR, "s on the hot grill",
                     "measured: JD Quad video, 1:02.1 to 1:06.5. About 2 s of contact, plus or minus 1 s, because the player lifted it several times"),
    "bacon_burnt": (3.5, 3.5 * TIME_FACTOR, "s on the hot grill",
                    "measured: same video, black and burning at 1:10.6 after about 3.5 s of contact, plus or minus 1 s"),
    "egg_cooked": (2.5, 2.5 * TIME_FACTOR, "s on the hot grill",
                   "measured: same video, on the grill 1:25.0 to 1:26.5 and from 1:29.5. Its row turns green at about 1:30.5"),
    "egg_burnt": (None, 8.0 * TIME_FACTOR, "s on the hot grill",
                  "not found. The egg is still golden after 6.5 s of contact (1:34.5). Own choice: 8 s"),
    "crack_speed": (None, 1.0, "m/s",
                    "not found. The video shows a drop onto the grill (1:24.5). Own choice: a fall of about 5 cm cracks it, setting it down does not"),
    "time_limit": (None, 180.0, "s",
                   "own choice, the game has no clock: about 3 times the slowest win (56.1 s) on build seeds 20-35. "
                   "The shortcut is never served, with or without it"),
}
ORDER = ("bacon", "egg")  # measured: one strip and one egg, two rows on the board (video 0:43.5, 1:06.5)

# rules that can be switched off, each with one line on what it does
RULES = {
    "cooked_first": "the bell comes up only when the bacon and the egg on the plate are cooked (or burnt)",
    "time_limit": "the trial ends when our own time limit is up. The game has no clock",
}
STEPS = ("ticket", "grill on", "bacon cooked", "egg cooked")  # the rows of the board, in its order


class Game:
    def __init__(self, off=()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.seconds = 0.0
        self.over = self.completed = self.timed_out = False
        self.events, self.changes = [], []
        self.started = self.grill_hot = self.bell = False
        self.cracked = False
        self.heat = {item: 0.0 for item in ORDER}
        self.on_grill, self.on_plate = set(), set()
        self.done = []  # steps of the board that are green, in the order they turned green

    @property
    def score(self):
        """The score of the game: rows of the board that are green, 0 to 4."""
        return len(self.done)

    def doneness(self, item):
        if item == "egg" and not self.cracked:
            return "whole"
        heat = self.heat[item]
        if heat >= self.number[f"{item}_burnt"]:
            return "burnt"
        return "cooked" if heat >= self.number[f"{item}_cooked"] else "raw"

    def tell(self, event, **facts):
        """Every event goes into the trace, with the score after it. A reviewer replays a trial from this."""
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score})

    def happen(self, event, **facts):
        """The detectors call this."""
        if self.over:
            return
        item = facts.get("item")
        if event == "ticket pulled":
            self.started = True
        elif event == "dial on":
            self.grill_hot = True
        elif event == "dial off":
            self.grill_hot = False
        elif event == "on grill":
            self.on_grill.add(item)
        elif event == "off grill":
            self.on_grill.discard(item)
        elif event == "on plate":
            self.on_plate.add(item)
        elif event == "off plate":
            self.on_plate.discard(item)
        self.tell(event, **facts)
        if event == "egg hit" and not self.cracked and facts["speed"] >= self.number["crack_speed"]:
            self.cracked = True
            self.changes.append({"do": "crack", "at": facts.get("at")})
            self.tell("egg cracked")
        if event == "bell pressed" and self.bell:
            self.changes.append({"do": "serve"})
            self.over = self.completed = True
            self.tell("served")
            return
        self.update()

    def update(self):
        """The board and the bell follow the state. Called after every event and every tick."""
        if self.started:
            for step, yes in (("ticket", True), ("grill on", self.grill_hot),
                              ("bacon cooked", self.doneness("bacon") in ("cooked", "burnt")),
                              ("egg cooked", self.doneness("egg") in ("cooked", "burnt"))):
                if yes and step not in self.done:
                    self.done.append(step)
                    self.tell("board", step=step)
        ready = "cooked_first" in self.off or all(self.doneness(i) in ("cooked", "burnt") for i in ORDER)
        bell = self.started and set(ORDER) <= self.on_plate and ready
        if bell != self.bell:
            self.bell = bell
            self.changes.append({"do": "bell up" if bell else "bell down"})
            self.tell("bell up" if bell else "bell down")

    def tick(self, dt):
        """Call once per step. Food on the hot grill cooks, and later burns."""
        if self.over:
            return
        self.seconds += dt
        if self.grill_hot:
            for item in self.on_grill:
                if item == "egg" and not self.cracked:
                    continue  # own choice: a whole egg does not cook, see RULES.md
                before = self.doneness(item)
                self.heat[item] += dt
                after = self.doneness(item)
                if after != before:
                    self.tell(after, item=item)
        self.update()
        if "time_limit" not in self.off and self.seconds + 1e-6 >= self.number["time_limit"]:
            self.over = self.timed_out = True
            self.tell("time is up", clock="ours, the game has none")
