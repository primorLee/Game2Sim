"""Keep rule tests available on standard-library-only runners."""
from importlib.util import find_spec
from unittest import skipUnless

missing = [name for name in ("numpy", "mujoco", "PIL") if find_spec(name) is None]
requires_simulator = skipUnless(not missing, "Missing simulation dependencies: " + ", ".join(missing))
