"""Starts Isaac Sim. This has to happen before anything else from Isaac is imported."""

from __future__ import annotations

import atexit
import getpass
import os
import signal
import sys
import tempfile
from pathlib import Path

# The renderer that follows light has to be asked for before the app starts, see haul.isaac.sim.LOOK
NEWER = "--/persistent/rtx/modes/rt2/enabled=true --/rtx-transient/rt2Enabled=true --/rtx/rendermode=RealTimePathTracing"
# Isaac Sim keeps settings like that one for its next start, in one file for everything that uses the same installation. Ours go
# to a file of our own, so that other programs draw as they did before.
KEPT = Path(tempfile.gettempdir()) / f"haul-{getpass.getuser()}" / "user.config.json"

_app = None
_status = 0


def launch(pictures: bool = True):
    """The running app; started on first use, without a window. Without `pictures` it leaves the
    whole renderer out, which starts sooner and leaves the graphics card alone."""
    global _app
    if _app is None:
        from isaaclab.app import AppLauncher

        KEPT.parent.mkdir(exist_ok=True)
        arguments, sys.argv = sys.argv, sys.argv[:1]  # Isaac Sim would try to read ours
        try:
            # One house is simulated faster on the processor, and faster still with few threads.
            # Pictures use the graphics card all the same. Without the second limit every process
            # starts as many threads as the whole machine has, and they get in each other's way.
            _app = AppLauncher(
                headless=True,
                enable_cameras=pictures,
                device="cpu",
                kit_args=f"--/app/userConfigPath={KEPT} --/plugins/omni.tbb.globalcontrol/maxThreadCount=2 --/plugins/carb.tasking.plugin/threadCount=6 " + (NEWER if pictures else ""),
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
