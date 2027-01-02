"""Rules for Papa's Burgeria grill-and-ticket shift. Pure stdlib, no simulator imports."""

from typing import Dict, Iterable, List, Optional, Tuple

# name: (number in the game, number here, unit, origin)
NUMBERS: Dict[str, Tuple[Optional[float], float, str, str]] = {
    "tickets": (None, 3, "tickets", "own choice, three burger tickets per shift"),
    "cook_min_s": (None, 16.0, "s", "own choice, minimum grill time per patty face"),
    "cook_target_s": (None, 22.0, "s", "own choice, center of medium cook window per face"),
    "burn_s": (None, 90.0, "s", "own choice, patty face burns after this much grill contact"),
    "order_deadline": (
        None,
        274.0,
        "s",
        "measured on dev seeds 16-23: slowest win 236.84 s, fastest serial loss 311.94 s",
    ),
    "settle_s": (None, 0.20, "s", "own choice, settling dwell for stack checks and bell trigger"),
    "bell_press_m": (None, 0.012, "m", "own choice, downward travel required on service bell"),
}

# Rules that can be switched off for Check 2 and shortcut controls.
RULES: Dict[str, str] = {
    "order_deadline": "the shift ends when the kitchen clock reaches the deadline",
    "cook_check": "a served burger counts only if its patty cooked on both sides without burning",
}

TOPPINGS = ("cheese", "tomato", "lettuce")


class Game:
    def __init__(self, off: Iterable[str] = (), ticket_toppings: Optional[Dict[int, str]] = None):
        off_set = set(off)
        unknown = off_set - set(RULES)
        if unknown:
            raise ValueError("no such rule: " + ", ".join(sorted(unknown)))
        self.off = off_set
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.ticket_toppings: Dict[int, str] = (
            dict(ticket_toppings) if ticket_toppings else {1: "cheese", 2: "tomato", 3: "lettuce"}
        )
        self.seconds = 0.0
        self.cooked_patties = set()
        self.burned_patties = set()
        self.served_tickets = set()
        self.rejected_tickets = set()
        self.over = False
        self.completed = False
        self.timed_out = False
        self.events: List[dict] = []

    @property
    def score(self) -> int:
        """Game score: valid tickets served (0 to 3)."""
        return len(self.served_tickets)

    @property
    def benchmark_score(self) -> float:
        """Finer score: equal weight across 3 cooked patties and 3 served tickets (0 to 100)."""
        total = int(self.number["tickets"]) * 2
        return round(100.0 * (len(self.cooked_patties) + len(self.served_tickets)) / total, 2)

    def tell(self, event: str, **facts) -> None:
        entry = {"t": round(self.seconds, 3), "event": event}
        entry.update(facts)
        entry["score"] = self.score
        self.events.append(entry)

    def _finish_if_done(self) -> None:
        need = int(self.number["tickets"])
        if len(self.served_tickets) >= need:
            self.over = True
            self.completed = True
            self.tell("completed", served=len(self.served_tickets), cooked=len(self.cooked_patties))
        elif len(self.served_tickets) + len(self.rejected_tickets) >= need:
            self.over = True
            self.tell(
                "shift_failed_bad_orders",
                served=len(self.served_tickets),
                rejected=len(self.rejected_tickets),
            )

    def happen(self, event: str, **facts) -> None:
        """Handle an event emitted by detectors."""
        if self.over:
            return

        if event == "patty_cooked":
            patty = facts["patty"]
            if patty not in self.burned_patties and patty not in self.cooked_patties:
                self.cooked_patties.add(patty)
            self.tell(event, **facts)
            return

        if event == "patty_burned":
            patty = facts["patty"]
            self.burned_patties.add(patty)
            self.cooked_patties.discard(patty)
            self.tell(event, **facts)
            return

        if event == "bell_pressed":
            self.tell(event, **facts)
            ticket = facts.get("ticket")
            if ticket is None or ticket in self.served_tickets or ticket in self.rejected_tickets:
                return
            stack_ok = bool(facts.get("stack_ok", False))
            patty = facts.get("patty")
            is_cooked = bool(facts.get("cooked", False))
            is_burned = bool(facts.get("burned", False))
            expected_top = self.ticket_toppings.get(ticket)
            actual_top = facts.get("topping")

            if not stack_ok or (expected_top is not None and actual_top != expected_top):
                self.rejected_tickets.add(ticket)
                self.tell(
                    "wrong_stack_order",
                    ticket=ticket,
                    expected_topping=expected_top,
                    actual_topping=actual_top,
                    reason="tray stack missing layers or out of order",
                )
                self._finish_if_done()
                return

            if is_burned:
                if "cook_check" in self.off:
                    self.served_tickets.add(ticket)
                    self.tell("cook_check_bypassed", ticket=ticket, patty=patty, reason="burned")
                    self.tell("ticket_served", ticket=ticket, patty=patty, topping=actual_top)
                else:
                    self.rejected_tickets.add(ticket)
                    self.tell(
                        "burned_patty_served",
                        ticket=ticket,
                        patty=patty,
                        reason="patty exceeded burn limit on grill",
                    )
                self._finish_if_done()
                return

            if not is_cooked:
                if "cook_check" in self.off:
                    self.served_tickets.add(ticket)
                    self.tell("cook_check_bypassed", ticket=ticket, patty=patty, reason="undercooked")
                    self.tell("ticket_served", ticket=ticket, patty=patty, topping=actual_top)
                else:
                    self.rejected_tickets.add(ticket)
                    self.tell(
                        "undercooked_patty_served",
                        ticket=ticket,
                        patty=patty,
                        side_a_s=facts.get("side_a_s", 0.0),
                        side_b_s=facts.get("side_b_s", 0.0),
                        reason="patty not cooked on both sides",
                    )
                self._finish_if_done()
                return

            self.served_tickets.add(ticket)
            self.tell("ticket_served", ticket=ticket, patty=patty, topping=actual_top)
            self._finish_if_done()
            return

        if event in ("undercooked_patty_served", "burned_patty_served", "wrong_stack_order"):
            ticket = facts.get("ticket")
            if ticket is not None and ticket not in self.served_tickets:
                self.rejected_tickets.add(ticket)
            self.tell(event, **facts)
            self._finish_if_done()
            return

        self.tell(event, **facts)

    def tick(self, dt: float) -> None:
        if self.over:
            return
        self.seconds += dt
        if "order_deadline" not in self.off and self.seconds + 1e-6 >= self.number["order_deadline"]:
            self.over = True
            self.timed_out = True
            self.tell(
                "order_deadline_expired",
                served=len(self.served_tickets),
                cooked=len(self.cooked_patties),
                limit_s=self.number["order_deadline"],
            )
