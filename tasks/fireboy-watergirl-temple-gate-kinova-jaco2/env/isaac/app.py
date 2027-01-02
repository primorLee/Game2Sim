"""Adapted from Game2Sim repo-arctic-station (Apache-2.0). Starts Isaac Sim. This has to happen before anything else from Isaac is imported."""

from __future__ import annotations

import atexit
import getpass
import os
import signal
import sys
import tempfile
from pathlib import Path

# The renderer that follows light has to be asked for before the app starts, see env.isaac.sim.LOOK
NEWER = "--/persistent/rtx/modes/rt2/enabled=true --/rtx-transient/rt2Enabled=true --/rtx/rendermode=RealTimePathTracing"
# Isaac Sim keeps settings like that one for its next start, in one file for everything that uses the same installation. Ours go
# to a file of our own, so that other programs draw as they did before.
KEPT = (
    Path(tempfile.gettempdir())
    / f"temple-{getpass.getuser()}"
    / str(os.getpid())
    / "user.config.json"
)

_app = None
_status = 0


def launch(pictures: bool = False):
    """Start without a window. CPU physics needs no renderer. On shared hosts
    restrict GPU device access externally because Kit can probe CUDA on startup.
    """
    global _app
    if _app is None:
        os.environ.pop("DISPLAY", None)
        os.environ.pop("CUDA_VISIBLE_DEVICES", None)
        from isaaclab.app import AppLauncher

        gpu = int(os.environ.get("FW_RENDER_GPU", "0"))
        args = (
            f"--/app/userConfigPath={KEPT} --/plugins/omni.tbb.globalcontrol/maxThreadCount=2 "
            f"--/plugins/carb.tasking.plugin/threadCount=6 --/renderer/multiGpu/enabled=false "
            f"--/renderer/activeGpu={gpu} --/log/file={KEPT.parent / 'kit.log'}"
        )

        KEPT.parent.mkdir(exist_ok=True, parents=True)
        arguments, sys.argv = sys.argv, sys.argv[:1]  # Isaac Sim would try to read ours
        try:
            # One temple is simulated faster on the processor, and faster still with few threads.
            # Pictures use the graphics card all the same. Without the second limit every process
            # starts as many threads as the whole machine has, and they get in each other's way.
            _app = AppLauncher(
                headless=True,
                enable_cameras=pictures,
                device="cpu",
                kit_args=args + (" " + NEWER if pictures else ""),
            ).app
        finally:
            sys.argv = arguments
        import carb
        import torch

        carb.settings.get_settings().set_int("/persistent/physics/numThreads", 0)
        torch.set_num_threads(1)
        # Isaac Lab would close the app on Ctrl-C and on kill, and that hangs.
        signal.signal(signal.SIGINT, signal.default_int_handler)
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        _end_with_python()
    return _app


def leave(status: int = 0) -> None:
    """End the process at once."""
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(status)


def _end_with_python() -> None:
    """Isaac Sim hangs while Python shuts down and would keep the graphics card, so skip that.

    The exit status is right after an error and after sys.exit(), but `raise SystemExit(3)`
    cannot be told from a normal end. Call leave(3) instead.
    """
    report, exit_ = sys.excepthook, sys.exit

    def on_error(*error) -> None:
        global _status
        _status = 1
        report(*error)

    def on_exit(status=None) -> None:
        global _status
        _status = status if isinstance(status, int) else int(status is not None)
        exit_(status)

    sys.excepthook, sys.exit = on_error, on_exit
    atexit.register(lambda: leave(_status))
