"""The way in for a model, with pictures from the renderer that also draws the videos.

    python tools/play.py <seed>

Reads the same calls and gives the same answers as env/tools.py. Needs what tools/picture.py needs.
"""

import os
import sys
from pathlib import Path

import numpy as np

FOLDER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FOLDER))

from env import tools  # noqa: E402
from tools.picture import Painter  # noqa: E402


class Seeing(tools.Tools):
    def eye(self):
        if self._renderer is None:
            self._renderer = Painter(self.seed)
        return np.asarray(self._renderer.draw(self.world.d.qpos, self.world._stages(), self.world._dirt()))


if __name__ == "__main__":
    answers = os.dup(1)
    os.dup2(2, 1)  # the renderer writes about itself to the standard output, where a reader expects one line of JSON for every call
    sys.stdout = os.fdopen(answers, "w")
    Seeing.seed = int(sys.argv[1])
    tools.Tools = Seeing  # main() makes its tools from this name
    tools.main(*sys.argv[1:])
