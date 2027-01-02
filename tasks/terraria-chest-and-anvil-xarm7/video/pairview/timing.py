"""Simulator-neutral, integer-clock pairing and playback. Standard library only."""

import hashlib
import json
import math
from pathlib import Path
from typing import NamedTuple


class SyncError(ValueError):
    pass


class Cut(NamedTuple):
    frame: int
    tick: int
    speed: int


def need(ok, message):
    if not ok:
        raise SyncError(message)


def integer(x, field, lo=0):
    need(type(x) is int and x >= lo, f"{field} must be an integer of at least {lo}")
    return x


def validate(m):
    """The independent trial manifest is authoritative for the two camera tracks."""
    need(isinstance(m, dict), "Manifest must be an object")
    need(type(m.get("version")) is int and m.get("version") == 1, "Unknown manifest version")
    for name in (
        "trial",
        "player",
        "robot",
        "plan",
        "goal",
        "seed",
        "fps",
        "hz",
        "end",
        "events",
    ):
        need(name in m and m[name] is not None, f"Missing {name}")
    for name in ("trial", "player", "robot", "plan", "goal"):
        need(isinstance(m[name], str) and m[name].strip(), f"Empty {name}")
    need(m["player"] != m["robot"], "The two cameras must have different IDs")
    c = m.get("canvas")
    need(
        isinstance(c, list)
        and len(c) == 2
        and all(type(x) is int and 0 < x <= 8192 and x % 2 == 0 for x in c),
        "Canvas must have two even, positive dimensions (up to 8192)",
    )
    hz = integer(m["hz"], "hz", 1)
    fps = integer(m["fps"], "fps", 1)
    need(fps <= 240, "Frame rate above 240 Hz")
    need(hz % fps == 0, "Use a clock divisible by the stream frame rate")
    step = hz // fps
    end = integer(m["end"], "end", 1)
    integer(m["seed"], "seed")
    need(end // step <= 1_000_000, "Trial too long")
    need(integer(m.get("fast", 3), "fast", 1) <= 32, "Requested speed above 32x")
    need(integer(m.get("hold", 0), "hold") <= 10 * fps, "End hold longer than ten seconds")
    need(isinstance(m["events"], list) and m["events"], "Supply the key events")
    for event in m["events"]:
        need(
            isinstance(event, dict)
            and isinstance(event.get("name"), str)
            and event["name"].strip(),
            "Missing event name",
        )
        need(integer(event.get("tick"), "event tick") <= end, "Event outside trial")
    return step


def full(m):
    step = validate(m)
    return [Cut(i, t, 1) for i, t in enumerate(range(0, m["end"], step))] + [
        Cut(math.ceil(m["end"] / step), m["end"], 0)
    ]


def timeline(m):
    """Keep every source sample for 2 seconds before events and 0.6 seconds after."""
    source = full(m)
    step = m["hz"] // m["fps"]
    normal = bytearray(len(source))
    for mark in [0, m["end"]] + [e["tick"] for e in m["events"]]:
        lo = max(0, (mark - 2 * m["hz"]) // step - 1)
        hi = min(len(source), math.ceil((mark + 0.60 * m["hz"]) / step) + 2)
        normal[lo:hi] = b"\x01" * (hi - lo)
    normal[: min(len(normal), m["fps"] * 3)] = b"\x01" * min(len(normal), m["fps"] * 3)
    # Skip only complete intervals between protected windows. A partial final
    # sample is kept even when the trial ends between two fixed camera steps.
    i = 0
    out = []
    fast = m.get("fast", 3)
    while i < len(source) - 1:
        j = i + 1
        if not normal[i]:
            while j < len(source) - 1 and not normal[j]:
                j += 1
        stride = fast if j - i >= max(2 * fast, m["fps"] // 2) else 1
        while i < j:
            advance = stride if j - i >= stride else 1
            out.append(Cut(i, source[i].tick, advance))
            i += advance
    out.append(source[-1])
    return out


def check_windows(m, cuts):
    """Independent guard against accidentally speeding through a decision."""
    step = validate(m)
    need(cuts and cuts[0].tick == 0 and cuts[-1].tick == m["end"], "Missing start or end")
    for a, b in zip(cuts, cuts[1:]):
        need(b.frame - a.frame == a.speed > 0, "Source frame jump disagrees with speed")
        need(
            a.tick + a.speed * step == b.tick
            or (b.tick == m["end"] and 0 < b.tick - a.tick < step and a.speed == 1),
            "Playback label disagrees with source time",
        )
    for e in m["events"]:
        left = max(0, e["tick"] - 2 * m["hz"])
        right = e["tick"]
        for a, b in zip(cuts, cuts[1:]):
            if a.tick >= right:
                break
            if b.tick > left:
                need(a.speed == 1, f"Fast playback before {e['name']} at {right}")


def fit(src, box):
    """Return the largest integer rectangle that preserves both axes."""
    x, y, w, h = box
    sw, sh = src
    need(min(sw, sh, w, h) > 0, "Nonpositive image or rectangle")
    d = math.gcd(sw, sh)
    a, b = sw // d, sh // d
    k = min(w // a, h // b)
    need(k > 0, "No exact integer aspect ratio fits the inset")
    rw, rh = a * k, b * k
    return x + (w - rw) // 2, y + (h - rh) // 2, rw, rh


def stamp(m, role, cut, size, rect):
    return dict(
        trial=m["trial"],
        camera=m[role],
        frame=cut.frame,
        tick=cut.tick,
        width=size[0],
        height=size[1],
        rect=list(rect),
    )


def check_row(m, role, row, cut, canvas):
    prefix = f"{role} frame {cut.frame}"
    need(isinstance(row, dict), f"{prefix}: metadata must be an object")
    need(row.get("trial") == m["trial"], f"{prefix}: trial ID mismatch")
    need(row.get("camera") == m[role], f"{prefix}: unexpected camera ID")
    need(
        type(row.get("frame")) is int and row.get("frame") == cut.frame,
        f"{prefix}: missing or reordered frame",
    )
    need(
        type(row.get("tick")) is int and row.get("tick") == cut.tick,
        f"{prefix}: timestamp mismatch",
    )
    w = integer(row.get("width"), prefix + " width", 1)
    h = integer(row.get("height"), prefix + " height", 1)
    r = row.get("rect")
    need(
        isinstance(r, list) and len(r) == 4 and all(type(v) is int for v in r),
        f"{prefix}: missing destination rectangle",
    )
    x, y, rw, rh = r
    need(
        x >= 0 and y >= 0 and rw > 0 and rh > 0 and x + rw <= canvas[0] and y + rh <= canvas[1],
        f"{prefix}: cropping or out of bounds",
    )
    need(w * rh == h * rw, f"{prefix}: aspect ratio changed")
    if role == "player":
        need(r == [0, 0, *canvas], f"{prefix}: main picture must fill the canvas")
    else:
        need(rw < canvas[0] and rh < canvas[1], f"{prefix}: missing inset")


def check(m, player, robot, *, selected=False):
    plan = timeline(m)
    check_windows(m, plan)
    wanted = plan if selected else full(m)
    for role, rows in (("player", player), ("robot", robot)):
        need(
            len(rows) == len(wanted), f"{role}: expected {len(wanted)} frames, got {len(rows)}"
        )
        for row, cut in zip(rows, wanted):
            check_row(m, role, row, cut, m["canvas"])
            need(row["rect"] == rows[0]["rect"], f"{role}: changed destination rectangle")
            need(
                (row["width"], row["height"]) == (rows[0]["width"], rows[0]["height"]),
                f"{role}: changed image dimensions",
            )
    for i, (p, r) in enumerate(zip(player, robot)):
        for field in ("score", "points", "phase"):
            need(p.get(field) == r.get(field), f"Disagreeing {field} at row {i}")
    return plan


def digest(file):
    with open(file, "rb") as f:
        h = hashlib.sha256()
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def rows(path):
    with Path(path).open(encoding="utf-8") as fp:
        return [json.loads(s) for s in fp if s.strip()]
