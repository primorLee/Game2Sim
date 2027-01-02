"""Event-driven electrical model. No physics or policy imports."""

NUMBERS = {"day_s": 3.0, "night_s": 5.0, "watchdog_s": 180.0, "bulbs": 5}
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
        self.battery = None
        self.seats = (False,) * 5
        self.lit = (False,) * 5
        self.near = None
        self.lead_connected = self.isolator_closed = False
        self.happen("reset")

    def happen(self, event, **fields):
        self.events.append(dict(t=self.seconds, event=event, score=self.score, **fields))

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
        ]

    def tick(self, seconds, seats, battery, near, press, lead_connected, isolator_closed):
        if self.over:
            return
        self.seconds = round(seconds, 6)
        if self.lead_connected != lead_connected:
            self.lead_connected = lead_connected
            self.happen("lead_connected" if lead_connected else "lead_connected_off")
        if self.isolator_closed != isolator_closed:
            self.isolator_closed = isolator_closed
            self.happen("isolator_closed" if isolator_closed else "isolator_closed_lost")
        if seconds >= NUMBERS["watchdog_s"]:
            self.timed_out = True
            self.finish("watchdog")
            return
        for i, (before, after) in enumerate(zip(self.seats, seats)):
            if before != after:
                self.happen("socket_seated" if after else "socket_unseated", socket=i + 1)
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
        if not self.dark and elapsed >= NUMBERS["day_s"]:
            self.dark = True
            self.happen("sunset")
        supply = not self.dark or "sunset" in self.off
        connected = self.near if "terminals" in self.off else self.battery
        powered = self.lead_connected and self.isolator_closed and (supply or connected == self.bus)
        new_lit = tuple(bool(seated and powered) for seated in self.seats)
        self.score = sum(new_lit)
        for i, (before, after) in enumerate(zip(self.lit, new_lit)):
            if before != after:
                self.happen("lamp_on" if after else "lamp_off", lamp=i + 1)
        self.lit = new_lit
        if not self.lead_connected or not self.isolator_closed:
            self.finish("open circuit at the plug or isolator")
        elif not all(self.lit):
            self.finish("no storage on the lamp circuit" if not powered else "missing lamp")
        elif elapsed >= NUMBERS["day_s"] + NUMBERS["night_s"]:
            self.finish("five lamps stayed on after dusk", True)
