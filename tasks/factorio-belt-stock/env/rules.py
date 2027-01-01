"""Finite ore stock. Only a positive detector reading can change the inventory."""

from env.clock import HZ, Round


class Game(Round):
    tested_rule = "plate_cost"

    def __init__(self, scene, off=()):
        super().__init__(scene, off)
        self.consumed = set()
        self.pending = []
        self.plates = self.gears = self.belts = self.smelted = 0
        self.ready = 0
        self.gear_ready = 0

    def display(self):
        return {
            "ore": 4 - len(self.consumed),
            "smelting": len(self.pending),
            "plates": self.plates,
            "gears": self.gears,
            "cutting": bool(self.gear_ready),
            "belts": self.belts,
            "progress": self.progress(),
        }

    def source_score(self):
        return self.belts

    def progress(self):
        return round(
            100
            * (self.smelted + int(self.gears > 0 or self.belts > 0) + int(self.outcome == "complete"))
            / 6,
            2,
        )

    def load(self, name):
        if name in self.consumed:
            self.event("duplicate_feed", ore=name)
            self.end("invalid_batch")
            return
        self.consumed.add(name)
        self.pending.append((self.tick + round(3.2 * HZ), name))
        self.event("feed", ore=name)

    def advance(self):
        while self.pending and self.pending[0][0] <= self.tick:
            _, name = self.pending.pop(0)
            self.plates += 1
            self.smelted += 1
            self.event("smelted", ore=name, plates=self.plates)
        if self.gear_ready and self.tick >= self.gear_ready:
            self.gears += 1
            self.gear_ready = 0
            self.event("gear_cut", plates=self.plates, gears=self.gears)
        if self.ready and not self.belts and self.tick >= self.ready:
            self.belts = 2
            self.event("belts_produced", pieces=self.belts)
            # The physical tray detector must still confirm support.

    def request(self, name, touched):
        if self.ready or self.gear_ready:
            return
        if not touched:
            if name != "belt" or "press" not in self.off:
                return
            self.event("assembly_without_press")
        if name == "gear" and self.plates >= 2:
            self.plates -= 2
            self.gear_ready = self.tick + HZ // 2
            self.event("cutting_started", plates=self.plates)
        elif name == "belt" and self.gears >= 1 and (self.plates >= 1 or "plate_cost" in self.off):
            self.plates -= int("plate_cost" not in self.off)
            self.gears -= 1
            self.ready = self.tick + HZ // 2
            self.event("assembly_started", plates=self.plates, gears=self.gears)
        else:
            self.event("insufficient_stock", recipe=name, plates=self.plates, gears=self.gears)
