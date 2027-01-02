from env.move import Move, ready, ROWS, END
from policies.plans import play
from env.verify import verify
import numpy as np


def test(parallel):
    e = Move()
    for wrong in [{0: (0,)}, {1: (1,)}, {0: (0, 0)}, {2: (0, 1)}, {2: (0,), 3: (0,)}]:
        try:
            e.job(wrong)
        except AssertionError:
            pass
        else:
            raise RuntimeError("illegal assignment accepted")
        assert e.t == 0
    events, duration = play(e, "parallel" if parallel else "serial")
    for i, y in enumerate(ROWS):
        b = e.d.body("table" + str(i))
        assert np.linalg.norm(b.xpos - [END, y, 0.781]) < 0.025
        assert np.linalg.norm(b.cvel) < 0.01
        assert abs(b.xquat[0]) > 0.999
    from env.move import smooth

    assert not smooth(e.before) and smooth(e.after)
    assert e.cloth.gap < 0.04
    assert sorted(i for _, _, load in e.passages for i in load) == list(range(5))
    assert 0.002 < e.min_clearance < 0.1
    assert e.err < 0.06
    return duration


if __name__ == "__main__":
    verify()
    a, b = test(True), test(False)
    assert a < b
    print(f"Parallel {a:.3f} s, serial {b:.3f} s, saved {(b - a) / b:.1%}")
