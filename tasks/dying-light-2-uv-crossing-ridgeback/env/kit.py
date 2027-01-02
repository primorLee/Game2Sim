"""Start Isaac Sim's packaged PhysX and tensor extensions without the RTX renderer."""

import os
from pathlib import Path

_app = None


def boot():
    global _app
    if _app is None:
        import atexit

        from isaacsim import AppFramework

        root = Path(os.environ["ISAAC_PATH"])
        opts = [
            "--empty",
            "--no-window",
            "--/app/asyncRendering=false",
            "--/app/fastShutdown=true",
            "--/app/extensions/registryEnabled=false",
            "--/app/enableStdoutOutput=false",
            "--/log/level=error",
        ]
        for path in ["exts", "extscache", "extsPhysics", "kit/exts", "kit/extscore"]:
            opts += ["--ext-folder", str(root / path)]
        for ext in ["omni.physx", "omni.physics.tensors", "omni.physx.tensors"]:
            opts += ["--enable", ext]
        _app = AppFramework("uv_crossing", opts)
        atexit.register(stop)
        for _ in range(2):
            _app.update()
        import carb
        from omni.physx.bindings._physx import SETTING_NUM_THREADS

        carb.settings.get_settings().set(SETTING_NUM_THREADS, 0)
    return _app


def stop():
    global _app
    if _app is not None:
        _app.close()
        _app = None
