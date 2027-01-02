"""Exercise either interface on a fresh seed-zero server.

The default resamples archived motor targets. With --actions the client
repeats the shorter public tool transcript and checks every HUD response.
Both are known command sequences. No Isaac import is required.
"""

import argparse
import base64
import gzip
import hashlib
import json
import math
import struct
import zlib
from http.client import HTTPConnection
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
REFERENCE = RESULTS / "games" / "win-0.json.gz"
ROLES = ("kuka_fire", "kuka_water")
EYES = ("fire_head", "fire_wrist", "water_head", "water_wrist")
PUBLIC = {"clock", "deadline", "gems", "score", "milestones", "ended", "result"}


def require(test, detail):
    if not test:
        raise ValueError(detail)


def references():
    """Give the server only 10 Hz commands relative to each robot's own reset."""
    with gzip.open(REFERENCE, "rt", encoding="utf-8") as f:
        targets = [s["targets"] for s in json.load(f)["frames"]]
    # The archive has a 20 Hz grid and a last fractional tick. Extend the
    # final reference briefly to permit a slightly different exit dwell.
    for pair in targets[2::2] + [targets[-1]] * 20:
        args = {}
        for i, role in enumerate(ROLES):
            q = pair[i][0].copy()
            zero = targets[0][i][0][:3]
            q[:3] = [round(x - y, 6) for x, y in zip(q, zero)]
            args[role] = q
        yield {"name": "joints", "arguments": args}


def request(port, path, data=None, expected=200):
    client = HTTPConnection("localhost", port, timeout=120)
    try:
        body = None if data is None else json.dumps(data).encode()
        client.request(
            "GET" if body is None else "POST",
            path,
            body,
            {"Content-Type": "application/json"},
        )
        response = client.getresponse()
        require(response.status == expected, f"{path} returned {response.status}")
        return json.loads(response.read())
    finally:
        client.close()


def pixels(encoded):
    """Check the server's three PNG chunks and all native RGB scanlines."""
    blob = base64.b64decode(encoded, validate=True)
    require(blob[:8] == b"\x89PNG\r\n\x1a\n", "PNG signature")
    pos = 8
    for tag in (b"IHDR", b"IDAT", b"IEND"):
        size, kind = struct.unpack_from(">I4s", blob, pos)
        end = pos + 8 + size
        require(tag == kind, "unexpected PNG metadata")
        require(
            zlib.crc32(blob[pos + 4 : end]) == struct.unpack_from(">I", blob, end)[0],
            "PNG checksum",
        )
        if tag == b"IHDR":
            require(
                struct.unpack(">2I5B", blob[pos + 8 : end])
                == (640, 360, 8, 2, 0, 0, 0),
                "camera format",
            )
        elif tag == b"IDAT":
            raw = zlib.decompress(blob[pos + 8 : end])
            require(len(raw) == 360 * 1921 and not any(raw[::1921]), "RGB scanlines")
        pos = end + 4
    require(pos == len(blob), "trailing data")
    return raw


def inspect(obs, seen, first=False):
    require(
        set(obs) == {"pictures", "data"} and set(obs["pictures"]) == set(EYES),
        "observation keys",
    )
    data = obs["data"]
    require(set(data) == {"robots", "hud"} and set(data["hud"]) == PUBLIC, "public HUD")
    require(set(data["robots"]) == set(ROLES), "team IDs")
    for state in data["robots"].values():
        require(set(state) == {"q", "dq"}, "proprioception keys")
        for vector in state.values():
            require(
                len(vector) == 27 and all(map(math.isfinite, vector)), "joint vector"
            )
        if first:
            require(state["q"][:3] == [0, 0, 0], "nonzero base at reset")
    for name in EYES:
        seen[name].add(hashlib.sha256(pixels(obs["pictures"][name])).digest())
    return data["hud"]


