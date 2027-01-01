"""Scoring, instruments and patient safety, independent of the physics engine."""

HZ = 100                    # control ticks per simulated second
ADMIN_LIMIT_S = 180.0       # added by the benchmark, not a rule of the game
UNRETRACTED_LOSS = 55.0     # own choice: a rough extraction through an open access
IMPLANT_SPEED_LIMIT = 1.10  # m/s; faster contact with a socket is a drop, not an insertion
SETTLE_S = 0.30

ORGANS = ("failed_liver", "failed_kidney", "donor_liver", "donor_kidney")
ORGAN_NAMES = ORGANS
FAILED = ("failed_liver", "failed_kidney")
DONORS = {"donor_liver": "liver", "donor_kidney": "kidney"}
SOCKETS = {"liver": (0.44, 0.145), "kidney": (0.59, 0.145)}
TRAY = {"donor_liver": (0.50, -0.110), "donor_kidney": (0.66, -0.110)}
WASTE = (0.705, 0.100)
WASTE_RADIUS = 0.060
WASTE_GRADE_RADIUS = 0.054   # conservative centre radius, organ fully inside receiver
WASTE_DEPTH_Z = 0.665        # below the physical rim with clearance
SEAT_RADIUS = 0.017
SOCKET_ENTRY_RADIUS = 0.036
SEAT_Z_MIN, SEAT_Z_MAX = 0.675, 0.716
UPRIGHT_MIN = 0.94
RETRACTOR_LOCK_M = 0.085
RETRACTOR_TRAVEL_M = 0.100


def initial_reserve(seed):
    """A seeded patient reserve, from 95 to 100 percent. Own choice."""
    return 95.0 + (int(seed) * 7) % 6


class Game:
    """Pure rule state. A detector says what happened; these rules say what it costs."""

    def __init__(self, seed, rules_off=()):
        self.seed = int(seed)
        self.rules_off = set(rules_off)
        self.reserve = initial_reserve(seed)
        self.start_reserve = self.reserve
        self.tick = 0
        self.events = []
        self.retractor_locked = False
        self.extracted = set()
        self.disposed = set()
        self.seated = set()
        self.rejected = set()
        self.dead = False
        self.timed_out = False
        self.completed = False

    @property
    def seconds(self):
        return self.tick / HZ

    @property
    def over(self):
        return self.completed or self.dead or self.timed_out

    @property
    def source_score(self):
        """Per cent of a successful procedure: 50 for each living donor implant."""
        if self.dead:
            return 0.0
        return 50.0 * len(self.seated)

    def event(self, name, **details):
        self.events.append({"t": round(self.seconds, 4), "event": name, **details})

    def off(self, rule):
        return rule in self.rules_off

    def lock_retractor(self, extension):
        if self.over:
            return False
        if not self.retractor_locked and extension >= RETRACTOR_LOCK_M:
            self.retractor_locked = True
            self.event("retractor_locked", extension_m=round(extension, 4))
            return True
        return False

    def extract(self, organ):
        """A failed organ has been lifted clear of its cavity while held."""
        if self.over or organ not in FAILED or organ in self.extracted:
            return False
        self.extracted.add(organ)
        self.event("failed_organ_extracted", organ=organ, progress=len(self.extracted) + len(self.disposed))
        if not self.retractor_locked and not self.off("bleeding"):
            self.bleed(UNRETRACTED_LOSS, "unretracted_extraction", organ=organ)
        return True

    def dispose(self, organ):
        if self.over or organ not in FAILED or organ not in self.extracted or organ in self.disposed:
            return False
        self.disposed.add(organ)
        self.event("failed_organ_disposed", organ=organ, progress=len(self.extracted) + len(self.disposed))
        self.finish_if_done()
        return True

    def seat(self, organ, socket_xy, impact_speed):
        """A living donor has settled in its anatomically matching socket."""
        if self.over or organ not in DONORS or organ in self.seated:
            return False
        anatomy = DONORS[organ]
        import math
        if math.dist(socket_xy, SOCKETS[anatomy]) > SEAT_RADIUS:
            return False
        if impact_speed > IMPLANT_SPEED_LIMIT and not self.off("placement_guard"):
            if organ not in self.rejected:
                self.rejected.add(organ)
                self.event("uncontrolled_insertion", organ=organ, impact_speed=round(impact_speed, 3))
            return False
        self.seated.add(organ)
        self.event("donor_implanted", organ=organ, anatomy=anatomy,
                   impact_speed=round(impact_speed, 3), progress=len(self.extracted) + len(self.disposed) + len(self.seated))
        self.finish_if_done()
        return True

    def bleed(self, amount, reason, **details):
        if self.over or self.off("bleeding"):
            return
        self.reserve = max(0.0, self.reserve - float(amount))
        self.event("bleeding", reason=reason, amount=float(amount), reserve=round(self.reserve, 2), **details)
        if self.reserve <= 0.0:
            self.dead = True
            self.event("exsanguination", reserve=0.0)

    def finish_if_done(self):
        if self.over:
            return
        if len(self.disposed) == len(FAILED) and len(self.seated) == len(DONORS):
            self.completed = True
            self.event("completed", reserve=round(self.reserve, 2), score=self.source_score)

    def finish_step(self):
        if self.over:
            return
        if self.tick >= round(ADMIN_LIMIT_S * HZ):
            self.timed_out = True
            self.event("administrative_timeout")
