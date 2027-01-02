"""Finds the number of the first good draw for many seeds, with the search of fast_draw.c, and writes them into env/draws.json.

    python fast_draw.py 0-9 300-499      # needs a C compiler. No trial needs it

A level does not need this: env/layout.py finds every puzzle by itself. But in Python that takes minutes for some seeds, and here about a second.
"""

import ctypes
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from env import layout as lay
from env.habits import DROPPED, FEATURES

HERE = Path(__file__).resolve().parent


class Habit(ctypes.Structure):
    _fields_ = [(name, ctypes.c_int) for name in ("kind", "a", "b", "c", "second", "sign")]


def as_habits(habits):
    """The habits of env/habits.py, as fast_draw.c wants them."""
    out = (Habit * len(habits))()
    for to, (first, second) in zip(out, habits):
        if first is not None:
            to.kind, to.a, to.b, to.c = (2, *first) if len(first) == 3 else (first[1], FEATURES.index(first[0]), 0, 0)
        if second is not None:
            to.second, to.sign = FEATURES.index(second[0]), second[1]
    return out


def built():
    """The compiled search."""
    with tempfile.TemporaryDirectory() as place:
        made = Path(place) / "fast_draw.so"
        subprocess.run(["cc", "-O2", "-shared", "-fPIC", "-o", str(made), str(HERE / "fast_draw.c"), "-lm"], check=True)
        code = ctypes.CDLL(str(made))
    code.first_good.restype = ctypes.c_int64
    code.first_good.argtypes = [ctypes.c_uint64, ctypes.c_int64, ctypes.c_int64, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
    code.chances.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
    return code


def first_good(code, seed, begin=0, most=2**40):
    """The number of the first good draw of this seed, or -1."""
    wrong = lay.wrong_order(seed)
    return code.first_good(seed, begin, most, lay.VERSION, (ctypes.c_int * 3)(*wrong), as_habits(DROPPED[wrong]), len(DROPPED[wrong]))


def main():
    known, code = lay.known(), built()
    for words in sys.argv[1:]:
        low, _, high = words.partition("-")
        for seed in range(int(low), int(high or low) + 1):
            if str(seed) not in known:
                known[str(seed)] = first_good(code, seed)
                lay.DRAWS.write_text(json.dumps(known, separators=(",", ":")), encoding="utf-8")
                print(seed, known[str(seed)], flush=True)


if __name__ == "__main__":
    main()
