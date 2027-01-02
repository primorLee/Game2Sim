"""Assignment and quilt acceptance rules, independent of the simulator."""


def ready(i, who):
    return len(set(who)) == len(who) == (2 if i < 2 else 1) and set(who) <= {0, 1}


def smooth(stats):
    return (
        stats["coverage"] >= 0.90
        and stats["wrinkle_mm"] < 2
        and stats["alignment_mm"] < 40
        and stats["height_mm"] < 30
        and all(p[0] < 4.12 for p in stats["corners"])
    )
