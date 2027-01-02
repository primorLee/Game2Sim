"""Separate observation paths and a timed call-and-response protocol.

A and B can talk in short packets. B receives NO packets. C answers by
moving only. The observer decodes a trajectory, not a table cell or label.
"""

from dataclasses import dataclass

import numpy as np

from . import read_chart, read_panel
from .scene import PARK


class SignalError(ValueError):
    pass


def centroid(rgb):
    r, g, b = rgb.astype(np.int16).transpose(2, 0, 1)
    yy, xx = np.where(
        (r > 102) & (g < 79) & (b > 52) & (b > 1.65 * g + 13) & (r > 1.72 * g + 10) & (r > 1.12 * b)
    )
    if len(xx) < 25:
        raise SignalError("signal ring not visible")
    return np.array([np.median(xx), -np.median(yy)])


def interpret(images):
    """Classify a time series of camera frames, with no actuator state or label."""
    return decode_track([centroid(img) for img in images])


def decode_track(points):
    if len(points) < 8:
        raise SignalError("short observation")
    xy = np.asarray(points, float)
    if np.linalg.norm(xy[-1] - xy[0]) > 23:
        raise SignalError("missing neutral return")
    x, y = (xy - xy[0]).T
    # Two opposite strokes are a repeat request. Two moderate upward
    # strokes separated by a return to neutral are a confirmation.
    # Evaluate the two *holds*, not the intervening arc of a humanoid wrist.
    # The wave means repeat in either camera handedness.
    left = (x < -0.78 * max(46.0, -x.min())) & (abs(y) < 24)
    right = (x > 0.78 * max(46.0, x.max())) & (abs(y) < 24)
    if left.sum() >= 2 and right.sum() >= 2:
        return "again"
    high = np.flatnonzero(y >= 24)
    if len(high) > 1 and abs(x).max() < 21:
        middle = y[high[0] : high[-1] + 1]
        if middle.min() <= 13 and len(middle) >= 5:
            return "yes"
    # The G1 can briefly overshoot during a downward stroke. Require
    # three consecutive, spatially coherent samples for a sustained sign.
    # A single outlying pixel measurement cannot set the hold threshold.
    movement = np.maximum(abs(x), abs(y))
    windows = np.lib.stride_tricks.sliding_window_view(xy, 3, axis=0)
    steady = np.ptp(windows, axis=2).max(axis=1) <= 11.0
    depth = np.lib.stride_tricks.sliding_window_view(movement, 3).min(axis=1)
    sustained = depth[steady].max(initial=0.0)
    if sustained < 35:
        raise SignalError("no stable motion")
    band = (movement >= max(32.0, 0.82 * sustained)) & (movement <= sustained + 12.0)
    if band.sum() < 3:
        raise SignalError("insufficient dwell")
    offsets = np.stack((x[band], y[band]), 1)
    h, v = np.median(offsets, axis=0)
    if offsets.std(axis=0).max() > 12:
        raise SignalError("unstable direction")
    if min(abs(h), abs(v)) > 0.58 * max(abs(h), abs(v)):
        raise SignalError("ambiguous direction")
    return ("right" if h > 0 else "left") if abs(h) > abs(v) else ("up" if v > 0 else "down")


@dataclass(frozen=True)
class Packet:
    sender: str
    epoch: int
    tag: str
    value: str


