"""The booth in numbers: the room, the desk, what lies on it, where the robot stands, and the entrants of one shift.

No simulator needed. x points from the back wall of the booth to the window, y along the desk, z up. The
robot stands behind the desk, faces the window (yaw 0), and slides along the desk between six places:

    inbound tray   y = +0.55   where the entrant slides the passport in, under the window
    pad            y = +0.20   the inspection pad, where a passport is read and stamped
    approve stamp  y = -0.10   on its stand
    stamp bar      y = -0.20   the tab of the bar on which both stamps stand. It is pulled out from under its hood first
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
IN_TRAY = (TARGET_X, 0.55, 0.10, 0.10)      # centre x, y, half sizes x, y
OUT_TRAY = (TARGET_X, -0.58, 0.10, 0.10)
TRAY_RIM = (0.004, 0.008)           # half width of the rim of a tray, and its height over the floor of the tray
PAD = (TARGET_X, 0.20, 0.09, 0.065)          # the felt pad, centre x, y, half sizes. Drawn only, it lies flat on the desk
STAMP_SPOT = {"approve": (TARGET_X, -0.10), "deny": (TARGET_X, -0.30)}

# the stamp bar: a steel plate on a rail that carries both stamps. It starts under a fixed hood at the back of the desk,
# and comes out towards the robot when its tab is pulled, as the stamp bar of the game slides out
BAR_TRAVEL = 0.17                   # m, from closed (under the hood) to open (the stamps at STAMP_SPOT)
BAR_Y = -0.20                       # the tab, in the middle between the stamps
BAR_HALF = (0.045, 0.17)            # half sizes of the plate under the stamps
BAR_GAP, BAR_T = 0.001, 0.008       # it runs 1 mm over the desk, and is 8 mm thick
BAR_TOP = COUNTER_Z + BAR_GAP + BAR_T     # where the stamps stand
BAR_TAB = (0.015, 0.008, 0.020)     # half sizes of the tab that the fingers grip, 16 mm wide across them
BAR_TAB_DX = -0.11                  # m from the line of the stamps to the tab, towards the robot
BAR_OPEN = 0.15                     # m: the bar counts as open
HOOD = (TARGET_X + BAR_TRAVEL - 0.032, TARGET_X + BAR_TRAVEL + 0.06, BAR_Y - 0.19, BAR_Y + 0.19, 1.045)   # x0, x1, y0, y1, top

# a passport, a booklet lying flat, folded open at its data page, long side along x: half sizes. A real one is
# 125 x 88 x 3 to 5 mm and weighs about 40 g. This one is 100 x 70 x 10 mm (own choice): the hand opens 80 mm, and
# the fingers need an edge that they can hold on a flat desk. It bends: five strips of 20 mm with hinges between them
PASSPORT = (0.050, 0.035, 0.005)
PASSPORT_STRIPS = 5
PASSPORT_MASS = 0.05
PASSPORT_BEND = 0.04                # N m per rad, the spring of each hinge. Its two free ends sag a few degrees in the hand
# a rubber stamp: the rubber block, the handle above it. Radius and half height
STAMP_BLOCK = (0.026, 0.012)
STAMP_HANDLE = (0.016, 0.040)
STAMP_MASS = 0.15
STAMP_TOP = 2 * STAMP_BLOCK[1] + 2 * STAMP_HANDLE[1]   # height of a standing stamp, 0.104 m

ENTRANTS = 6
PERSON_MASS = 75.0
WINDOW_SPOT = (1.34, 0.25)          # where an entrant stands at the window, outside
QUEUE_STEP = 0.68                   # m between two people of the queue, which stands along the wall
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


def person_goal(n, turn, sent):
    """Where entrant n wants to stand, when it is the turn of entrant `turn`. `sent` says for everybody who is done
    whether the passport came back approved. The approved walk on along the wall, the others turn back to the road."""
    if n >= turn:
        return (WINDOW_SPOT[0], WINDOW_SPOT[1] + QUEUE_STEP * (n - turn))
    same = sum(1 for k in range(n) if sent[k] == sent[n])
    if sent[n]:
        return (WINDOW_SPOT[0], -5.0 + QUEUE_STEP * same)
    return (5.4 - QUEUE_STEP * same, WINDOW_SPOT[1])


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
    out = {"start": START, "inbound": stand_at(IN_TRAY[1]), "pad": stand_at(PAD[1]), "return": stand_at(OUT_TRAY[1]),
           "stamp_bar": stand_at(BAR_Y)}
    for k, s in lay["stamps"].items():
        out[f"stamp:{k}"] = stand_at(s["y"])
    return out
