"""The rules of the puzzle. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator. Whether two lenses see each other is a question that
the caller answers with a function `sees(a, b)`, which env/trial.py answers with mujoco.mj_ray and the tests answer
with a table. RULES.md says where each rule and number comes from.

The level: a red emitter, two red receivers, a gate that is open while both receivers are lit, and a sigil behind
the gate. The robot links a connector by pressing the link button on its head while it stands on the floor. The
connector takes its beam from the nearest lit emitter or connector that it sees, and it sends the beam on to every
receiver of the same colour that it sees. Links are checked again all the time: a link that a stone, or a lifted
connector, breaks is gone, and so is everything that hung on it.
"""

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "round_s": (None, 300.0, "s", "own choice: the game has no time limit. Longer than the winning plan needs (about 190 s), see NOTES.md"),
    "gate_after_s": (None, 0.5, "s", "own choice: both receivers lit this long open the gate"),
    "sigil_lift_m": (None, 0.03, "m", "own choice: the sigil counts as taken when the hand holds it this high over its plinth"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "beams_blocked": "a beam does not pass stone: a link needs a clear line of sight between the two lenses. Off: beams pass through stone",
    "colors_match": "a receiver is lit only by a beam of its own colour. Off: any colour lights it",
    "purple_drops_items": "a purple barrier makes the robot drop what it carries. Off: it carries a connector through",
    "gate_needs_receivers": "the gate opens only while every receiver is lit. Off: it is open from the start",
    "round_clock": "the round ends after round_s, own choice",
}
SCORED = ("connector_lit", "receiver_lit", "gate_opened", "sigil_taken")   # each scores one point, the first time for each thing
MAX_POINTS = 6   # two connectors, two receivers, the gate, the sigil


