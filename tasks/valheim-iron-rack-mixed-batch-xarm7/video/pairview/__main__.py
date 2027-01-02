"""Command-line entry point. Checking the two tracks requires no graphics stack."""

import argparse
import json
from pathlib import Path

from .timing import SyncError, check, load, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("check", "compose"):
        arg = actions.add_parser(name)
        arg.add_argument("trial", type=Path)
        arg.add_argument("player", type=Path)
        arg.add_argument("robot", type=Path)
        if name == "check":
            arg.add_argument(
                "--selected",
                action="store_true",
                help="Input tracks already follow the generated edit list",
            )
        else:
            arg.add_argument("folder", type=Path)
    encode = actions.add_parser("encode")
    encode.add_argument("folder", type=Path)
    encode.add_argument("--mb", type=float, default=29.0)
    encode.add_argument(
        "--preset", choices=("veryfast", "fast", "medium", "slow", "slower"), default="slow"
    )
    audit = actions.add_parser("inspect")
    audit.add_argument("folder", type=Path)
    audit.add_argument(
        "--preview", action="store_true", help="Allow an intentionally short test"
    )
    cfg = parser.parse_args()
    try:
        if cfg.action in ("check", "compose"):
            m, p, r = load(cfg.trial), rows(cfg.player), rows(cfg.robot)
            if cfg.action == "check":
                cuts = check(m, p, r, selected=cfg.selected)
                status = {
                    "trial": m["trial"],
                    "paired": len(p),
                    "selected": len(cuts),
                    "protected": len(m["events"]),
                }
            else:
                from .editor import from_files

                status = from_files(cfg.folder, m, p, r, [cfg.player.parent, cfg.robot.parent])
        elif cfg.action == "encode":
            from .movie import compress

            status = {"bytes": compress(cfg.folder, cfg.mb, cfg.preset)}
        else:
            from .review import inspect

            status = inspect(cfg.folder, complete=not cfg.preview)
    except (SyncError, OSError, KeyError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(status, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
