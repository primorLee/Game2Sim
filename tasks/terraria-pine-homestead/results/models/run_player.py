"""Execute a player command list in the task folder selected by the caller."""
import argparse
import csv
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", help="playA, playB, a probe name or a JSON file")
    parser.add_argument("--record", type=Path)
    args = parser.parse_args()
    packet = HERE / "inputs"
    stock = json.loads((packet / "stock.json").read_text())
    if args.name in ("playA", "playB"):
        commands = json.loads((HERE / (args.name + ".json")).read_text())
    elif Path(args.name).is_file():
        commands = json.loads(Path(args.name).read_text())
    else:
        with (HERE.parent / "self-check/probes.csv").open(newline="") as f:
            probes = {row["name"]: row["commands"] for row in csv.DictReader(f)}
        if args.name not in probes:
            parser.error("unknown probe or missing file")
        commands = json.loads(probes[args.name])
    legal = [["check"], ["ignite"], ["push"]] + [["transfer", k] for k in stock]
    if not isinstance(commands, list) or not all(c in legal for c in commands):
        parser.error("expected a JSON array of legal commands")
    if not commands or commands[-1] != ["check"]:
        parser.error("the last command must request inspection")

    sys.path.insert(0, str(Path.cwd()))
    from env.trial import Trial

    tr = Trial(0, record=args.record is not None)
    for command in commands:
        tr.tool(*command)
        if tr.g.terminal:
            break
    if args.record:
        args.record.parent.mkdir(parents=True, exist_ok=True)
        tr.save(args.record)
    print(json.dumps(dict(ending=tr.g.terminal, installed=sorted(tr.g.installed),
                          score=int(tr.g.terminal == "built"), wood=tr.g.wood,
                          missing=tr.g.missing(), time=round(tr.d.time, 4))))


if __name__ == "__main__":
    main()
