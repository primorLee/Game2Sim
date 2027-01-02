"""Record the full generalized state at 20 Hz. Forward kinematics gives the camera and body poses."""

import gzip
import json
from pathlib import Path


class Record:
    def __init__(self, directory, condition, seed):
        Path(directory).mkdir(exist_ok=True, parents=True)
        self.file = gzip.open(
            Path(directory) / f"{condition}-{seed}.jsonl.gz", "xt", compresslevel=1
        )
        self.at = 0
        self.index = 0

    def __call__(self, robot):
        g, d = robot.game, robot.d
        if g.seconds + 1.0e-7 < self.at and not g.over and self.index == len(g.events):
            return
        if g.seconds + 1.0e-7 >= self.at:
            self.at += 0.05
        c = d.contact
        pairs = [
            [int(a), int(b), round(float(d.efc_force[i]), 6)]
            for (a, b), i in zip(c.geom, c.efc_address)
            if i >= 0
        ]
        line = dict(
            t=g.seconds,
            action=robot.action,
            q=d.qpos.tolist(),
            dq=d.qvel.tolist(),
            act=d.ctrl.tolist(),
            contacts=pairs,
            held=[
                int(x)
                for x in range(6)
                if all((x, f) in robot.contacts for f in robot.fingers)
            ],
            score=g.score,
            events=g.events[self.index :],
        )
        self.index = len(g.events)
        self.file.write(json.dumps(line, separators=(",", ":")) + "\n")

    def close(self):
        self.file.close()
