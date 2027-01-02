"""What the other scripts share: the trial table, its summary, and the three checks."""

import csv
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time
from pathlib import Path

FIELDS = [
    "task_id", "commit", "code", "simulator_build", "condition", "plan", "seed", "trial", "start",
    "completed", "timed_out", "seconds", "source_score", "benchmark_score",
    "prohibited_action", "trace_ref", "notes",
]
CONDITIONS = {
    "win": "Winning plan",
    "lose": "Losing plan",
    "lose_rule_off": "Losing plan, tested rule off",
    "shortcut": "Shortcut",
}


def write_any_letter():
    """Names of events and problems can hold letters that the code page of Windows lacks, and a print would break down."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def load_task(folder):
    """The settings of a task, `task.json`."""
    path = Path(folder) / "task.json"
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))  # some editors on Windows put a mark in front
    except OSError:
        sys.exit(f"{path} is missing. Name the folder of a task, such as tasks/powerwash-simulator-panel.")
    except ValueError as wrong:
        sys.exit(f"{path} is not valid JSON: {wrong}")


def git(folder, *words):
    """The names that a git command prints with -z. The list is empty where git is missing or does not know the folder."""
    try:
        told = subprocess.run(["git", "-C", str(folder), *words], capture_output=True)
    except OSError:  # git is not installed, as in many containers
        return []
    return [name for name in told.stdout.decode("utf-8", "replace").split("\0") if name]


def taken(folder, *places):
    """The files that git has or would take. It leaves out what it ignores, such as downloaded assets."""
    return git(folder, "ls-files", "-coz", "--exclude-standard", "--", *places)


def few(names):
    """The first names of a list, for a message."""
    return ", ".join(names[:3]) + (f", and {len(names) - 3} more" if len(names) > 3 else "")


def decides(name):
    """Whether a file can change how a trial runs. Python's cache and what editors leave behind cannot."""
    return not re.search(r"(^|/)(__pycache__/|[.#])|~$", name)


def commit_of(folder):
    """The last commit. The text is empty where git is missing or does not know the folder, and before the first commit."""
    return "".join(git(folder, "rev-parse", "--short", "HEAD")).strip()


def not_committed(folder):
    """The files that decide how a trial runs, and that the last commit does not hold as they are now."""
    if not commit_of(folder):
        return []
    where = ("--", "env", "policies", "task.json")
    changed = git(folder, "-c", "core.fileMode=false", "diff", "-z", "--name-only", "--relative", "HEAD", *where)
    return [name for name in changed + git(folder, "ls-files", "-oz", "--exclude-standard", *where) if decides(name)]


def code_of(folder, task):
    """A hash of everything that decides how a trial runs. Unlike a commit, it survives a rebase and a squash merge."""
    folder = Path(folder)
    settings = [task.get(name) for name in ("trial", "simulator", "tested_rule", "prohibited_events")]
    said = hashlib.sha256(json.dumps(settings).encode())
    names = [name for name in taken(folder, "env", "policies") if (folder / name).is_file()]
    for top in ("env", "policies"):
        if not any(name.startswith(top + "/") for name in names):  # no git, or git ignores the whole folder, as many .gitignore files do with env/
            names += [p.relative_to(folder).as_posix() for p in (folder / top).rglob("*") if p.is_file()]
    for name in sorted({name for name in names if decides(name)}):
        said.update(name.encode() + (folder / name).read_bytes().replace(b"\r\n", b"\n"))
    return said.hexdigest()[:10]


def plain(value):
    """What json cannot write by itself: numbers and arrays of numpy and torch, and sets, whose order changes from run to run."""
    if hasattr(value, "tolist"):
        return value.tolist()
    return sorted(value, key=str) if isinstance(value, (set, frozenset)) else str(value)


def digest(what):
    """A short hash of a start or of a layout."""
    said = json.dumps(what, sort_keys=True, default=plain)
    if re.search(r" at 0x[0-9a-fA-F]+>", said):
        raise TypeError("a start or a layout holds an object, whose text differs from run to run. Return its numbers and names instead")
    return hashlib.sha256(re.sub(r"-0\.0\b", "0.0", said).encode()).hexdigest()[:10]  # rounding turns -0.0001 into -0.0, which is the same place


def on_github(task):
    """How GitHub sets up the simulator to play the trials again, or None, and what is wrong with this entry."""
    how = task.get("on_github")
    if how is None:
        return None, ""
    right = isinstance(how, dict) and isinstance(how.get("python"), str) and re.fullmatch(r"3\.(9|[1-9]\d)", how["python"])
    if right and isinstance(how.get("setup"), list) and all(isinstance(line, str) for line in how["setup"]):
        return how, ""
    return None, 'on_github in task.json needs "python", "3.9" or later, and "setup", a list of commands. Write null if your simulator cannot run on GitHub'


