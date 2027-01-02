"""Measures in the recordings where every panel stays after the robot drove it home: python -m pilot.panels"""
import glob
import json

import numpy as np

from env.layout import HOME_Y

if __name__ == "__main__":
    laid = home = loose = 0
    worst, sunk = 0.0, 0.0
    for path in sorted(glob.glob("recordings/*.npz")):
        if "shortcut" in path or "replay" in path:
            continue
        z = np.load(path)
        about = json.loads(str(z["about"]))
        t, q = z["t"], z["qpos"]
        place, at = {}, 0
        for name in about["joints"]:
            place[name] = at
            at += 7 if name[:4] in ("wood", "hamm") else 1  # a free body has a place and a turn
        assert at == q.shape[1]
        events = [e for e in about["events"] if e["event"] in ("laid", "driven_home")]
        laid += sum(e["event"] == "laid" for e in events)
        for e in events:
            if e["event"] == "driven_home":
                home += 1
                k = place[f"wood{e['panel']}"]
                later = q[t >= e["t"] + .5][:, k:k + 3]
                if len(later):
                    off = float(np.abs(later[:, 1] - HOME_Y).max())
                    drop = float(np.ptp(later[:, 2]))
                    worst, sunk = max(worst, off), max(sunk, drop)
                    loose += off > .005 or drop > .005
    print(f"laid {laid}, driven home {home}, loose later {loose}, farthest from home {worst * 1000:.2f} mm, moved up or down {sunk * 1000:.2f} mm")
