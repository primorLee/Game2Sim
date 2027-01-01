"""A full streak challenge. This module has no simulator dependencies."""

from dataclasses import dataclass
from random import Random

NUMBERS = {
    "chain_hands": (1, 1, "hand", "source, Virtual Grip and PSVR review"),
    "paired_hands": (2, 2, "hands", "source, same reviews"),
    "slot": (None, 2.4, "s", "own choice, G1 movement and recovery"),
    "tap": (None, 0.04, "s", "own choice, reject transients"),
    "hold": (None, 0.25, "s", "own choice, simultaneous contact"),
    "clearance": (None, 1.21, "m", "own choice, midway between head heights"),
    "travel": (None, 0.005, "m", "own choice, visible switch travel"),
}
RULES = {
    "same_hand": "First hand owns a one-handed section.",
    "head_gate": "The head must clear the overhead light curtain.",
}
SLOT = NUMBERS["slot"][1]


@dataclass(frozen=True)
class Cue:
    kind: str
    pad: str


def sequence(seed):
    rng = Random(seed)
    a, b = rng.sample(["left", "right"], 2)
    warmup = [Cue("tap", a), Cue("tap", b), Cue("hold", "both")]
    rng.shuffle(warmup)
    return warmup + [
        Cue("duck", "gate"),
        Cue("tap", b),
        Cue("hold", "both"),
        Cue("chain", a),
        Cue("chain", "center"),
    ]


class Game:
    def __init__(self, seed, off=()):
        self.off = set(off)
        if self.off - RULES.keys():
            raise ValueError("unknown rule")
        self.cues = sequence(seed)
        self.seconds = self.score = 0
        self.owner = None
        self.events = []
        self.over = self.completed = self.timed_out = False
        self.index = 0

    def tell(self, event, **facts):
        self.events.append(
            dict(t=round(self.seconds, 4), event=event, score=self.score, **facts)
        )

    def tick(self, dt):
        if not self.over:
            self.seconds += dt

    def happen(self, event, **facts):
        if self.over:
            return
        cue = self.cues[self.index]
        hand = facts.get("hand")
        if event == "contact" and facts["pad"] == cue.pad:
            if cue.kind == "chain":
                if hand not in ("left", "right"):
                    event = "wrong_hand"
                elif self.owner and hand != self.owner and "same_hand" not in self.off:
                    event = "hand_switch"
                else:
                    self.owner = hand
            elif hand != cue.pad or cue.kind == "duck":
                event = "wrong_hand"
        elif event == "clear" and cue.kind == "duck":
            pass
        elif event == "head_hit" and cue.kind == "duck" and "head_gate" in self.off:
            event = "gate_disabled"
        elif event not in ("fall", "head_hit", "miss", "timeout"):
            raise ValueError("event does not match current cue")
        if event in (
            "fall",
            "miss",
            "hand_switch",
            "wrong_hand",
            "head_hit",
            "timeout",
        ):
            self.over = True
            self.timed_out = event == "timeout"
            self.tell(event, cue=cue.kind, **facts)
            return
        if cue.kind != "duck":
            self.score += 1
        self.tell(event, cue=cue.kind, **facts)
        self.index += 1
        if self.index == len(self.cues):
            self.completed = self.over = True
            self.tell("full_streak")
