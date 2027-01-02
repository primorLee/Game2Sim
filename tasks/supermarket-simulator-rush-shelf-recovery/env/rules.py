"""Pure stock/checkout rules. Only detector events may change score."""
from dataclasses import dataclass, field
from typing import Optional

N_SKUS = 6
URGENT = 0
STANDARD = 5
PRICES = {URGENT: 399, STANDARD: 549}
MIN_STOCKED = 5
TIME_LIMIT = 750.0
URGENT_DEADLINE = 155.0


@dataclass
class MarketRules:
    rules_off: tuple = ()
    seconds: float = 0.0
    completed: bool = False
    timed_out: bool = False
    over: bool = False
    receipts_cents: int = 0
    stocked: set = field(default_factory=set)
    paid: set = field(default_factory=set)
    pending: Optional[int] = None
    events: list = field(default_factory=list)

    def record(self, kind, **detail):
        self.events.append({"t": round(self.seconds, 3), "event": kind, **detail})

    def stock(self, sku, slot):
        if self.over or sku != slot or sku in self.stocked:
            return False
        self.stocked.add(sku)
        self.record("shelf_stocked", sku=sku, slot=slot, scored_subgoal=True)
        self.finish_if_ready()
        return True

    def scan(self, sku):
        if self.over or sku not in PRICES or sku in self.paid or self.pending is not None:
            return False
        if sku not in self.stocked:
            if "shelf_origin_interlock" not in self.rules_off:
                self.record("direct_scan_blocked", sku=sku)
                return False
            self.record("checkout_credit_without_shelf", sku=sku)
        self.pending=sku
        self.record("checkout_scanned",sku=sku,scored_subgoal=True)
        return True

    def confirm_payment(self):
        if self.over or self.pending is None:
            return False
        sku=self.pending
        self.pending=None
        self.paid.add(sku)
        self.receipts_cents += PRICES[sku]
        self.record("checkout_paid",sku=sku,cents=PRICES[sku],scored_subgoal=True)
        self.finish_if_ready()
        return True

    def finish_if_ready(self):
        if len(self.stocked) >= MIN_STOCKED and set(PRICES) <= self.paid:
            self.completed = self.over = True
            self.record("round_complete")

    def tick(self, elapsed):
        if self.over:
            return
        self.seconds = elapsed
        if elapsed >= URGENT_DEADLINE and URGENT not in self.paid and "urgent_customer_deadline" not in self.rules_off:
            self.over = self.timed_out = True
            self.record("urgent_customer_left", clock="adapted_customer_deadline")
        elif elapsed >= TIME_LIMIT:
            self.over = self.timed_out = True
            self.record("harness_time_limit", clock="adapted_global_cutoff")

    def stop(self):
        if not self.over:
            self.over = True
            self.record("policy_stopped_without_completion")
