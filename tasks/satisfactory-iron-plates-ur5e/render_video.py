"""Export submission footage at 720p with 128 path samples per pixel.

These settings apply to this export process alone. The physics, recorded scene,
camera transforms and 4K still settings are unchanged.
"""

import sys

from env import kit, movie

if __name__ == "__main__":
    kit.QUALITY.update(
        {
            "pathtracing/totalSpp": 128,
            "pathtracing/clampSpp": 128,
            "pathtracing/optixDenoiser/enabled": True,
        }
    )
    sys.argv.extend(["--height", "720", "--fps", "3", "--speed", "8"])
    movie.main()