def conditions_of(task):
    """The conditions this task needs, each with its plan and the rules that are off."""
    plans, rule = task.get("plans", {}), task.get("tested_rule")
    wanted = {}
    if plans.get("win"):
        wanted["win"] = (plans["win"], ())
    if plans.get("lose"):
        wanted["lose"] = (plans["lose"], ())
        if rule:
            wanted["lose_rule_off"] = (plans["lose"], (rule,))
    if plans.get("shortcut"):
        wanted["shortcut"] = (plans["shortcut"], ())
    return wanted


def finite(name, value):
    """Check numbers before recording or comparing them. Keep the simulator's number type for rounding."""
    try:
        if math.isfinite(float(value)):
            return value
    except (ValueError, OverflowError, TypeError):
        pass
    raise ValueError(f"{name} must be a finite number, got {value!r}")


def read_rows(path):
    path = Path(path)
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", errors="replace", newline="") as file:
        rows = [row for row in csv.DictReader(file, restval="") if any(row.values())]  # a spreadsheet can leave empty lines
    for row in rows:
        if not row.get("completed", "").strip():  # a crashed trial has no result
            continue
        try:
            for name in ("seconds", "source_score", "benchmark_score"):
                if name in row and (name != "benchmark_score" or row[name].strip()):
                    finite(name, row[name])
        except ValueError as wrong:
            sys.exit(f"{path}: {row.get('condition')}, seed {row.get('seed')}, trial {row.get('trial')}: {wrong}")
    lost = [name for name in FIELDS if rows and name not in rows[0] and name not in ("code", "start")]
    if lost:
        sys.exit(f"{path} has no column {few(lost)}. A spreadsheet may have saved it with semicolons. Save it with commas, or take the last version from git.")
    return rows


def write_rows(path, rows):
    order = {name: at for at, name in enumerate(CONDITIONS)}
    rows = sorted(rows, key=lambda r: (order.get(r["condition"], 99), int(r["seed"]), int(r["trial"])))
    more = dict.fromkeys(name for row in rows for name in row if name not in FIELDS)  # columns that somebody added
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    new = path.with_name(path.name + ".new")  # the old table stays until the new one is complete
    with new.open("w", encoding="utf-8", errors="backslashreplace", newline="") as file:
        table = csv.DictWriter(file, [*FIELDS, *more], lineterminator="\n")
        table.writeheader()
        table.writerows(rows)
    replace(new, path)


def replace(new, path):
    """On Windows nobody can replace a table that is open in a spreadsheet. The trial that was just played must not be lost, so this waits."""
    tries = 0
    while True:
        try:
            return os.replace(new, path)
        except PermissionError:
            if os.name != "nt" or (path.exists() and not os.access(path, os.W_OK)):
                raise
            tries += 1
            if tries == 10:
                print(f"note     {path.name} is open in another program. Close it there, and this goes on", flush=True)
            time.sleep(0.1 if tries < 10 else 2)


def yes(value):
    return str(value).strip().lower() in ("1", "1.0", "true", "yes")


def crashed(row):
    """A trial that crashed is neither a win nor a loss."""
    return str(row["completed"]).strip() == ""


def add(rows, row):
    """Puts a row into a table kept by place. A trial that crashed has no result, so it replaces none."""
    place = (row["condition"], *key(row))
    if place not in rows or not crashed(row):
        rows[place] = row


def score(row):
    """The benchmark score if the task has one, otherwise the score of the game."""
    value = str(row.get("benchmark_score") or "").strip() or str(row.get("source_score") or "").strip()
    return float(value) if value else 0.0


def scores(row, other):
    """The scores of two trials by the same measure: the benchmark score if both have one, otherwise the score of the game."""
    both = all(str(r.get("benchmark_score") or "").strip() for r in (row, other))
    return [score(r if both else {**r, "benchmark_score": ""}) for r in (row, other)]


def key(row):
    return int(row["seed"]), int(row["trial"])


def by_condition(rows):
    groups = {}
    for row in rows:
        groups.setdefault(row["condition"], []).append(row)
    return groups


def split(task, rows):
    """The trials on the seeds of task.json, which the checks use, and those on other seeds, such as new layouts."""
    listed = [row for row in rows if int(row["seed"]) in task["seeds"]]
    return listed, [row for row in rows if int(row["seed"]) not in task["seeds"]]


def mean(values):
    values = list(values)
    return math.fsum(values) / len(values) if values else None  # sum() rounds differently since Python 3.12


