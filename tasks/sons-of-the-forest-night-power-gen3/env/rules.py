"""Event-driven electrical model. No physics or policy imports."""

NUMBERS = {
    "day_s": 12.0,
    "fuse_s": 10.0,
    "capacity": 5,
    "reserve": 30.0,
    "night_s": 5.0,
    "repair_s": 16.0,
    "watchdog_s": 180.0,
    "bulbs": 5,
}
RULES = {
    "sunset": "Panels stop generating at night",
    "terminals": "Only a seated battery can supply a circuit",
}


class Game:
    def __init__(self, bus, rules_off=()):
        self.bus = bus
        self.off = set(rules_off)
        if self.off - set(RULES):
            raise ValueError("Unknown rule")
        self.seconds = 0.0
        self.score = 0
        self.events = []
        self.over = self.completed = self.timed_out = False
        self.reason = ""
        self.pressed_at = None
        self.dark = False
        self.dim = False
        self.overload_at = None
        self.remaining = NUMBERS["reserve"]
        self.outage = self.watch = None
        self.twilight = 0
        self.load = 0
        self.tripped = False
        self.battery = None
        self.seats = (False,) * 5
        self.lit = (False,) * 5
        self.near = None
        self.lead_connected = self.isolator_closed = False
        self.happen("reset")

    def happen(self, event, **fields):
        self.events.append(
            dict(t=self.seconds, event=event, score=self.score, **fields)
        )

    def finish(self, reason, success=False):
        if self.over:
            return
        self.completed = success
        self.over = True
        self.reason = reason
        self.happen("success" if success else "failure", reason=reason)

    def view(self):
        return [
            int(self.pressed_at is not None),
            int(self.dark),
            *map(int, self.lit),
            int(self.lead_connected),
            int(self.isolator_closed),
            self.load,
            int(self.dim),
            int(self.tripped),
            round(100 * self.remaining / NUMBERS["reserve"]),
            sum(self.seats),
            int(self.battery is not None),
            -1
            if self.outage is None
            else max(
                0, round(100 * (NUMBERS["repair_s"] - self.seconds + self.outage))
            ),
            0
            if self.watch is None
            else min(500, round(100 * (self.seconds - self.watch))),
            -1
            if self.overload_at is None
            else max(
                0, round(100 * (NUMBERS["fuse_s"] - self.seconds + self.overload_at))
            ),
            *map(int, self.seats),
            self.twilight,
        ]

    def tick(
        self, seconds, seats, battery, near, press, lead_connected, isolator_closed
    ):
        if self.over:
            return
        last = self.seconds
        self.seconds = round(seconds, 6)
        # Seven reversible construction marks. A missing contact removes its mark.
        build = int(lead_connected) + int(battery is not None) + sum(seats)
        if self.pressed_at is None:
            self.score = build
        if self.lead_connected != lead_connected:
            self.lead_connected = lead_connected
            self.happen("lead_connected" if lead_connected else "lead_connected_off")
        if self.isolator_closed != isolator_closed:
            self.isolator_closed = isolator_closed
            self.happen(
                "isolator_closed" if isolator_closed else "isolator_closed_lost"
            )
        if seconds >= NUMBERS["watchdog_s"]:
            self.timed_out = True
            self.finish("watchdog")
            return
        for i, (before, after) in enumerate(zip(self.seats, seats)):
            if before != after:
                self.happen(
                    "socket_seated" if after else "socket_unseated", socket=i + 1
                )
        self.seats = tuple(seats)
        if battery != self.battery:
            self.battery = battery
            self.happen("battery_connection", dock=battery)
        if near != self.near:
            self.near = near
            if near is not None and battery is None:
                self.happen("near_without_contact", dock=near)
        if self.pressed_at is None and press:
            self.pressed_at = self.seconds
            if battery is None and near is not None and "terminals" not in self.off:
                self.happen("unseated_test")
            self.happen("switch_closed")
        if self.pressed_at is None:
            return
        elapsed = round(self.seconds - self.pressed_at, 6)
        self.twilight = min(12, max(0, int((elapsed - NUMBERS["day_s"] + 3.0) * 4)))
        if not self.dark and elapsed >= NUMBERS["day_s"]:
            self.dark = True
            self.happen("sunset")
        if (
            self.outage is not None
            and self.seconds - self.outage >= NUMBERS["repair_s"]
        ):
            self.finish("night repair window expired")
            return
        supply = not self.dark or "sunset" in self.off
        connected = self.near if "terminals" in self.off else self.battery
        # The branch switch disconnects three optional work lights. A live,
        # overloaded grid first dims, then trips if left unattended.
        self.load = sum(seats) + (0 if self.isolator_closed else 3)
        if (
            not supply
            and connected == self.bus
            and self.lead_connected
            and self.outage is None
        ):
            dt = max(0.0, self.seconds - max(last, self.pressed_at + NUMBERS["day_s"]))
            self.remaining = max(0.0, round(self.remaining - dt * self.load, 6))
        powered = self.lead_connected and (
            supply or (connected == self.bus and self.remaining > 0)
        )
        if powered and self.load > NUMBERS["capacity"]:
            if not self.dim:
                self.overload_at = self.seconds
                self.dim = True
                self.happen(
                    "lights_dimmed", demand=self.load, capacity=NUMBERS["capacity"]
                )
            if round(self.seconds - self.overload_at, 6) >= NUMBERS["fuse_s"]:
                self.tripped = True
                self.happen("overload_trip")
                powered = False
        elif self.dim:
            self.dim = False
            if powered:
                self.happen("load_restored", demand=self.load)
            self.overload_at = None
        new_lit = tuple(bool(seated and powered) for seated in self.seats)
        self.score = (build + 1 + int(not self.dim)) if all(new_lit) else 0
        if self.dark and all(new_lit) and not self.dim:
            if self.watch is None:
                self.watch = self.seconds
                if self.outage is not None:
                    self.happen("power_recovered")
                self.happen("night_watch")
            self.outage = None
        else:
            self.watch = None
        for i, (before, after) in enumerate(zip(self.lit, new_lit)):
            if before != after:
                self.happen("lamp_on" if after else "lamp_off", lamp=i + 1)
        self.lit = new_lit
        if self.tripped:
            self.finish("auxiliary load tripped the grid")
        elif not self.lead_connected:
            self.finish("lamp lead disconnected")
        elif not supply and self.remaining <= 0:
            self.finish("battery exhausted")
        elif not all(self.seats):
            self.finish("missing lamp")
        elif not powered:
            if self.outage is None:
                self.outage = self.seconds
                self.happen("blackout")
        elif (
            self.watch is not None
            and round(self.seconds - self.watch, 6) >= NUMBERS["night_s"]
        ):
            self.score = 10
            self.finish("five lamps stayed on after dusk", True)
