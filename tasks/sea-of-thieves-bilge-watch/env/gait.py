"""Frozen Unitree 29-joint velocity policy. No game variables enter the network."""

import hashlib
import os
from collections import deque
from pathlib import Path

import numpy as np
import onnxruntime as ort

from .body import BASE, ROBOT

DIGEST = "610c27e463a8f666aa50a06346678c00b4df3859f10b54bcc1f817c28251406f"


class Gait:
    def __init__(self):
        file = Path(os.environ.get("G1_POLICY", BASE / "downloads/policy.onnx"))
        data = file.read_bytes()
        if hashlib.sha256(data).hexdigest() != DIGEST:
            raise ValueError("Expected the pinned Unitree controller")
        opt = ort.SessionOptions()
        opt.intra_op_num_threads = opt.inter_op_num_threads = 1
        self.session = ort.InferenceSession(data, opt, providers=["CPUExecutionProvider"])
        self.idx = np.array(ROBOT["indices"])
        self.home = np.array(ROBOT["home"][:29])
        self.a = np.zeros(29)
        self.history = deque(maxlen=5)

    def update(self, w, gravity, cmd, q, dq):
        # Both arms have their own position controllers. Only those 14
        # encoder channels are neutral in the fixed locomotion observation.
        # Actual torso motion, floor response and other joints still feed back.
        offsets = q[:29] - self.home
        speeds = dq[:29].copy()
        offsets[15:29] = 0.0
        speeds[15:29] = 0.0
        terms = (
            w * 0.2,
            gravity,
            np.array(cmd),
            offsets[self.idx],
            speeds[self.idx] * 0.05,
            self.a,
        )
        if not self.history:
            self.history.extend([terms] * 4)
        self.history.append(terms)
        obs = np.concatenate([np.concatenate(t) for t in zip(*self.history)])
        self.a = self.session.run(None, {"obs": obs[None].astype(np.float32)})[0][0]
        return self.home + 0.25 * self.a[np.argsort(self.idx)]
