"""The booth in numbers: the room, the desk, what lies on it, where the robot stands, and the entrants of one shift.

No simulator needed. x points from the back wall of the booth to the window, y along the desk, z up. The
robot stands behind the desk, faces the window (yaw 0), and slides along the desk between five places:

    inbound tray   y = +0.55   where the entrant slides the passport in, under the window
    pad            y = +0.20   the inspection pad, where a passport is read and stamped
    approve stamp  y = -0.10   on its stand
    deny stamp     y = -0.30   on its stand
    return tray    y = -0.58   where the robot hands the passport back

The desk is 0.90 m high, the height the arm on its column works at (as in the kitchen task it was taken
from). plan(seed) says the date, the bulletin of the day, and the six entrants. Lengths in metres.
"""

import datetime
import math
import random

ROOM = (-1.40, 0.62, -1.30, 1.30)   # inside of the booth walls: x0, x1, y0, y1. The window is in the wall at x1
WALL_T = 0.12
WALL_H = 2.5
COUNTER_Z = 0.90                    # top of the desk
DESK = (0.0, 0.60, -0.95, 0.95)      # x0, x1, y0, y1 of the desk. Its front edge (robot side) is at x = 0

INSET = 0.15                        # m from the front edge of the desk to the centre of what the robot reaches
STAND_OFF = 0.58                    # m from the front edge to the centre of the base. Base half length 0.48
REACH = INSET + STAND_OFF
TARGET_X = DESK[0] + INSET

TRAY_T = 0.008                      # thickness of the floor of a tray
IN_TRAY = (TARGET_X, 0.55, 0.10, 0.075)     # centre x, y, half sizes x, y
OUT_TRAY = (TARGET_X, -0.58, 0.10, 0.075)
PAD = (TARGET_X, 0.20, 0.09, 0.065)          # the felt pad, centre x, y, half sizes. Drawn only, it lies flat on the desk
STAMP_SPOT = {"approve": (TARGET_X, -0.10), "deny": (TARGET_X, -0.30)}

# a passport in a rigid holder, lying flat, long side along x: half sizes. Own choice, thicker than a real
# booklet (125 x 88 x 5 mm) so that the two fingers of the Panda can take it off a flat desk
PASSPORT = (0.055, 0.032, 0.014)
PASSPORT_MASS = 0.08
# a rubber stamp: the rubber block, the handle above it. Radius and half height
STAMP_BLOCK = (0.026, 0.012)
STAMP_HANDLE = (0.016, 0.040)
STAMP_MASS = 0.15
STAMP_TOP = 2 * STAMP_BLOCK[1] + 2 * STAMP_HANDLE[1]   # height of a standing stamp, 0.104 m

ENTRANTS = 6
EXPIRED = 3                          # expired passports per shift, own choice (see RULES.md, rule of the third citation)
COUNTRIES = ["Veldmark", "Orvane", "Kessaria", "Tarnholm", "Sulvia"]   # invented, none is a country of the game
FIRST = ["Anton", "Mira", "Jorek", "Ilse", "Pavel", "Dana", "Teodor", "Vesna", "Oskar", "Lena", "Marek", "Nadia",
         "Emil", "Sonja", "Viktor", "Alma", "Rudi", "Kasia"]
LAST = ["Brenner", "Hollis", "Varga", "Lindqvist", "Moravec", "Dusek", "Aaltonen", "Kerr", "Strand", "Petrak",
        "Orlov", "Haas", "Novak", "Meyer", "Tamm", "Radu"]

START = (DESK[0] - STAND_OFF, 0.20, 0.0)   # where the robot stands when the shift begins, at the pad
PARK = (-20.0, 0.0)                         # where passports wait before their entrant comes, and go after, far away


