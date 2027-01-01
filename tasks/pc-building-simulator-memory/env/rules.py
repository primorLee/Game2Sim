"""A physical service sequence followed by a capacity-sensitive boot check."""

from env.clock import Round


class Game(Round):
    tested_rule = "capacity"

    def __init__(self, scene, off=()):
        super().__init__(scene, off)
        self.released = self.removed = self.returned = False
        self.installed = None
        self.tested = False
        self.latched = False

    def display(self):
        return {
            "required_gb": self.scene["order_gb"],
            "latch_open": self.released and not self.latched,
            "extracted": self.removed,
            "returned": self.returned,
            "seated": self.installed is not None,
            "tested": self.tested,
            "progress": self.progress(),
        }

    def progress(self):
        return 20 * sum(
            (
                self.released,
                self.removed,
                self.returned,
                self.installed is not None,
                self.outcome == "complete",
            )
        )

    def source_score(self):
        return int(self.outcome == "complete")

    def release(self):
        if not self.released:
            self.released = True
            self.event("retainer_open")

    def extract(self):
        if not self.released:
            self.event("locked_extraction")
            self.end("invalid_order")
        elif not self.removed:
            self.removed = True
            self.event("failed_module_extracted")

    def placement(self, returned, installed):
        returned = self.removed and returned
        if returned != self.returned:
            self.event("returned" if returned else "return_revoked")
            self.returned = returned
        value = installed if self.returned else None
        if value != self.installed:
            self.installed = value
            if value is None:
                self.event("seat_revoked")
            else:
                self.event("seated", module=value)

    def test(self, pressed):
        if not pressed and "press" not in self.off:
            return
        if not pressed:
            self.event("power_without_press")
        self.tested = True
        if self.installed is None or not self.returned or not self.latched:
            self.event("missing_component")
            self.end("failed_test")
            return
        module = self.scene["spares"][self.installed]
        self.event("power_test", gb=module["gb"], mhz=module["mhz"])
        if module["gb"] < self.scene["order_gb"] and "capacity" not in self.off:
            self.event("capacity_shortfall")
            self.end("failed_test")
        else:
            self.end("complete")
