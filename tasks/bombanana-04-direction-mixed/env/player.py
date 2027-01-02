"""Bounded tools for model-authored schedules.

No task planner is called here. This is a capability split for reviewed scripts,
not an execution sandbox. Never pass the team object to an untrusted model.
The A/B/C ownership contracts are in results/models/PLAYER.md.
"""

from . import read_chart, read_panel
from .relay import SignalError, centroid, decode_track, physical_signal
from .scene import PARK
import numpy as np


class Pad:
    """Physical actions, explicit channels and sensor decoders. Time advances in Run."""

    def __init__(self, team):
        self._s = team.sim
        self._team = team
        self._bus = team.bus
        self._last = None

    def status(self):
        g = self._s.game
        return dict(
            clock=round(g.clock, 2),
            colors=g.color,
            directions=g.direction,
            strikes=g.strikes,
            open=g.opened,
        )

    def wait(self, seconds):
        self._s.hold(max(0.01, min(1.0, float(seconds))))

    def clear(self):
        self._bus.clear()
        self._last = None

    def send(self, sender, tag, value):
        self._bus.send(sender, tag, value)

    def hear(self, recipient, tag):
        return self._bus.hear(recipient, tag)

    def image(self, role):
        s = self._s
        if role == "A":
            return s.camera("wrist")
        if role == "B":
            if s.current_pose == "panel":
                return read_panel.observer_view(s.camera("station"), s.mixed)
            return s.camera("relay")
        if role == "C":
            return s.camera("reader") if s.facing_chart() else None
        raise ValueError("Unknown role")

    def meter(self):
        return self._s.gauge()

    def busy(self):
        return bool(self._s.pending)

    def service(self, background=False):
        if background:
            self._s.queue_return()
        else:
            self._s.free_hand()
            self._s.service()

    def open(self):
        self._s.open()

    def park(self):
        self._s.set("A", "Clear the sightline")
        self._s.move("A", PARK["A"], 0.69)

    def mount(self, layout):
        if layout not in ("left", "middle"):
            raise ValueError("Unknown mounting")
        self._s.select_insert(layout == "middle")

    def probe(self):
        s = self._s
        s.step_name = "D" + str(s.game.direction + 1)
        s.set("A", "Get close to the dots")
        value = s.cue()
        return None if value is None else str(value)

    def slide(self, slot, direction):
        if int(slot) not in range(1, 5) or direction not in ("up", "down"):
            raise ValueError("Invalid slider input")
        self._s.step_name = "S" + str(slot)
        self._s.bank(int(slot) - 1, direction)

    def press(self, direction):
        if direction not in ("up", "down", "left", "right"):
            raise ValueError("Invalid direction input")
        self._s.step_name = "D" + str(self._s.game.direction + 1)
        self._s.press(direction)

    def look(self, view):
        if view not in ("panel", "signal"):
            raise ValueError("Unknown viewpoint")
        s = self._s
        s.set("B", "Turn to the reader" if view == "signal" else "Turn to the active lamp")
        s.look(view)

    def caps(self):
        if self._s.current_pose != "panel":
            return None
        self._s.set("B", "Read the four color caps")
        try:
            swap, caps = read_panel.read_insert(self.image("B"), self._s.mixed)
        except read_panel.ObscuredPanel:
            return None
        self._s.game.tell("scan", slots=caps)
        return ("middle" if swap else "left"), list(caps)

    def lamp(self):
        if self._s.current_pose != "panel" or self._s.warning("lamp"):
            return None
        try:
            return self._team.observer.panel(self._s, False)
        except read_panel.ObscuredPanel:
            return None

    def warnings(self):
        return self._s.warning("lamp"), self._s.warning("radio")

    def repair(self, device):
        if device not in ("lamp", "radio"):
            raise ValueError("Unknown device")
        self._s.game.tell("response", device=device, epoch=self._s.seq_no)
        self._s.recover(device)

    def page(self, clear=False):
        s = self._s
        s.set("C", "Withdraw the hand from the chart" if clear else "Inspect the private chart")
        pose = "clear" if clear and s.mixed else "read"
        s.sign(pose, 0.84 if s.mixed else 0.46)
        s.hold(0.15)
        rgb = self.image("C")
        if rgb is None:
            return None
        try:
            return read_chart.read(rgb)
        except read_chart.UnreadableCard as e:
            s.game.tell("obscured", reason=str(e), epoch=s.seq_no)
            return None

    def show(self, word):
        if word not in ("left", "right", "up", "down", "yes", "again"):
            raise ValueError("Invalid sign")
        s = self._s
        check = word == "yes"
        s.sign("centre", 0.78 if s.mixed else 0.46)
        s.hold(0.17)
        self._last = None
        samples = physical_signal(s, word, check)
        if s.current_pose == "signal":
            # B has a time series of RGB exposures, never C's token.
            self._last = samples

    def seen(self):
        if self._last is None:
            return None
        samples, self._last = self._last, None
        times, frames = zip(*samples)
        s = self._s
        try:
            track = np.array([centroid(frame) for frame in frames])
            decoded = decode_track(track)
        except SignalError as e:
            s.game.tell("unclear", reason=str(e), epoch=s.seq_no)
            return None
        idx = len(s.cuff_tracks)
        s.cuff_tracks.append(track.tolist())
        s.game.tell(
            "seen",
            motion=decoded,
            check=decoded == "yes",
            epoch=s.seq_no,
            calibrated=False,
            track_id=idx,
            times=times,
        )
        return decoded