class Game:
    def __init__(self, emitters, receivers, connectors, off=()):
        """emitters and receivers: {name: colour}. connectors: a list of names."""
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.emitters = dict(emitters)
        self.receivers = dict(receivers)
        self.connectors = list(connectors)
        self.seconds, self.score = 0.0, 0
        self.over = self.completed = self.timed_out = False
        self.events = []
        self.reason = ""
        self.source = {}                 # connector: where its beam comes from
        self.feeds = {}                  # receiver: the connector that lights it
        self.standing = set(self.connectors)   # connectors that stand on the floor, not held
        self.holding = set()
        self.scored = set()
        self.gate_open = "gate_needs_receivers" in self.off
        self._both_lit_s = 0.0
        self.sigil_taken = False

    # --- the trace ---
    def tell(self, event, **facts):
        """Every event goes into the trace, with the score after it. A reviewer replays a trial from this."""
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score})

    def end(self, event, completed=False, timed_out=False, **facts):
        self.completed, self.timed_out, self.over = completed, timed_out, True
        self.reason = event
        self.tell(event, **facts)

    def _point(self, key, event, **facts):
        if key not in self.scored:
            self.scored.add(key)
            self.score += 1
        self.tell(event, **facts)

    # --- what the beam is ---
    def colour(self, name):
        """The colour of the beam at an emitter or connector, or None if it is dark."""
        seen = set()
        while name in self.source:
            if name in seen:
                return None
            seen.add(name)
            name = self.source[name]
        return self.emitters.get(name)

    def lit(self, name):
        if name in self.receivers:
            return name in self.feeds
        return self.colour(name) is not None

    def clear(self, sees, a, b):
        """Line of sight, as the rule `beams_blocked` says. With it off, every beam passes."""
        if sees(a, b):
            return True
        return "beams_blocked" in self.off

    # --- what the detectors report ---
    def happen(self, event, sees=None, distance=None, **facts):
        """sees(a, b): whether the lenses a and b see each other. distance(a, b): metres between them."""
        if self.over:
            return
        c = facts.get("connector")
        if event == "picked_up":
            self.holding.add(c)
            self.standing.discard(c)
            self.tell(event, **facts)
            self._drop_links(c, "the connector was lifted")
            return
        if event in ("set_down", "dropped"):
            self.holding.discard(c)
            if event == "set_down":
                self.standing.add(c)
            self.tell(event, **facts)
            return
        if event == "returned_by_barrier":
            self.holding.discard(c)
            self.standing.add(c)
            self._drop_links(c, "the purple barrier sent the connector back")
            self.tell(event, **facts)
            return
        if event == "crossed_barrier":
            if "purple_drops_items" in self.off:
                self.tell("carried_through_barrier", rule_off="purple_drops_items", **facts)
            else:
                self.tell("barrier_drops", **facts)
            return
        if event == "pressed":
            self.tell(event, **facts)
            self._link(c, sees, distance)
            return
        if event == "sigil_lifted":
            self.tell(event, **facts)
            if not self.gate_open and "gate_needs_receivers" not in self.off:
                self.tell("sigil_behind_shut_gate", why="the sigil was lifted while the gate was shut, which does not count")
                return
            if not self.sigil_taken:
                self.sigil_taken = True
                self._point("sigil", "sigil_taken")
                self.end("puzzle_solved", completed=True)
            return
        self.tell(event, **facts)

    def _link(self, c, sees, distance):
        if c not in self.standing:
            self.tell("link_failed", connector=c, why="a connector links only while it stands on the floor")
            return
        if c not in self.source:
            sources = [s for s in [*self.emitters, *self.connectors] if s != c and self.lit(s) and self._not_downstream(s, c)]
            visible = [s for s in sources if self.clear(sees, s, c)]
            if not visible:
                self.tell("link_failed", connector=c, why="no lit emitter or connector in sight")
                return
            s = min(visible, key=lambda s: distance(s, c))
            self.source[c] = s
            if not sees(s, c):
                self.tell("beam_through_stone", rule_off="beams_blocked", source=s, target=c)
            self.tell("linked", source=s, target=c)
            self._point(("connector", c), "connector_lit", connector=c, colour=self.colour(c))
        for r, want in self.receivers.items():
            if r in self.feeds or not self.clear(sees, c, r):
                continue
            if self.colour(c) != want and "colors_match" not in self.off:
                self.tell("colour_mismatch", source=c, target=r, beam=self.colour(c), receiver=want)
                continue
            self.feeds[r] = c
            if not sees(c, r):
                self.tell("beam_through_stone", rule_off="beams_blocked", source=c, target=r)
            self.tell("linked", source=c, target=r)
            self._point(("receiver", r), "receiver_lit", receiver=r)

    def _not_downstream(self, s, c):
        """s does not take its beam from c, so that linking c to s makes no loop."""
        seen = set()
        while s in self.source and s not in seen:
            seen.add(s)
            s = self.source[s]
            if s == c:
                return False
        return True

    def _drop_links(self, c, why):
        """A connector that is lifted loses its links, and so does everything downstream of it."""
        gone = [c] if c in self.source or c in self.feeds.values() else []
        changed = True
        while changed:
            changed = False
            for k, s in list(self.source.items()):
                if s in gone and k not in gone:
                    gone.append(k)
                    changed = True
        for k in gone:
            if k in self.source:
                del self.source[k]
                self.tell("unlinked", connector=k, why=why)
        for r, k in list(self.feeds.items()):
            if k in gone:
                del self.feeds[r]
                self.tell("receiver_dark", receiver=r)

    def check_links(self, sees):
        """Call now and then: a link whose line of sight is broken now is gone."""
        if self.over:
            return
        for k, s in list(self.source.items()):
            if k in self.source and not self.clear(sees, s, k):
                self._drop_links(k, f"the beam from {s} is blocked")
        for r, k in list(self.feeds.items()):
            if not self.clear(sees, k, r):
                del self.feeds[r]
                self.tell("receiver_dark", receiver=r)

    def tick(self, dt):
        """Call once per step, after the events of the step."""
        if self.over:
            return
        self.seconds += dt
        all_lit = all(r in self.feeds for r in self.receivers)
        if "gate_needs_receivers" not in self.off:
            self._both_lit_s = self._both_lit_s + dt if all_lit else 0.0
            if not self.gate_open and self._both_lit_s >= self.number["gate_after_s"] - 1e-9:
                self.gate_open = True
                self._point("gate", "gate_opened")
            elif self.gate_open and not all_lit:
                self.gate_open = False
                self.tell("gate_closed")
        if self.seconds >= self.number["round_s"] - 1e-9 and "round_clock" not in self.off:
            self.end("own_time_limit", timed_out=True, why="the round ended after round_s, an own clock (the game has none)")
