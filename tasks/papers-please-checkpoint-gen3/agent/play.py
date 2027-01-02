"""Plays one round with an agent that calls the tools of agent/tools.py.

    python agent/play.py --seed 0          plays with the example below, which only looks and waits

Write your own `decide(observation, history) -> (tool name, arguments)` and pass it to play(). The observation
holds the instruction, the picture of a camera, and the numbers of the booth (date, bulletin, clock, credits, citations). The
shift clock runs while the tools act, not while the agent thinks, which the README says next to any result.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.tools import Tools  # noqa: E402
from env.skills import RoundOver  # noqa: E402
from env.trial import Task  # noqa: E402


def play(decide, seed, rules_off=(), most_calls=500):
    task = Task(seed, rules_off, look=True)      # the textured scene, the one of the videos
    tools = Tools(task)
    history = []
    observation = {"instruction": tools.instruction(), **tools.look()}
    try:
        for _ in range(most_calls):
            name, arguments = decide(observation, history)
            answer = tools.call(name, arguments)
            history.append((name, arguments, {k: v for k, v in answer.items() if k != "image"}))
            observation = {"instruction": tools.instruction(), **(answer if name == "look" and "image" in answer else tools.look()), "last_answer": answer}
            if task.game.over:
                break
    except RoundOver:
        pass
    g = task.game
    return {"completed": g.completed, "timed_out": g.timed_out, "seconds": g.seconds, "score": g.score, "events": g.events, "calls": len(history)}


def example(observation, history):
    """Looks, then waits. It shows the loop, and the booth closes on it."""
    return ("look", {"camera": "player"}) if len(history) % 2 == 0 else ("wait", {"seconds": 30})


if __name__ == "__main__":
    ask = argparse.ArgumentParser()
    ask.add_argument("--seed", type=int, default=0)
    a = ask.parse_args()
    out = play(example, a.seed)
    print({k: v for k, v in out.items() if k != "events"}, out["events"][-1])
