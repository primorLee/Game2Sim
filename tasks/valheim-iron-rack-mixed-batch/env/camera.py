"""Lazy, per-trial Cycles renderer. The observation path never steps the simulator."""

import json
import os
import shutil
import subprocess
import tempfile
from collections import deque
from pathlib import Path

import mujoco as mj
import numpy as np
from PIL import Image

from .export import geometry, transforms_for
from .hearth import TASK


class Camera:
    def __init__(self, model, width=960, samples=8):
        executable = (
            os.getenv("BLENDER")
            or shutil.which("blender")
            or TASK / "downloads" / "blender" / "blender"
        )
        self.tmp = tempfile.TemporaryDirectory(prefix="robot-rgb-")
        self.folder = Path(self.tmp.name)
        self.scratch = mj.MjData(model)
        self.meta = geometry(model, self.folder)
        cmd = [
            str(executable),
            "-b",
            "--python-exit-code",
            "1",
            "-P",
            str(TASK / "env" / "camera_worker.py"),
            "--",
            str(self.folder),
            str(width),
            str(samples),
        ]
        try:
            self.process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
        except OSError:
            self.tmp.cleanup()
            raise

    def capture(self, model, data, states=None):
        # mj_forward changes derived fields and solver state, so work on a copy.
        self.scratch.qpos[:] = data.qpos
        pose = transforms_for(model, self.scratch, self.meta)
        np.save(self.folder / "frame.npy", pose)
        stream = self.process
        stream.stdin.write((json.dumps(states) + "\n").encode())
        stream.stdin.flush()
        notes = deque(maxlen=12)
        for line in stream.stdout:
            if line.strip() == b"FRAME_COMPLETE":
                with Image.open(self.folder / "head.png") as src:
                    return np.asarray(src.convert("RGB")).copy()
            notes.append(line.decode(errors="replace"))
        raise RuntimeError("The observation renderer stopped.\n" + "".join(notes))

    def close(self):
        if self.process.stdin and not self.process.stdin.closed:
            self.process.stdin.close()
            self.process.stdin = None
        try:
            self.process.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.communicate()
        finally:
            self.tmp.cleanup()
