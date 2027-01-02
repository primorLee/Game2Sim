"""Compare two disjoint passes against the independently verified state manifest."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("first", type=Path)
    p.add_argument("second", type=Path)
    p.add_argument("--write", type=Path)
    opts = p.parse_args()
    if opts.first.samefile(opts.second):
        p.error("provide separate runs")
    audited = json.loads((ROOT / "results/audit.json").read_text())["sha256"]
    with (ROOT / "results/trials.csv").open() as f:
        records = list(csv.DictReader(f))
    if len(records) != 64 or len(audited) != len(records):
        raise ValueError("expected 16 x 4 conditions")
    for path in (opts.first, opts.second):
        if {x.name for x in path.glob("*.npz")} != set(audited):
            raise ValueError("incomplete or mixed pass")
    digests = []
    for name in sorted(audited):
        a, b = opts.first / name, opts.second / name
        if a.samefile(b):
            raise ValueError("aliased replay " + name)
        if a.read_bytes() != b.read_bytes():
            raise ValueError("divergent replay " + name)
        digest = hashlib.sha256(b.read_bytes()).hexdigest()
        if digest != audited[name]:
            raise ValueError("unmatched manifest " + name)
        digests.append(name + " " + digest + "\n")
    report = dict(
        measurement_commits=sorted({r["commit"] for r in records}),
        code=sorted({r["code"] for r in records}),
        identical_archives=len(digests),
        expected=len(records),
        sorted_name_space_digest_lf_sha256=hashlib.sha256("".join(digests).encode()).hexdigest(),
        scope="Two launches on the same simulation host. Not a cross-machine test.",
    )
    content = json.dumps(report, sort_keys=True, indent=2) + "\n"
    print(content, end="")
    if opts.write:
        opts.write.write_text(content)


if __name__ == "__main__":
    main()
