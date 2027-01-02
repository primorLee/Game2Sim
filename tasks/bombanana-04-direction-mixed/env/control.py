"""A synchronous joint interface for external agents and action-only replay.

Send *only* the role observation over a learning interface. Private scoring
state and the six fixture actuators are never part of its joint command vector.
"""

import json
from pathlib import Path

import numpy as np

from .interface import ports
from .relay import Team
from .runtime import End, Run


class JointSession:
    def __init__(self, seed, profile="shifted", record=False):
        cfg = json.loads((Path(__file__).resolve().parents[1] / "task.json").read_text())
        self._sim = s = Run(cfg["arm_model"], seed, "joint_replay", profile=profile, record=record)
        self._team = Team(s)
        self._ports = {r: ports(self._team, r) for r in "ABC"}
        self.motors = tuple(s.m.actuator(i).name for i in s.motor_ids)
        self.groups = {
            r: np.array([i for i, n in enumerate(self.motors) if n.startswith(r + "_")])
            for r in "ABC"
        }
        self.types = tuple(
            "rad/s"
            if n.endswith("wheel_vel")
            else "m"
            if s.m.jnt_type[s.m.actuator_trnid[i, 0]] == 2
            else "rad"
            for i, n in zip(s.motor_ids, self.motors)
        )
        self.dt = s.period
        self.done = False

    def specs(self, role):
        s = self._sim
        return [
            dict(
                name=self.motors[k],
                unit=self.types[k],
                limits=s.m.actuator_ctrlrange[s.motor_ids[k]].tolist()
                if s.m.actuator_ctrllimited[s.motor_ids[k]]
                else None,
            )
            for k in self.groups[role]
        ]

    def observe(self, role, images=True):
        if images:
            return self._ports[role][0]()
        s = self._sim
        obs = {
            "motor_positions": s.d.qpos[s.encoder_ids[self.groups[role]]].copy(),
            "clock": s.game.clock,
            "progress": (s.game.color, s.game.direction),
            "strikes": s.game.strikes,
            "status": s.game.status,
        }
        if role == "A":
            obs.update(probe_N=s.force(), meter=s.gauge())
        elif role == "B":
            obs.update(lamp_warning=s.warning("lamp"), radio_warning=s.warning("radio"))
            if s.mixed:
                obs["gyro_z_rad_s"] = float(s.d.sensor("B_gyro").data[2])
        if role != "B":
            obs["messages"] = [vars(p).copy() for p in self._team.bus.mail[role].values()]
        return obs

    def targets(self, role):
        return self._sim.d.ctrl[self._sim.motor_ids[self.groups[role]]].copy()

    def feedback(self):
        g = self._sim.game
        return g.color, g.direction, g.strikes, g.status, g.seconds

    def next_exchange(self):
        self._team.bus.clear()

    def send(self, role, tag, word):
        if self.done:
            raise RuntimeError("reset first")
        try:
            self._team.bus.send(role, tag, word)
        except End:
            self.done = True
        return self.feedback()

    def tick(self, commands):
        """Advance all three agents together by 10 ms. Unchanged controls hold."""
        if self.done:
            raise RuntimeError("reset first")
        s = self._sim
        ref = s.d.ctrl[s.motor_ids].copy()
        for r, values in commands.items():
            idx = self.groups[r]
            x = np.asarray(values, dtype=float)
            if x.shape != (len(idx),) or not np.all(np.isfinite(x)):
                raise ValueError("bad reference vector")
            ref[idx] = x
        s.d.ctrl[s.motor_ids] = ref
        try:
            s.advance()
        except End:
            self.done = True
        return self.feedback()

    def close(self, output=None):
        self._sim.finish(output)
