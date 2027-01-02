"""Read seed 0 trials after the five temporary Player plans have run."""

import gzip
import json
import sys
from pathlib import Path

PROBES = ("air_strokes", "empty_start", "closed_hopper", "misdirect", "repeat_batch")


def audit(folder, name):
    with gzip.open(folder / f"standard-{name}-normal-0.json.gz", "rt") as f:
        trial = json.load(f)
    assert trial["plan"] == name and trial["seed"] == 0 and not trial["rule_off"]
    result = trial["result"]
    events = result["events"]
    deposits = [e["ore_id"] for e in events if e["event"] == "ore_deposited"]
    presses = [e["machine"] for e in events if e["event"] == "button_pressed"]
    names = [e["event"] for e in events]
    frames = trial["frames"]
    entered = set()
    held = set()
    for frame in frames:
        held.update(frame["held"])
        for i in range(6):
            x, y, z = frame["bodies"][f"/World/Rock{i}"][:3]
            if (x - 0.48) ** 2 + (y - 0.14) ** 2 < 0.044**2 and -0.095 < z <= 0:
                entered.add(i)
    print(
        name,
        f"{result['seconds']:.2f}s",
        "held",
        len(held),
        "inlet-sampled",
        sorted(entered),
        "accepted",
        deposits,
        "enabled",
        presses,
        "plates",
        result["source_score"],
        "end",
        names[-1],
        flush=True,
    )
    assert len(deposits) == len(set(deposits))
    assert "held_credited" not in names
    assert len(presses) == len(set(presses))
    assert names.count("ingot_produced") <= len(deposits)
    assert result["source_score"] == 2 * names.count("plates_produced")
    assert 3 * names.count("plates_produced") <= names.count("ingot_produced")
    assert names[-1] == "plan_finished"
    if name == "air_strokes":
        assert names == ["plan_finished"]
    else:
        assert presses == ["smelter", "constructor"]
        assert names.index("power_pushed") < names.index("button_pressed")
    if name == "repeat_batch":
        assert deposits == [0, 1, 2] and result["source_score"] == 2
    elif name != "misdirect":
        assert not deposits and result["source_score"] == 0
    else:
        assert result["source_score"] == 0


if __name__ == "__main__":
    for root in sys.argv[1:]:
        for plan in PROBES:
            audit(Path(root), plan)
