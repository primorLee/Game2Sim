"""A review-only orthographic plan at the detector's chassis target height."""

import itertools
from bisect import bisect_right
from math import atan2, cos, radians, sin

import numpy as np
from PIL import Image, ImageDraw

from env.fixtures import LENGTH, WIDTH
from env.layout import HALF, LENGTH_BANK, deck, door_box, slot, tables, walls
from env.rules import NUMBERS
from env.security import PITCH, TARGET_Z, viewpoints

SIZE = (368, 178)
AA = 2
SCALE = (SIZE[0] - 2) * AA / LENGTH_BANK
GUARD = (255, 206, 68)
CCTV = (74, 219, 255)
ALERT = (255, 75, 64)
ROBOT = (94, 254, 195)
LOOT = (255, 163, 88)
EDGE = (9, 19, 27)
LASER = (255, 69, 97)


def field(which, eye, yaw, xs, ys, solids):
    """Vectorized env.security.visible on a grid of *world* target positions.

    A flat angular fan would miss the blind patch under a tilted camera. For
    every pixel inside the 3-D cone intersect the segment with the closed
    slabs on all three axes, so a low counter casts a shorter shadow than a
    full-height column. The eye, yaw and shutter are measured, never forecast.
    """
    dx, dy, dz = xs - eye[0], ys - eye[1], TARGET_Z - eye[2]
    length = np.sqrt(dx**2 + dy[:, None] ** 2 + dz**2)
    pitch = PITCH[which]
    forward = (dx * cos(yaw) + dy[:, None] * sin(yaw)) * cos(pitch) - dz * sin(pitch)
    mask = (length <= NUMBERS[which + "_sight_m"][1]) & (
        forward >= length * cos(radians(NUMBERS[which + "_half_angle_deg"][1]))
    )
    iy, ix = np.nonzero(mask)
    if not len(ix):
        return mask

    def slab(v, lo, hi):
        parallel = np.abs(v) < 1e-10
        divisor = np.where(parallel, 1.0, v)
        a, b = lo / divisor, hi / divisor
        near = np.where(parallel, 0.0 if lo <= 0 <= hi else 2.0, np.minimum(a, b))
        return near, np.where(parallel, 1.0, np.maximum(a, b))

    for x0, y0, z0, x1, y1, z1 in solids:
        near = max(0.0, (z1 - eye[2]) / dz)
        far = min(1.0, (z0 - eye[2]) / dz)
        if near > far:
            continue
        xlo, xhi = slab(dx, x0 - eye[0], x1 - eye[0])
        ylo, yhi = slab(dy, y0 - eye[1], y1 - eye[1])
        start = np.maximum(near, np.maximum(xlo[ix], ylo[iy]))
        stop = np.minimum(far, np.minimum(xhi[ix], yhi[iy]))
        clear = start > stop
        if not clear.all():
            mask[iy[~clear], ix[~clear]] = False
            ix, iy = ix[clear], iy[clear]
    return mask


def point(x, y):
    return round(AA + x * SCALE), round(SIZE[1] * AA / 2 - y * SCALE)


def rect(box):
    x0, y0, _, x1, y1, _ = box
    return (*point(x0, y1), *point(x1, y0))


def outline(x, y, yaw, corners):
    c, s = cos(yaw), sin(yaw)
    return [point(x + c * u - s * v, y + s * u + c * v) for u, v in corners]


def disc(d, xy, r, fill, border=None, thickness=1):
    x, y = point(*xy)
    a = round(AA * r)
    d.ellipse((x - a, y - a, x + a, y + a), fill, border, width=round(AA * thickness))