def summary(task, rows):
    """One line per condition, in Markdown. New seeds get lines of their own."""
    show = lambda value: "" if value is None else f"{value:.2f}".rstrip("0").rstrip(".")
    lines = [
        "| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |",
        "|---|---|---|---|---|---|---|",
    ]
    for part, where in zip(split(task, rows), ("", ", new seeds")):
        groups = by_condition(part)
        for name, title in CONDITIONS.items():
            group = [row for row in groups.get(name, []) if not crashed(row)]
            if not group:
                continue
            number = lambda field: mean(float(row[field]) for row in group if str(row[field]).strip())
            lines.append(
                f"| {title}{where} | `{group[0]['plan']}` | {sum(yes(r['completed']) for r in group)}/{len(group)} "
                f"| {sum(yes(r['timed_out']) for r in group)} | {show(number('seconds'))} "
                f"| {show(number('source_score'))} | {show(number('benchmark_score'))} |"
            )
    return "\n".join(lines)


def endings(folder, rows):
    """How the trials of each condition ended, taken from the last event of each trace. It shows whether a plan
    lost for the reason it should lose for, or because the script or the grasp failed."""
    out = {}
    for row in rows:
        path = Path(folder) / row["trace_ref"]
        lines = path.read_text(encoding="utf-8").split("\n") if row["trace_ref"] and path.is_file() else []
        last = [line for line in lines if line.strip()][-1:]
        what = json.loads(last[0])["event"] if last else ("no event" if row["trace_ref"] else "crashed")
        counts = out.setdefault(row["condition"], {})
        counts[what] = counts.get(what, 0) + 1
    return out


def checks(task, rows):
    """The three checks. Returns (name, verdict, remarks), where verdict is True, False, or None if it does not apply."""
    groups = {name: [r for r in group if not crashed(r)] for name, group in by_condition(rows).items()}
    win, lose = groups.get("win", []), groups.get("lose", [])
    off, short = groups.get("lose_rule_off", []), groups.get("shortcut", [])
    done = lambda group: sum(yes(row["completed"]) for row in group)
    seeds = lambda group: ", ".join(str(row["seed"]) for row in group)
    basic = not task.get("plans", {}).get("lose")
    out = []

    remarks = []
    if not win:
        remarks.append("no trial of the winning plan")
    elif done(win) < len(win):
        remarks.append(f"the winning plan fails on seeds {seeds([r for r in win if not yes(r['completed'])])}")
    if not basic:
        if not lose:
            remarks.append("no trial of the losing plan")
        elif done(lose):
            remarks.append(f"the losing plan completes seeds {seeds([r for r in lose if yes(r['completed'])])}")
    title = "The plan completes every trial" if basic else "The winning plan completes every trial, and the losing plan none"
    out.append((title, not remarks, remarks))

    title = "With the tested rule off, the losing plan completes the trials it lost"
    if basic or not task.get("tested_rule"):
        out.append((title, None, [task.get("why_no_rule_off") or "say in task.json, under why_no_rule_off, why this does not apply"]))
    else:
        lost = {key(row) for row in lose if not yes(row["completed"])}
        still = [row for row in off if key(row) in lost and not yes(row["completed"])]
        missing = lost - {key(row) for row in off}
        remarks = []
        if not lose or not off:
            remarks.append("trials are missing")
        if missing:
            remarks.append(f"seeds {', '.join(str(seed) for seed, _ in sorted(missing))} were not replayed")
        if still:
            remarks.append(f"seeds {seeds(still)} still fail, so read their traces for another cause")
        out.append((title, not remarks, remarks))

    title = "The shortcut scores no more than the winning plan"
    best = {key(row): row for row in win}
    pairs = [(row, *scores(row, best[key(row)])) for row in short if key(row) in best]
    higher = [row for row, its, won in pairs if not its <= won]  # finds "nan" too
    ties = [row for row, its, won in pairs if its == won]
    cheated = [row for row in short if row["prohibited_action"] and yes(row["completed"])]
    remarks = [] if short and {key(row) for row in short} <= set(best) else ["trials are missing"]
    if higher:
        remarks.append(f"it scores more on seeds {seeds(higher)}")
    if cheated:  # nobody can beat a full score, so a forbidden way to it would only show as a tie
        remarks.append(f"it completes seeds {seeds(cheated)} by a prohibited action")
    if any(row["prohibited_action"] and yes(row["completed"]) for row in win):
        remarks.append("the winning plan uses a prohibited action")
    passed = not remarks
    if ties and not cheated:
        remarks.append(f"it ties on seeds {seeds(ties)}, so read those traces for something the game forbids")
    found = {}
    for row in win + lose + off + short:
        if row["prohibited_action"]:
            found.setdefault((row["prohibited_action"], row["condition"]), []).append(row)
    remarks += [f"prohibited action in {condition}: {what}, seeds {seeds(group)}" for (what, condition), group in found.items()]
    out.append((title, passed, remarks))
    return out