class Channel:
    """A round's inbox is not shared state. B has no inbox and C no send path."""

    routes = {
        ("A", "code"): "C",
        ("A", "done"): "C",
        ("A", "ask"): "C",
        ("A", "ack"): "C",
        ("B", "cap"): "C",
        ("B", "lamp"): "C",
        ("B", "echo"): "C",
        ("B", "repeat"): "C",
        ("B", "move"): "A",
        ("B", "request"): "A",
        ("B", "slot"): "A",
        ("B", "layout"): "A",
    }

    def __init__(self, sim):
        self.sim = sim
        self.epoch = 0
        self.mail = {"A": {}, "C": {}}
        self.block = None
        self.nsent = 0

    def clear(self):
        self.epoch += 1
        self.mail = {"A": {}, "C": {}}
        self.sim.seq_no = self.epoch

    def send(self, sender, tag, value):
        if (sender, tag) not in self.routes:
            raise PermissionError((sender, tag))
        if len(str(value)) > 8:
            raise ValueError("oversize radio packet")
        choices = {
            "slot": "1 2 3 4",
            "cap": "red green blue yellow",
            "lamp": "red green blue yellow",
            "layout": "left middle",
            "code": "1 2 3 4 5 6 7 8 9",
            "ask": "repeat",
            "repeat": "again",
            "request": "refresh",
            "done": "0 1 2 3 4",
            "move": "up down left right",
            "ack": "up down left right",
            "echo": "up down left right",
        }
        if str(value) not in choices[tag].split():
            raise ValueError("outside role vocabulary")
        dest = self.routes[(sender, tag)]
        s = self.sim
        self.nsent += 1
        s.hold(0.125 + s.game.layout["jitter"] * (self.nsent % 3))
        masked = s.game.faults["radio"] or self.block == tag
        p = Packet(sender, self.epoch, tag, str(value))
        if not masked:
            self.mail[dest][tag] = p
        s.message = f"{sender} > {dest}  {tag.upper()}  {value}"
        s.report[sender] = tag + ":" + str(value)
        s.game.tell(
            "masked" if masked else "message",
            sender=sender,
            to=dest,
            tag=tag,
            value=p.value,
            epoch=p.epoch,
        )

    def take(self, recipient, tag):
        if recipient not in self.mail:
            raise PermissionError(recipient)
        p = self.mail[recipient].pop(tag)
        if p.epoch != self.epoch:
            raise SignalError("stale")
        return p.value

    def hear(self, recipient, tag):
        try:
            return self.take(recipient, tag)
        except KeyError:
            return None


class Reader:
    """C observes the printed codebook on each lookup. No text output."""

    def __init__(self):
        self.intent = None
        self.pose = "read"

    def look(self, frame, mode, bus):
        self.intent = None
        card = read_chart.read(frame)
        if mode == "color":
            color = bus.hear("C", "cap")
            if color is not None:
                self.intent = card["manual_color"][color]
        else:
            num, color = bus.hear("C", "code"), bus.hear("C", "lamp")
            if color is not None and num is not None:
                self.intent = card["manual_dir"][num][color]

    def wait_for_operator(self, sim):
        # No chatter reaches the observer. The reader calls for a repeat
        # if only a request arrives, or no acknowledgement arrives in time.
        if sim.bus.hear("C", "ack") is not None:
            return
        sim.hold(0.43)
        request = sim.bus.hear("C", "ask")
        self.intent = None
        sim.game.tell("no_ack", epoch=sim.seq_no, request_heard=request is not None)

    def show(self, sim, confirm=False):
        # The intent is private to C and the world actuator, not available to B.
        if confirm:
            yes = self.intent is not None and sim.bus.hear("C", "echo") == self.intent
            gesture = "yes" if yes else "again"
        else:
            gesture = self.intent or "again"
        return physical_signal(sim, gesture, confirm)


class Observer:
    def __init__(self):
        self.caps = None
        self.mirror_axes = False

    def panel(self, sim, first):
        rgb = read_panel.observer_view(sim.camera("station"), sim.mixed)
        if first:
            self.swap, self.caps = read_panel.read_insert(rgb, sim.mixed)
        else:
            try:
                return read_panel.read_light(rgb, sim.mixed)
            except read_panel.ObscuredPanel:
                if not sim.mixed:
                    raise
                error = read_panel.bearing(rgb)
                if error is None:
                    raise
                # A new bearing fixes the local wheel estimate, never the chassis.
                sim.correct_view(error)
                rgb = read_panel.observer_view(sim.camera("station"), True)
                return read_panel.read_light(rgb, True)

    def decode(self, track):
        token = decode_track(track)
        if self.mirror_axes:
            token = {"left": "right", "right": "left"}.get(token, token)
        return token

    def lamp_off(self, sim):
        # The same warning is exposed in B’s instrument strip and in the HUD.
        return sim.warning("lamp")

    def noise(self, sim):
        return sim.warning("radio")


def physical_signal(s, direction, confirm=False):
    """B must see all samples. The trajectory is generated by joints and contact."""
    s.set("C", "Check the relay" if confirm else "Signal the reader response")
    s.gesture = direction
    s.report["C"] = "gesture:" + direction
    s.game.tell("sign_begin", motion=direction, epoch=s.seq_no, check=confirm)
    start = s.step
    samples = []

    def watch():
        if (s.step - start) % 10 == 0:
            samples.append((round(s.d.time, 6), s.camera("relay")))

    watch()
    s.watcher = watch
    try:
        dur = 0.46 if s.mixed else 0.375
        if direction == "yes":
            for _ in range(2):
                s.sign("check", 0.31)
                s.hold(0.114)
                s.sign("centre", 0.30)
                s.hold(0.12)
        else:
            s.sign("left" if direction == "again" else direction, dur)
            s.hold(0.24)
            if direction == "again":
                s.sign("right", dur * 1.52)
            else:
                s.hold(0.09)
            s.hold(0.16)
            s.sign("centre", dur)
        s.hold(0.22)
    finally:
        s.watcher = None
    s.gesture = "rest"
    s.game.tell("sign_end", epoch=s.seq_no, check=confirm)
    return samples


class Team:
    def __init__(self, sim):
        self.sim = sim
        self.bus = sim.bus = Channel(sim)
        self.reader = Reader()
        self.observer = Observer()
        self.maintenance = True
        self.no_vision = False
        self.wrong_frame = False
        self.no_echo = False
        self.parked = False
        self.power_restore = True
        self.no_reader = False
        self.selected = None

    def prepare(self, tag):
        s = self.sim
        s.step_name = tag
        s.free_hand()
        s.a_lock = True

    def release(self):
        self.sim.a_lock = False

    def begin(self):
        s = self.sim
        s.open()
        if not s.game.opened:
            raise SignalError("cover did not clear")
        s.auto = self.maintenance
        s.set("A", "Clear the sightline")
        s.move("A", PARK["A"], 0.59)
        s.set("B", "Read the four color caps")
        s.look("panel")
        self.observer.panel(s, True)
        self.bus.send("B", "layout", "middle" if self.observer.swap else "left")
        s.select_insert(self.bus.take("A", "layout") == "middle")
        s.game.tell("scan", slots=self.observer.caps)
        s.set("C", "Inspect the private chart")
        s.sign("read", 0.78)
        s.hold(0.15)

    def _fix(self, kind):
        s = self.sim
        if not self.power_restore:
            return
        s.game.tell("response", device=kind, epoch=s.seq_no)
        s.recover(kind)

    def _ready(self):
        s = self.sim
        if self.observer.lamp_off(s):
            self._fix("lamp")
            if self.observer.noise(s):
                self._fix("radio")
            if self.observer.lamp_off(s):
                s.hold(0.45)
            return False
        return True

    def _gesture(self, check=False):
        s = self.sim
        for attempt in range(3):
            timestamps, frames = zip(*self.reader.show(s, check))
            try:
                if self.no_vision:
                    frames = [np.zeros_like(f) for f in frames]
                if self.wrong_frame:
                    frames = [np.ascontiguousarray(f[:, ::-1]) for f in frames]
                samples = np.array([centroid(f) for f in frames])
                token = self.observer.decode(samples)
                track_id = len(s.cuff_tracks)
                s.cuff_tracks.append(samples.tolist())
                s.game.tell(
                    "seen",
                    motion=token,
                    check=check,
                    epoch=s.seq_no,
                    calibrated=self.observer.mirror_axes,
                    track_id=track_id,
                    times=timestamps,
                )
                return token
            except SignalError as e:
                s.game.tell("unclear", reason=str(e), epoch=s.seq_no)
                self.bus.send("B", "repeat", "again")
                s.hold(0.35)
        return None

    def request(self, slot=None):
        s = self.sim
        mode = "color" if slot is not None else "direction"
        while not s.game.over:
            if not self._ready():
                continue
            self.bus.clear()
            s.step_name = (
                "S" + str(slot + 1) if slot is not None else "D" + str(s.game.direction + 1)
            )
            if slot is None:
                self.prepare(s.step_name)
                s.set("A", "Get close to the dots")
                n = s.cue()
                if n is None:
                    s.hold(0.14)
                    n = s.cue()
                if n is not None:
                    self.bus.send("A", "code", n)
                s.move("A", PARK["A"], 0.64)
                self.release()
                s.set("B", "Turn to the active lamp")
                s.look("panel")
                if not self._ready():
                    continue
                try:
                    color = self.observer.panel(s, False)
                except read_panel.ObscuredPanel as e:
                    s.game.tell("occlusion", reason=str(e))
                    s.hold(0.32)
                    continue
                self.bus.send("B", "lamp", color)
            else:
                s.set("B", "Call out the slot and color")
                self.bus.send("B", "slot", slot + 1)
                self.bus.send("B", "cap", self.observer.caps[slot])
            s.set("C", "Look up both reports" if slot is None else "Check the color chart")
            if s.corner != self.reader.pose:
                s.sign(self.reader.pose, 0.84 if s.mixed else 0.45)
            s.hold(0.15)
            for attempt in range(2):
                card = s.camera("reader")
                if self.no_reader or not s.facing_chart():
                    card = np.zeros_like(card)
                try:
                    self.reader.look(card, mode, self.bus)
                    s.game.tell(
                        "lookup",
                        module=mode,
                        epoch=s.seq_no,
                        complete=self.reader.intent is not None,
                    )
                    break
                except read_chart.UnreadableCard as e:
                    s.game.tell("obscured", reason=str(e), epoch=s.seq_no)
                    if attempt or not s.mixed or self.reader.pose == "clear":
                        break
                    s.set("C", "Withdraw the hand from the chart")
                    self.reader.pose = "clear"
                    s.sign("clear", 0.68)
                    s.hold(0.13)
            s.set("B", "Turn to the reader")
            if s.current_pose != "signal" and not self.parked:
                s.look("signal")
            s.sign("centre", 0.78 if s.mixed else 0.46)
            s.hold(0.17)
            answer = self._gesture()
            if answer in ("again", None):
                self.retry("missing")
                continue
            s.set("B", "Repeat the observed direction")
            if not self.no_echo:
                self.bus.send("B", "echo", answer)
                decision = self._gesture(True)
                if decision != "yes":
                    if (
                        answer in ("left", "right")
                        and decision == "again"
                        and not self.observer.noise(s)
                        and not self.observer.lamp_off(s)
                    ):
                        # A rejected echo prompts a reorientation to the console frame.
                        self.observer.mirror_axes = not self.observer.mirror_axes
                        s.game.tell("reorient", epoch=s.seq_no)
                    self.retry("echo")
                    continue
            s.set("B", "Pass a confirmed direction")
            self.bus.send("B", "move", answer)
            move = self.bus.hear("A", "move")
            if slot is not None:
                current = self.bus.hear("A", "slot")
                if current is None:
                    move = None
                else:
                    self.selected = int(current) - 1
            if not move:
                # B cannot hear the operator's request. Only C can flag missing
                # receipt by waving. B must look at C before asking A again.
                self.bus.send("A", "ask", "repeat")
                self.reader.wait_for_operator(s)
                self._gesture()
                self.retry("not_heard")
                continue
            self.bus.send("A", "ack", move)
            return move

    def retry(self, reason):
        s = self.sim
        s.game.tell("recheck", reason=reason, epoch=s.seq_no)
        if self.observer.lamp_off(s):
            self._fix("lamp")
        if self.observer.noise(s):
            self._fix("radio")
        self.bus.clear()
        self.bus.send("B", "request", "refresh")
        s.hold(0.3)
