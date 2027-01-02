"""Render both independent players from the task folder at 128 samples per pixel."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from env import kit, movie

if __name__ == "__main__":
    kit.QUALITY.update(
        {
            "pathtracing/totalSpp": 128,
            "pathtracing/clampSpp": 128,
            "pathtracing/optixDenoiser/enabled": True,
        }
    )
    sys.argv.extend(["--height", "720", "--fps", "1", "--speed", "8"])
    movie.main()
