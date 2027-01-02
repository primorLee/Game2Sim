"""Lets a model play one round from any other process.

    python -m env.server --seed 0 --port 8770

GET  /instructions   what to do, in words
GET  /tools          the tools, each with a name, a description, and a JSON schema
GET  /summary        running, won, or lost, with the score
POST /call           {"name": "take", "arguments": {"picture": "room", "x": 640, "y": 380}}

Every answer holds "text", "data" with the numbers on the screens, and "pictures" as PNG in base64. The clock stands still
between two calls. After the round, or after the last call, the state of the whole round is saved in recordings/.
"""

import argparse
import base64
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from env import look
from env.record import Recorder
from env.tools import TOOLS, Session, instructions
from env.world import World

MOST_CALLS = 100


def summary(session):
    g, out_of_calls = session.world.game, session.calls >= MOST_CALLS
    state = "won" if g.completed else "lost" if g.over or out_of_calls else "running"
    return {"outcome": state, "portions": g.score, "benchmark_score": round(g.done(), 1) if state != "running" else None, "seconds": round(g.seconds, 1), "calls": session.calls}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--port", type=int, default=8770)
    parser.add_argument("--name", default="model", help="the recording is called <name>-<seed>.npz")
    asked = parser.parse_args()
    world = World(asked.seed, look=look)
    world.on_frame = recorder = Recorder(world, f"{asked.name}-{asked.seed}")
    session, actions = Session(world), []

    class Handler(BaseHTTPRequestHandler):
        def send(self, what, code=200):
            body = json.dumps(what).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            pages = {"/instructions": lambda: {"instructions": instructions(world)}, "/tools": lambda: TOOLS, "/summary": lambda: summary(session)}
            self.send(pages[self.path]() if self.path in pages else {"error": "no such page"}, 200 if self.path in pages else 404)

        def do_POST(self):
            try:
                asked_for = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                name, arguments = asked_for["name"], asked_for.get("arguments") or {}
                if self.path != "/call" or not isinstance(arguments, dict):
                    raise KeyError
            except (ValueError, KeyError, TypeError):
                return self.send({"error": "POST /call wants {\"name\": ..., \"arguments\": {...}}"}, 400)
            if session.calls >= MOST_CALLS:
                return self.send(session.answer("No calls are left.") | {"pictures": {}})
            actions.append({"t": round(world.game.seconds, 2), "name": name, "arguments": arguments})
            told = session.call(name, arguments)
            told["pictures"] = {key: base64.b64encode(picture).decode() for key, picture in told["pictures"].items()}
            self.send(told)
            if summary(session)["outcome"] != "running":
                recorder.save(plan=asked.name, seed=asked.seed, rules_off=[], actions=actions)

        def log_message(self, *_):
            pass

    server = HTTPServer(("127.0.0.1", asked.port), Handler)  # only this computer can reach it
    print(f"ready at http://127.0.0.1:{asked.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        if summary(session)["outcome"] == "running":
            recorder.save(plan=asked.name, seed=asked.seed, rules_off=[], actions=actions)


if __name__ == "__main__":
    main()
