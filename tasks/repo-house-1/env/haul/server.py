"""One game over HTTP, so that a model can play from another process or another machine.

    python -m haul.server --seed 0 --tier embodied --port 8770 --log ../recordings/session

GET  /tools         the tools, as JSON schemas
GET  /instructions  what the model is told before the game
POST /start         the first answer
POST /call          {"name": ..., "arguments": {...}} -> the next answer
GET  /summary       the results, once the game is over

Answers are JSON with "data" and "pictures" (PNG, base64). Thinking is measured here, from sending
an answer to receiving the next call. A game ends as "gave up" when nobody asks for anything for a
quarter of an hour.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


class _Server(HTTPServer):
    # Windows would let a second server take the same port and leave it without any requests.
    allow_reuse_address = sys.platform != "win32"


def make_server(session, host: str = "127.0.0.1", port: int = 8770, patience_s: float = 5.0) -> HTTPServer:
    class Handler(BaseHTTPRequestHandler):
        timeout = patience_s  # a connection that stays silent must not hold up the others

        def do_GET(self):
            self.server.heard = time.monotonic()
            if self.path == "/tools":
                self._send(200, session.tools)
            elif self.path == "/instructions":
                self._send(200, {"instructions": session.instructions()})
            elif self.path == "/summary":
                self._send(200, self._summary())
            else:
                self._send(404, {"error": "unknown address"})

        def do_POST(self):
            self.server.heard = time.monotonic()
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            if self.path == "/start":
                again = self.server.started
                self.server.started = True
                self._send(200, pack(session.start()))
                if not again:
                    session.answered()
                return
            if self.path != "/call":
                self._send(404, {"error": "unknown address"})
                return
            try:
                request = json.loads(body)
                name, arguments = request["name"], request.get("arguments") or {}
                if not isinstance(name, str) or not isinstance(arguments, dict):
                    raise TypeError
            except (ValueError, KeyError, TypeError, AttributeError):
                self._send(400, {"error": 'expected {"name": ..., "arguments": {...}}'})
                return
            if session.done:
                self._send(409, {"error": "the game is over", "summary": self._summary()})
                return
            self._send(200, pack(session.call(name, arguments)))
            session.answered()  # packing the pictures was not the model's time
            self.server.heard = time.monotonic()  # nor was the deed itself a silence

        def _summary(self) -> dict:
            return session.summary() if session.done else {"outcome": "running", "calls": session.calls}

        def _send(self, status: int, body) -> None:
            data = json.dumps(body, default=float).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    # One request at a time: the simulator and its renderer belong to a single thread.
    server = _Server((host, port), Handler)
    server.heard, server.started = time.monotonic(), False
    return server


def serve(server, session, silent_s: float) -> None:
    """Until the game is over, or nobody has asked for anything for so long."""
    server.timeout = min(5.0, silent_s / 4)
    while not session.done and time.monotonic() - server.heard < silent_s:
        server.handle_request()
    session.end("gave up")


def pack(answer) -> dict:
    from PIL import Image

    pictures = {}
    for name, picture in answer.pictures.items():
        buffer = io.BytesIO()
        Image.fromarray(picture).save(buffer, "PNG")
        pictures[name] = base64.b64encode(buffer.getvalue()).decode()
    return {"data": answer.data, "pictures": pictures}


def main() -> None:
    from haul.tools import TIERS

    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("--seed", type=int, default=0, help="see the README")
    options.add_argument("--tier", choices=TIERS, default="embodied", help="which tools the model gets")
    options.add_argument("--timing", choices=("paused", "running"), help="if not as usual for the tier")
    options.add_argument("--calls", type=int, help="at most, if not 200 for each exit")
    options.add_argument("--host", default="127.0.0.1")
    options.add_argument("--port", type=int, default=8770)
    options.add_argument("--log", type=Path, default=Path("../recordings/session"))
    chosen = options.parse_args()
    from haul.isaac.app import launch

    launch()
    from haul.env import Haul
    from haul.session import SILENT_S, SIZES, Session

    env = Haul(chosen.seed, SIZES)
    session = Session(env, chosen.tier, chosen.timing, chosen.calls, chosen.log)
    server = make_server(session, chosen.host, chosen.port)
    print(f"ready at http://{chosen.host}:{chosen.port}")
    try:
        serve(server, session, SILENT_S)
        server.timeout = 60
        server.handle_request()  # the summary can still be asked for
    finally:
        env.save(chosen.log / "game", player=chosen.tier, summary=session.summary())
        print(session.summary())


if __name__ == "__main__":
    main()
