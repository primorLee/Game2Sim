"""Small Isaac Sim acceptance run before any expensive captures or batch runs."""

import json

from env.trial import run


def check(plan, seed, expected, *, difficulty="standard", off=None):
    r = run(plan, seed, off, difficulty=difficulty)
    names = [e["event"] for e in r["events"]]
    facts = {
        "plan": plan,
        "seed": seed,
        "mode": difficulty,
        "off": off,
        "plates": r["source_score"],
        "completed": r["completed"],
        "events": names,
    }
    print(json.dumps(facts), flush=True)
    if not expected(r, names):
        raise RuntimeError(f"Pilot failed: {facts}")


def all_pieces(result, event):
    return {e["ore_id"] for e in result["events"] if e["event"] == event} == set(
        range(6)
    )


def rejected(r, n):
    return (
        not r["completed"]
        and not r["timed_out"]
        and r["source_score"] == 0
        and "held_credited" not in n
        and "ore_deposited" not in n
        and n.count("button_pressed") == 2
        and all_pieces(r, "held_rejected")
    )


def won(r, names):
    return (
        r["completed"]
        and r["source_score"] == 4
        and names.count("ore_deposited") == 6
        and all_pieces(r, "ore_deposited")
        and names.count("button_pressed") == 2
        and "held_credited" not in names
    )


def live_camera(player):
    first = player.observe()
    print("Initial live camera sample at", first["time_s"], flush=True)
    player.move(0.38, -0.07, 0.25)
    player.wait(0.2)
    second = player.observe()
    print("Second live camera sample at", second["time_s"], flush=True)
    if first["time_s"] >= second["time_s"] or (first["rgb"] == second["rgb"]).all():
        raise RuntimeError("Camera frame did not change after movement")


def scenarios():
    check("win", 0, won)
    check("lose", 0, lambda r, n: not r["completed"] and "power_trip" in n)
    check("lose", 0, won, off="power_limit")
    check("shortcut", 0, rejected)
    check(
        "shortcut",
        0,
        lambda r, n: (
            r["completed"]
            and n.count("held_credited") == 6
            and all_pieces(r, "held_credited")
        ),
        off="release_required",
    )
    for s in (0, 1):
        check("adaptive", s, won, difficulty="dispatch")
    print("SCENARIOS PASSED", flush=True)


if __name__ == "__main__":
    import sys

    if "--live-only" not in sys.argv:
        scenarios()
    if "--physics-only" not in sys.argv:
        run(live_camera, 0)
        print("LIVE CAMERA PASSED", flush=True)
