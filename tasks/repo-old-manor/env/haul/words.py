"""What the films say about a game. Needs no simulator."""

from __future__ import annotations

from haul.places import film

NUMBERS = "no", "one", "two", "three", "four", "five", "six"


def source(results: dict) -> list[str]:
    """Two short lines that stay in the picture."""
    return ["Isaac Lab", "played by a script" if results.get("plan") else "played by a model"]


def which(results: dict) -> str:
    """The plan and the seed, which tell the row of results/trials.csv."""
    return f"PLAN {results['plan']}, SEED {results['seed']}" if results.get("plan") else f"SEED {results['seed']}"


def first_words(record) -> tuple[str, list[str]]:
    """The title of the first card and its lines."""
    title, lines, players = film()
    results = record.results
    exits = results["exits"]
    goal = f"goods worth ${results['quota'] // exits:,}"
    return title, [
        f"Bring {goal} to the dock, then drive back to the truck." if exits == 1 else f"Bring {goal} to each of {NUMBERS[exits]} docks, then drive back to the truck.",
        *lines,
        players.get(results.get("plan"), f"The robot is driven by a {'script' if results.get('plan') else 'model'}."),
        "All motion is physics. What damage costs follows the rules of R.E.P.O.",
    ]


def last_words(record) -> tuple[str, list[str]]:
    results = record.results
    bumps, lost = sum(results["bumps"].values()), f"${results['lost_to_bumps']:,}"
    minutes = f"{int(results['seconds']) // 60} min {int(results['seconds']) % 60} s"
    broken, exits = results["broken"], results["exits"]
    hurt = f"{lost} lost in {bumps} bump{'' if bumps == 1 else 's'}, {broken} thing{'' if broken == 1 else 's'} broken."
    if crushed := results["lost_under_press"]:
        hurt += f" The press crushed things worth ${crushed:,}."
    outcome = results.get("summary", results)["outcome"]
    if outcome == "won":
        where = "the dock" if exits == 1 else f"{NUMBERS[exits]} docks"
        lines = [f"Delivered ${results['delivered']:,} at {where}. The quota was ${results['quota']:,}.", hurt, f"It took {minutes} of game time. Score {results['score']:g} of 100."]
        return "Level won" if not (broken or crushed) else "Level won, but at a price", lines
    lava = any(e["what"] == "lost" and e["note"] == "lava" for e in results["events"])
    how = {
        "late": "the time was up",
        "crushed": "the press hit the robot",
        "dead": "the robot had no health left",
        "fell": "the robot drove into the lava" if lava else "the robot fell into a hole in the floor",
        "out of calls": "all tool calls were used up",
    }.get(outcome, "the robot gave up")
    done = f"{results['exits_done']} of {exits} docks" if exits > 1 else "the dock"
    lines = [hurt, f"After {minutes} {how}.", f"${results['delivered']:,} had been delivered, at {done}. The quota was ${results['quota']:,}." if results["delivered"] else f"Nothing had been delivered. The quota was ${results['quota']:,}."]
    return "Level lost", [*lines, f"Score {results['score']:g} of 100."]
