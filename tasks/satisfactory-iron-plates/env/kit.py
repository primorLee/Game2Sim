"""Start Kit before importing its USD bindings. No license acceptance in code."""

import atexit
import os
import sys
from functools import lru_cache

# A new interpreter must not inherit Kit changes to library search paths.
WORKER_ENV = os.environ.copy()
WIDTH, HEIGHT = 3840, 2160
SPP = 32
TOTAL = 4096
QUALITY = {
    "rendermode": "PathTracing",
    "pathtracing/spp": SPP,
    "pathtracing/totalSpp": TOTAL,
    "pathtracing/clampSpp": TOTAL,
    "pathtracing/maxBounces": 32,
    "pathtracing/maxSpecularAndTransmissionBounces": 32,
    "pathtracing/maxVolumeBounces": 64,
    "pathtracing/optixDenoiser/enabled": False,
}


@lru_cache(maxsize=1)
def start():
    from isaacsim import SimulationApp

    app = SimulationApp(
        {
            "headless": True,
            "renderer": "PathTracing",
            "sync_loads": True,
            "samples_per_pixel_per_frame": SPP,
            "max_bounces": 32,
            "max_specular_transmission_bounces": 32,
            "max_volume_bounces": 64,
            "denoiser": False,
            "multi_gpu": False,
            "limit_cpu_threads": 4,
            "disable_viewport_updates": True,
            "extra_args": [
                "--/app/asyncRendering=false",
                "--/physics/updateToUsd=false",
                "--/exts/omni.replicator.core/maxAssetLoadingTime=600.0",
                "--/rtx-transient/resourcemanager/enableTextureStreaming=false",
            ],
        }
    )
    # Kit fast shutdown otherwise reports an exit code of zero on uncaught errors.
    previous_hook = sys.excepthook
    exit_code = 0

    def report(*args):
        nonlocal exit_code
        exit_code = 1
        previous_hook(*args)

    sys.excepthook = report
    atexit.register(lambda: app.close(exit_code=exit_code))
    quality(apply=True)
    return app


def quality(apply=False):
    import carb

    settings = carb.settings.get_settings()
    if apply:
        for root in ("/rtx-defaults/", "/rtx/"):
            for key, value in QUALITY.items():
                settings.set(root + key, value)
    got = {k: settings.get("/rtx/" + k) for k in QUALITY}
    if got != QUALITY:
        raise RuntimeError(f"Render settings changed: {got}")
    return got
