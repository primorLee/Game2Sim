"""Kit probes start fresh processes, even when discovery is deliberately run with -S."""

import subprocess
import sys
from importlib.util import find_spec

ISAAC = find_spec("isaaclab") is not None
if not ISAAC and sys.flags.no_site:
    ISAAC = (
        subprocess.run(
            [
                sys.executable,
                "-c",
                "from importlib.util import find_spec; raise SystemExit(find_spec('isaaclab') is None)",
            ],
            check=False,
        ).returncode
        == 0
    )