class BankMap:
    def __init__(self, track, font):
        self.track = track
        self.layout = layout = track.layout
        self.base = Image.new("RGB", tuple(n * AA for n in SIZE), "#1C2F3A")
        self.xs = (np.arange(self.base.width) + 0.5 - AA) / SCALE
        self.ys = (self.base.height * 0.5 - np.arange(self.base.height) - 0.5) / SCALE
        d = ImageDraw.Draw(self.base)
        m = layout["mirror"]

        def zone(x0, y0, x1, y1, fill):
            a, b = sorted((y0 * m, y1 * m))
            d.rectangle(rect((x0, a, 0, x1, b, 0)), fill)

        zone(0, -HALF, 4, HALF, "#162737")
        zone(4, -HALF, 11.3, -2.06, "#302431")
        zone(11.3, -HALF, LENGTH_BANK, HALF, "#223448")
        for i in range(1, 16):
            for j in range(-3, 4):
                disc(d, (i, j), 0.5, "#384C5A")
        for name, box in walls(layout):
            if box[2] >= 1.6:
                continue
            area = rect(box)
            if name.startswith("pillar"):
                d.rounded_rectangle(area, 2 * AA, "#BFC9C7", "#E1E5DD", width=AA)
                x0, y0, x1, y1 = area
                d.rectangle((x0 + 5, y0 + 5, x1 - 5, y1 - 5), outline="#879797", width=2)
            else:
                d.rectangle(area, "#465D6D" if name in {"lockers", "teller"} else "#81919A")
        for table in tables(layout):
            d.rectangle(rect(table), "#536776", "#788C99", width=AA)
        d.rectangle(rect(deck(layout)), "#0B1923", "#758C9B", width=AA)
        for i in range(5):
            x, y = slot(layout, i)
            d.rectangle((*point(x - 0.2, y + 0.13), *point(x + 0.2, y - 0.13)), outline="#A7BCC3", width=AA)
        d.text(point(0.67, layout["van_y"]), "VAN", font=font(10 * AA, "Bold"), anchor="mm", fill="#C7DAE1")
        x, y0, y1 = layout["laser"]
        line = [point(x, y0), point(x, y1)]
        d.line(line, "#73253A", width=5 * AA)
        d.line(line, LASER, width=2 * AA)
        for y in (y0, y1):
            disc(d, (x, y), 2.5, LASER)
        for name, x, y in (
            ("Loading Dock", 2.0, 3.02),
            ("Marble Lobby", 7.49, 3.04),
            ("Laser Hall", 7.97, -2.91),
            ("Steel Vault", 13.46, 3.04),
        ):
            d.text(
                point(x, y * m),
                name,
                fill="#EBF3F5",
                font=font(12 * AA, "Medium"),
                anchor="mm",
                stroke_width=AA,
                stroke_fill="#1C2B38",
            )
        d.rectangle(rect((0, -HALF, 0, LENGTH_BANK, HALF, 0)), outline="#72858E", width=AA)

    def draw(self, frame):
        layout = self.layout
        q, a = frame["q"], frame["security"]
        shutter = door_box(layout, layout["mirror"] * a[3])
        page = self.base.copy()
        eyes = viewpoints(layout, a[:3], a[4], a[-1])
        observers = zip(("guard", "cctv"), eyes, (a[2], a[4]), (GUARD, CCTV), frame["vision"])
        markers = []
        for which, eye, yaw, normal, seen in observers:
            colour = ALERT if seen else normal
            mask = field(which, eye, yaw, self.xs, self.ys, (*self.track.solids, shutter))
            # One bright contour and translucent fill, clipped to the map boundary.
            inside = mask.copy()
            inside[2:, :] &= mask[:-2, :]
            inside[:-2, :] &= mask[2:, :]
            inside[:, 2:] &= mask[:, :-2]
            inside[:, :-2] &= mask[:, 2:]
            alpha = np.where(inside, 157 if seen else 93, mask * 235).astype(np.uint8)
            page.paste(colour, (0, 0, *page.size), Image.fromarray(alpha))
            # Project rays to the silhouette of the nearest visible footprint.
            # Their faint lines distinguish the blind region from the filled field.
            iy, ix = np.nonzero(mask)
            if len(ix):
                dx = self.xs[ix] - eye[0]
                dy = self.ys[iy] - eye[1]
                angles = np.arctan2(dy * cos(yaw) - dx * sin(yaw), dx * cos(yaw) + dy * sin(yaw))
                rays = ImageDraw.Draw(page, "RGBA")
                for k in (angles.argmin(), angles.argmax()):
                    rays.line([point(*eye[:2]), (int(ix[k]), int(iy[k]))], (*colour, 118), width=AA)
            markers.append((which, eye, yaw, colour, seen))

        d = ImageDraw.Draw(page, "RGBA")
        d.rectangle(rect(shutter), ROBOT if frame["hud"]["opened"] else LOOT)
        for which, eye, yaw, colour, seen in markers:
            xy = a[:2] if which == "guard" else layout["camera"][:2]
            if seen:
                d.line([point(*eye[:2]), point(*q[:2])], ALERT, width=2 * AA)
            d.polygon(outline(*xy, yaw, [(0.54, 0), (0.12, 0.205), (0.12, -0.205)]), colour)
            if which == "guard":
                disc(d, xy, 5.5, colour, EDGE, 1)
                disc(d, xy, 1.8, EDGE)
            else:
                body = outline(*xy, yaw, [(-0.21, -0.16), (0.18, -0.16), (0.18, 0.16), (-0.21, 0.16)])
                d.polygon(body, colour, EDGE, width=AA)
                disc(d, eye[:2], 1.6, EDGE)
        # A rolling six seconds of actual motion, with no trail from future samples.
        end = bisect_right(self.track.times, frame["t"])
        path = [point(*f["q"][:2]) for f in self.track.frames[max(0, end - 120) : end : 4]]
        path.append(point(*q[:2]))
        for j, (u, v) in enumerate(itertools.pairwise(path)):
            d.line([u, v], (*ROBOT, 48 + 190 * j // len(path)), width=2 * AA)
        for i, body in enumerate(frame["bodies"][:5]):
            x, y, _, w, u, v, z = body
            yaw = atan2(2 * (w * z + u * v), 1 - 2 * (v * v + z * z))
            corners = [(i * LENGTH / 2, j * WIDTH / 2) for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
            d.polygon(outline(x, y, yaw, corners), ROBOT if i < frame["hud"]["bags"] else LOOT, EDGE)
        x, y, yaw = q[:3]
        level = frame["hud"]["detection"]
        if any(frame["vision"]):
            disc(d, (x, y), 16 + 4 * level, (*ALERT, 55), ALERT, 2)
        chassis = [(0.466, 0.397), (0.466, -0.397), (-0.466, -0.397), (-0.466, 0.397)]
        d.polygon(outline(x, y, yaw, chassis), "#0F564E", ROBOT, width=AA * 2)
        hand = point(*frame["grip"][:2])
        d.line([point(x, y), hand], ROBOT, width=AA * 2)
        disc(d, frame["grip"][:2], 2.4, ROBOT, EDGE, 0.5)
        d.polygon(outline(x, y, yaw, [(0.352, 0), (-0.215, 0.21), (-0.13, 0), (-0.215, -0.21)]), "white")
        return page.resize(SIZE, Image.Resampling.LANCZOS)
