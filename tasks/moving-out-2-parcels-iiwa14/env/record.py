"""Optional, non-interactive 20 Hz recording. The controller cannot read the log."""

import gzip
import json
from contextlib import contextmanager
from pathlib import Path


class Tape:
    @classmethod
    @contextmanager
    def recording(cls, plan, seed, off):
        out = Path(__file__).resolve().parents[1] / "recordings"
        out.mkdir(exist_ok=True)
        if not all(str(s).replace("_", "").isalnum() for s in [plan, seed, *off]):
            raise ValueError("invalid record name")
        with gzip.open(
            out / ("-".join(map(str, [plan, seed, *off])) + ".jsonl.gz"),
            "wt",
            encoding="utf8",
            compresslevel=3,
        ) as stream:
            tape = cls()
            tape.file = stream
            tape.cursor = 0
            yield tape

    def write(self, record):
        self.file.write(json.dumps(record, separators=(",", ":")) + "\n")

    def __call__(self, s):
        g = s.g
        if g.tick % 5 and g.end == "playing":
            return
        m, d = s.m, s.d
        if not g.tick:
            self.write(
                {
                    "layout": s.card,
                    "bodies": [m.body(i).name for i in range(m.nbody)],
                    "joints": [m.joint(i).name for i in range(m.njnt)],
                    "cameras": [m.camera(i).name for i in range(m.ncam)],
                    "hz": 20,
                }
            )
        contacts = []
        pads = [set(), set()]
        for i, (a, b) in enumerate(d.contact.geom):
            addr = d.contact.efc_address[i]
            force = round(float(d.efc_force[addr]), 4) if addr >= 0 else 0
            contacts.append(
                [int(a), int(b), force, *d.contact.pos[i].round(5).tolist()]
            )
            if force > 0.005:
                for u, v in [(a, b), (b, a)]:
                    hand = m.body(m.geom_bodyid[u]).name
                    if hand in ("jaw0", "jaw1"):
                        pads[int(hand[-1])].add(m.body(m.geom_bodyid[v]).name)
        self.write(
            {
                "tick": g.tick,
                "q": d.qpos.round(7).tolist(),
                "v": d.qvel.round(6).tolist(),
                "ctrl": d.ctrl.round(7).tolist(),
                "body": d.xpos.round(5).tolist(),
                "quat": d.xquat.round(5).tolist(),
                "camera": d.cam_xpos.round(5).tolist(),
                "axes": d.cam_xmat.round(5).tolist(),
                "contacts": contacts,
                "held": sorted(pads[0] & pads[1]),
                "score": g.score(),
                "progress": g.progress(),
                "status": g.end,
                "action": s.action,
                "events": g.events[self.cursor :],
                "stock": s.display()["inventory"],
            }
        )
        self.cursor = len(g.events)
