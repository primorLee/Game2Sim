"""Plays a round through `python -m env.tools`, from its answers alone.

    python tools/play_round.py 5000                           a script plays, both steaks of a table first
    python tools/play_round.py 5020 rounds/5020.jsonl         makes the calls of a recorded round again

Prints every call and how the round ends. With a recorded round it also says whether that one ended the same. Start it in the folder of the task.
"""

import json
import subprocess
import sys

RANK = ("well done", "medium")


class Round:
    def __init__(self, seed):
        self.tools = subprocess.Popen([sys.executable, "-m", "env.tools", seed], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.answer = self._read()

    def _read(self):
        return json.loads(self.tools.stdout.readline())

    def call(self, **call):
        self.tools.stdin.write(json.dumps(call) + "\n")
        self.tools.stdin.flush()
        answer = self._read()
        if "seconds" in answer:  # the help has no clock
            self.answer = answer
            print(answer["seconds"], call, "->", answer["said"])

    def end(self):
        self.tools.stdin.close()
        self.tools.wait()
        return {key: self.answer[key] for key in ("completed", "score", "seconds")}


def script(game):
    """Takes both orders, then cooks for one table after the other. Washes up while both hobs are in use. Every steak is plated when it is done as ordered, and served at once."""
    wanted, to_cook = {}, []
    while not game.answer["over"]:
        seen = game.answer
        ready = [steak for steak in seen["on_hobs"] if seen["steaks"][steak] == wanted[steak][1]]
        asking = [table for table, shown in enumerate(seen["tables"]) if shown["phase"] == "order"]
        if ready:
            game.call(tool="plate", steak=ready[0])
        elif seen["in_dishes"]:
            steak = seen["in_dishes"][0]
            game.call(tool="serve", steak=steak, table=wanted[steak][0])
        elif asking:
            game.call(tool="take_order", table=asking[0])
            order = sorted(game.answer["tables"][asking[0]]["waiting_for"], key=RANK.index)
            to_cook = sorted(to_cook + [(asking[0], done) for done in order], key=lambda job: job[0])
        elif to_cook and seen["free_hobs"] and all(shown["phase"] != "thinking" for shown in seen["tables"]):
            steak = len(wanted)
            wanted[steak] = to_cook.pop(0)
            game.call(tool="cook", steak=steak)
        elif seen["dirty_dishes"] and not seen["free_hobs"]:
            game.call(tool="wash", dish=seen["dirty_dishes"][0])
        else:
            game.call(tool="wait", seconds=2)


def main(seed, recorded=None):
    game = Round(seed)
    if recorded is None:
        script(game)
        print("ended", game.end())
        return
    with open(recorded, encoding="utf-8") as file:
        lines = [json.loads(line) for line in file]
    for line in lines:
        if "call" in line and not game.answer["over"]:
            game.call(**line["call"])
    then, now = [line for line in lines if "seconds" in line][-1], game.end()
    print("ended", now, "and when it was recorded", {key: then[key] for key in now})


if __name__ == "__main__":
    main(*sys.argv[1:])
