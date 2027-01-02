"""Writes what can be touched of the drawn yard into env/solids.py, so that the simulated world needs neither the scans nor a graphics card: python -m pilot.solids

The yard is the same for every seed, apart from the wall, the stakes, and the chest with the wood, which env/world.py builds itself.
"""
import json
from pathlib import Path

from env.layout import layout
from env.real import Yard


def solids():
    return Yard(layout(0)).solid


if __name__ == "__main__":
    rows = solids()
    text = '"""What can be touched of the yard, apart from the wall, the stakes, and the chest. Written by pilot/solids.py from env/real.py. Do not edit."""\n\nSOLIDS = [\n' + "".join(f"    {json.dumps(r)},\n" for r in rows) + "]\n"
    Path("env/solids.py").write_text(text, encoding="utf-8")
    print(len(rows), "shapes")
