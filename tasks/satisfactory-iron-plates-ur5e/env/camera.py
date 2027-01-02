"""Host each live Replicator capture in its own Kit process.

Replicator owns the current stage in its process. Replacing that stage while
PhysX is stepping another stage can invalidate the active simulation.
"""

import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from env.kit import HEIGHT, QUALITY, WIDTH, WORKER_ENV


def snapshot_rgb(seed, frame, view):
    import numpy as np

    if view not in ("sensor", "wrist"):
        raise ValueError(view)
    with TemporaryDirectory(prefix="iron-camera-") as bucket:
        path = Path(bucket)
        (path / "input.json").write_text(
            json.dumps([int(seed), frame, view], allow_nan=False)
        )
        subprocess.run(
            [sys.executable, "-m", "env.camera", str(path)],
            env=WORKER_ENV,
            cwd=Path(__file__).resolve().parents[1],
            check=True,
        )
        if json.loads((path / "settings.json").read_text()) != QUALITY:
            raise RuntimeError("Unexpected live image settings")
        rgb = np.load(path / "image.npy", allow_pickle=False)
        if rgb.shape != (HEIGHT, WIDTH, 3) or rgb.dtype != np.uint8:
            raise RuntimeError("Invalid live image")
        return rgb


def capture(path):
    from env.capture import observe

    seed, frame, view = json.loads((path / "input.json").read_text())
    rgb, settings = observe(seed, frame, view)
    import numpy as np

    np.save(path / "image.npy", rgb, allow_pickle=False)
    (path / "settings.json").write_text(json.dumps(settings))


if __name__ == "__main__":
    capture(Path(sys.argv[1]))