def plan(seed):
    """The shift of one seed: the calendar date, the bulletin, and six entrants with their passports.

    Three passports are expired, one or two belong to the nationality that the bulletin bans today, and the
    others are valid. Expiry dates lie up to 400 days before or 1500 days after the date, some only days
    away, so that a plan has to compare them. The order of the entrants is mixed.
    """
    rng = random.Random(seed)
    today = datetime.date(1988, 1, 1) + datetime.timedelta(days=rng.randrange(366))
    banned = rng.choice(COUNTRIES[1:])              # Veldmark is the home country and never banned
    allowed = [c for c in COUNTRIES if c != banned]
    n_banned = 1 + seed % 2
    kinds = ["expired"] * EXPIRED + ["banned"] * n_banned
    kinds += ["valid"] * (ENTRANTS - len(kinds))
    rng.shuffle(kinds)
    names = rng.sample([(f, s) for f in FIRST for s in LAST], ENTRANTS)
    entrants = []
    for k, kind in enumerate(kinds):
        if kind == "expired":
            days = -rng.choice([rng.randint(1, 20), rng.randint(21, 400)])
        else:
            days = rng.choice([rng.randint(1, 20), rng.randint(21, 1500)])
        country = banned if kind == "banned" else rng.choice(allowed)
        entrants.append({
            "n": k, "name": f"{names[k][1].upper()}, {names[k][0]}", "country": country,
            "expires": (today + datetime.timedelta(days=days)).isoformat(),
            "number": f"{rng.randrange(10 ** 8):08d}", "kind": kind,
            "dx": round(rng.uniform(-0.015, 0.015), 4), "dy": round(rng.uniform(-0.012, 0.012), 4),
            "yaw": round(rng.uniform(-0.15, 0.15), 3),
        })
    stamps = {k: {"x": round(x + rng.uniform(-0.008, 0.008), 4), "y": round(y + rng.uniform(-0.008, 0.008), 4)}
              for k, (x, y) in STAMP_SPOT.items()}
    return {"seed": seed, "date": today.isoformat(), "banned": banned, "entrants": entrants, "stamps": stamps}


def inbound_pose(entrant):
    """Where a passport lands in the inbound tray when its entrant slides it in: centre x, y, yaw."""
    return (IN_TRAY[0] + entrant["dx"], IN_TRAY[1] + entrant["dy"], entrant["yaw"])


def park_pose(k):
    return (PARK[0] + 0.3 * k, PARK[1], 0.0)


# --- where the robot stands ---
def stand_at(y):
    """The pose of the base that puts a target at (TARGET_X, y) REACH in front of it."""
    return (DESK[0] - STAND_OFF, y, 0.0)


def route(start, goal):
    """Along the desk the base only slides sideways."""
    return [goal]


def move_time(dist, turn, v, a, w, aw):
    """Time of a smooth move of `dist` metres and `turn` radians, within the limits of speed and acceleration."""
    def one(d, vmax, amax):
        if d <= 0:
            return 0.0
        # the smooth profile of skills._drive_to has peak speed 1.875 d / T and peak acceleration 5.77 d / T^2
        return max(1.875 * d / vmax, math.sqrt(5.7735 * d / amax))
    return max(one(dist, v, a), one(abs(turn), w, aw), 0.05)


def boxes():
    """Boxes on the floor as (x0, x1, y0, y1): the desk, a cabinet, and the walls."""
    x0, x1, y0, y1 = ROOM
    t = WALL_T
    return {
        "desk": DESK, "cabinet": CABINET,
        "back wall": (x0 - t, x0, y0 - t, y1 + t), "window wall": (x1, x1 + t, y0 - t, y1 + t),
        "south wall": (x0 - t, x1 + t, y0 - t, y0), "north wall": (x0 - t, x1 + t, y1, y1 + t),
    }


CABINET = (-1.40, -1.12, 0.95, 1.30)        # a filing cabinet in the back corner, not used
BASE_HALF = (0.48, 0.395)


def base_corners(x, y, yaw, margin=0.0):
    c, s = math.cos(yaw), math.sin(yaw)
    hx, hy = BASE_HALF[0] + margin, BASE_HALF[1] + margin
    return [(x + c * a - s * b, y + s * a + c * b) for a, b in ((hx, hy), (hx, -hy), (-hx, -hy), (-hx, hy))]


def base_hits(x, y, yaw, margin=0.02):
    """The name of the first box that the base outline, grown by `margin`, overlaps, or None. Yaw is 0 here."""
    xs = [p[0] for p in base_corners(x, y, yaw, margin)]
    ys = [p[1] for p in base_corners(x, y, yaw, margin)]
    for name, (bx0, bx1, by0, by1) in boxes().items():
        if max(xs) > bx0 and min(xs) < bx1 and max(ys) > by0 and min(ys) < by1:
            return name
    return None


def all_stands(lay):
    """Every pose where a plan stands, for one layout."""
    out = {"start": START, "inbound": stand_at(IN_TRAY[1]), "pad": stand_at(PAD[1]), "return": stand_at(OUT_TRAY[1])}
    for k, s in lay["stamps"].items():
        out[f"stamp:{k}"] = stand_at(s["y"])
    return out
