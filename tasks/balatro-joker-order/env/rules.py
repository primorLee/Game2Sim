"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator, so the rules can be tested in a second, and they
stay the same when the robot or the simulator changes. RULES.md says where each rule and number comes from.

One round is the last hand of one blind in Balatro: eight cards, three Jokers that are not in their places yet,
one hand to play, and a number of chips to reach.
"""

from collections import Counter

PLAY_SLOTS, JOKER_SLOTS = 5, 5
RANKS = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
SUITS = ["S", "H", "D", "C"]
CHIPS = {**{r: int(r) for r in RANKS[:9]}, "J": 10, "Q": 10, "K": 10, "A": 11}

# poker hands at level 1: (chips, mult)
HANDS = {
    "straight flush": (100, 8), "four of a kind": (60, 7), "full house": (40, 4), "flush": (35, 4), "straight": (30, 4),
    "three of a kind": (30, 3), "two pair": (20, 2), "pair": (10, 2), "high card": (5, 1),
}
# the Jokers of this part: (what it does to the mult, by how much, which hand the played cards have to contain)
JOKERS = {
    "joker": ("add", 4, None),
    "jolly": ("add", 8, "pair"),
    "zany": ("add", 12, "three of a kind"),
    "duo": ("times", 2, "pair"),
    "trio": ("times", 3, "three of a kind"),
}
ANTES = {1: 300, 2: 800, 3: 2000, 4: 5000}           # chips of the small blind at the lowest stake
BLINDS = {"small": 1.0, "big": 1.5}

# name: (number in the game, number here, unit, where it comes from). The tables above have their sources in RULES.md too
NUMBERS = {
    "hand_size": (8, 8, "cards", "source: see RULES.md"),
    "most_played": (5, 5, "cards", "source: see RULES.md"),
    "joker_slots": (5, 5, "Jokers", "source: see RULES.md"),
    "hands_left": (None, 1, "hands", "own choice: the round starts at the last hand of a blind"),
    "round_s": (None, 600.0, "s", "own choice: the clock of the round. The game has none"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "left_to_right": "Jokers act one after the other, from left to right. Off: every added mult counts before any multiplication, wherever the Jokers stand",
    "hand_only": "only the cards in the hand can be played. Off: a discarded card can be played too",
    "round_clock": "the round ends after round_s",
}


def rank(card):
    return card[:-1]


def suit(card):
    return card[-1]


def evaluate(cards):
    """The best poker hand of up to five cards such as "10H": its name, and the cards of it that score, in the order given."""
    count = Counter(rank(c) for c in cards)
    most = count.most_common()
    n = sorted(RANKS.index(r) for r in count)
    flush = len(cards) == 5 and len({suit(c) for c in cards}) == 1
    straight = len(cards) == 5 and len(n) == 5 and (n[4] - n[0] == 4 or n == [0, 1, 2, 3, 12])
    of = lambda *ranks: [c for c in cards if rank(c) in ranks]
    if straight and flush:
        return "straight flush", list(cards)
    if most[0][1] >= 4:                       # two decks cannot meet here, so five of a kind does not occur
        return "four of a kind", of(most[0][0])
    if len(most) > 1 and most[0][1] == 3 and most[1][1] == 2:
        return "full house", list(cards)
    if flush:
        return "flush", list(cards)
    if straight:
        return "straight", list(cards)
    if most[0][1] == 3:
        return "three of a kind", of(most[0][0])
    pairs = [r for r, k in most if k == 2]
    if len(pairs) == 2:
        return "two pair", of(*pairs)
    if pairs:
        return "pair", of(pairs[0])
    return "high card", of(max(count, key=RANKS.index))


def contains(cards, what):
    """Whether the played cards contain a pair, or three of a kind. Three of a kind contains a pair too."""
    return what is None or max(Counter(rank(c) for c in cards).values()) >= {"pair": 2, "three of a kind": 3}[what]


def score(cards, jokers, left_to_right=True):
    """Plays one hand. Returns (chips, mult, steps), one step for the hand, for each card that scores, and for each Joker that acts."""
    name, scoring = evaluate(cards)
    chips, mult = HANDS[name]
    steps = [("hand_named", {"hand": name, "chips": chips, "mult": mult})]
    for c in scoring:
        chips += CHIPS[rank(c)]
        steps.append(("card_scored", {"card": c, "chips": chips, "mult": mult}))
    acting = [j for j in jokers if contains(cards, JOKERS[j][2])]
    if not left_to_right:
        acting = sorted(acting, key=lambda j: JOKERS[j][0] == "times")       # a stable sort: the added mult first
    for j in acting:
        kind, by, _ = JOKERS[j]
        mult = mult + by if kind == "add" else mult * by
        steps.append(("joker_scored", {"joker": j, "chips": chips, "mult": mult}))
    return chips, mult, steps


class Game:
    def __init__(self, hand, jokers, discarded, blind, off=()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.number["goal"] = blind
        self.hand, self.jokers, self.discarded = list(hand), list(jokers), list(discarded)
        self.play = [None] * PLAY_SLOTS           # the card in each place, from the left
        self.row = [None] * JOKER_SLOTS           # the Joker in each slot, from the left
        self.hands_left = self.number["hands_left"]
        self.seconds, self.score, self.chips, self.mult = 0.0, 0, 0, 0
        self.hand_name = ""
        self.over = self.completed = self.timed_out = False
        self.events = []
        self.reason = ""

    # --- the trace ---
    def tell(self, event, **facts):
        """Every event goes into the trace, with the score after it. A reviewer replays a trial from this."""
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score})

    def end(self, event, completed=False, timed_out=False, **facts):
        self.completed, self.timed_out, self.over = completed, timed_out, True
        self.reason = event
        self.tell(event, **facts)

    # --- what the detectors report ---
    def happen(self, event, **facts):
        if self.over:
            return
        if event == "lies_in_slot":
            self._laid(facts["item"], facts["row"], facts["slot"])
        elif event == "left_slot":
            places = self.play if facts["row"] == "play" else self.row
            if places[facts["slot"]] == facts["item"]:
                places[facts["slot"]] = None
                self.tell("taken_back", **facts)
        elif event == "play_pressed":
            self._play()
        else:
            self.tell(event, **facts)

    def _laid(self, item, row, slot):
        joker = item in self.jokers
        if joker != (row == "jokers"):
            self.tell("refused", item=item, why="Jokers go into the Joker slots, and cards into the places for playing")
            return
        if item in self.discarded:
            if "hand_only" not in self.off:
                self.end("played_discarded_card", item=item, why=f"{item} was discarded before and is out of the game until the next blind")
                return
            self.tell("played_discarded_card", item=item, rule_off="hand_only")
        (self.row if joker else self.play)[slot] = item
        self.tell("joker_placed" if joker else "card_laid", item=item, slot=slot + 1)

    def _play(self):
        cards = [c for c in self.play if c]
        if not cards:
            self.tell("refused", why="no card lies in the places for playing")
            return
        self.hands_left -= 1
        self.chips, self.mult, steps = score(cards, [j for j in self.row if j], "left_to_right" not in self.off)
        self.hand_name = steps[0][1]["hand"]
        for event, facts in steps:
            self.tell(event, **facts)
        self.score += self.chips * self.mult
        self.tell("hand_scored", chips=self.chips, mult=self.mult, **({"rule_off": "left_to_right"} if "left_to_right" in self.off else {}))
        if self.score >= self.number["goal"]:
            self.end("blind_beaten", completed=True)
        elif self.hands_left == 0:
            self.end("blind_missed", why=f"no hand is left, with {self.score} of {self.number['goal']} chips")

    def tick(self, dt):
        """Call once per step, before the events of the step."""
        if self.over:
            return
        self.seconds += dt
        if self.seconds >= self.number["round_s"] - 1e-9 and "round_clock" not in self.off:
            self.end("round_clock_ended", timed_out=True, why="the clock of the round ran out")