def replay(port, actions=False, record_actions=False):
    digest = hashlib.sha256(REFERENCE.read_bytes()).hexdigest()
    if record_actions:
        from analysis.tool_route import command as make_command
        from analysis.tool_route import route

        with gzip.open(REFERENCE, "rt", encoding="utf-8") as f:
            survey = json.load(f)["report"]["start"]["layout"]
        commands = route(survey)
        transcript = []
    elif actions:
        demo = json.loads((RESULTS / "actions.json").read_text(encoding="utf-8"))
        require(
            demo["mode"] == "act"
            and demo["reference_sha256"] == digest
            and demo["calls"],
            "tool transcript and survey reference differ",
        )
        commands = (step["command"] for step in demo["calls"])
    else:
        commands = references()
    require(set(request(port, "/instructions")) == {"instructions"}, "instructions")
    require(
        {item["name"] for item in request(port, "/tools")} == {"joints", "act"},
        "actions",
    )
    require(
        request(port, "/summary") == {"calls": 0, "outcome": "ready"},
        "need a fresh server",
    )
    seen = {name: set() for name in EYES}
    observed = request(port, "/start", {})
    hud = inspect(observed, seen, first=True)
    require(hud["clock"] == hud["score"] == hud["milestones"] == 0, "reset")
    changes = []
    for calls, command in enumerate(commands, 1):
        if record_actions:
            command = make_command(
                command, survey["robots"], observed["data"]["robots"]
            )
        previous = hud
        require(
            command["name"] == ("act" if actions or record_actions else "joints"),
            "wrong mode",
        )
        observed = request(port, "/call", command)
        hud = inspect(observed, seen)
        if record_actions:
            transcript.append({"command": command, "hud": hud})
        budget = (
            command["arguments"].get("budget_s", 10)
            if actions or record_actions
            else 0.1
        )
        require(0 < hud["clock"] - previous["clock"] <= budget + 1e-6, "bad step")
        if actions:
            require(
                hud == demo["calls"][calls - 1]["hud"], f"HUD changed at call {calls}"
            )
        if previous["milestones"] != hud["milestones"]:
            changes.append({"calls": calls, **hud})
        if (
            calls % 100 == 0
            or hud["ended"]
            or previous["milestones"] != hud["milestones"]
        ):
            print(
                calls,
                hud["clock"],
                hud["milestones"],
                hud["score"],
                hud["result"],
                flush=True,
            )
        if hud["ended"]:
            break
    summary = request(port, "/summary")
    require(
        summary == {"calls": calls, "outcome": "completed", "hud": hud},
        "incomplete session",
    )
    require(
        hud["score"] == 8 and hud["milestones"] == 13 and len(hud["gems"]) == 6,
        "final score",
    )
    request(port, "/call", command, expected=409)
    counts = {name: len(v) for name, v in seen.items()}
    require(min(counts.values()) > 0.9 * (calls + 1), "stale camera stream")
    if actions:
        require(
            summary == demo["summary"]
            and calls == len(demo["calls"])
            and (calls + 1) * 4 == demo["checked_pngs"],
            "tool replay differs",
        )
    report = {
        "reference": REFERENCE.relative_to(RESULTS).as_posix(),
        "reference_sha256": digest,
        "mode": "act" if actions or record_actions else "joints",
        "period_s": None if actions or record_actions else 0.1,
        "checked_pngs": (calls + 1) * 4,
        "distinct_images": counts,
        "milestone_changes": changes,
        "summary": summary,
    }
    if record_actions:
        report["calls"] = transcript
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8770)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--write", action="store_true", help="save the joint replay report"
    )
    mode.add_argument(
        "--actions",
        action="store_true",
        help="verify the public tool transcript instead",
    )
    mode.add_argument(
        "--record-actions",
        action="store_true",
        help="run the surveyed tool example and save its HTTP calls",
    )
    options = parser.parse_args()
    report = replay(options.port, options.actions, options.record_actions)
    print(report["summary"], report["checked_pngs"], "PNGs checked")
    if options.write or options.record_actions:
        name = "actions.json" if options.record_actions else "http.json"
        (RESULTS / name).write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )
