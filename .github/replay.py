"""Plays the trials of a task again on a computer of GitHub that has never seen the task.

    FOLDER=tasks/<task-id> python .github/replay.py play    set the simulator up, play every trial again, and compare
    python .github/replay.py find                           name the tasks that a pull request changes, for the job above

task.json says under `on_github` how to set the simulator up, or holds null if it cannot run there:

    "on_github": {"python": "3.12", "setup": ["pip install -r env/requirements.txt"]}

Physics may not repeat to the last digit on another processor. So every trial has to end as it did in the
table, and other numbers are only listed. Needs Python 3.9 or later and nothing else.
"""

import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "game2sim" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import trials  # noqa: E402

EXAMPLE = "examples/parcels-toy"
DECIDES = ("env", "policies", "results", "task.json")
END = r"(?m)^(?:All (\d+) trials came out the same|(\d+) of (\d+) trials differ, and (none|\d+) of them ended|The table holds none of these trials)"


def write(name, text):
    """GitHub names a file for what the next job needs, and one for the page of the run. Both go into the log too."""
    print(text, flush=True)
    if os.environ.get(name):
        with open(os.environ[name], "a", encoding="utf-8") as file:
            file.write(text + "\n")


def find(asked):
    folders = {asked} if asked else set()
    if asked and not (ROOT / asked / "task.json").is_file():
        sys.exit(f"{asked} is not the folder of a task. Write it like tasks/powerwash-simulator-panel.")
    if not asked:
        if not trials.git(ROOT, "rev-parse", "--verify", "--quiet", "HEAD^1"):
            sys.exit("The version before the pull request is missing, so the checkout needs fetch-depth: 2.")
        changed = [name.split("/") for name in trials.git(ROOT, "diff", "-z", "--name-only", "--no-renames", "HEAD^1", "HEAD")]
        folders = {"/".join(p[:2]) for p in changed if p[0] in ("tasks", "examples") and len(p) > 2 and p[2] in DECIDES}
        if any(p[0] == ".github" or p[:3] == ["skills", "game2sim", "scripts"] for p in changed):
            folders.add(EXAMPLE)  # the scripts that play the trials are new, so try them
    jobs, by_hand = [], []
    for folder in sorted(folders):
        if (ROOT / folder / "task.json").is_file():  # a pull request can also take a task out
            how, fault = trials.on_github(trials.load_task(ROOT / folder))
            if how:
                jobs.append({"folder": folder, "python": how["python"]})
            else:
                by_hand.append(f"- `{folder}`: " + (fault or "`on_github` in task.json is empty, so a reviewer plays the trials again by hand") + ".")
    write("GITHUB_OUTPUT", "jobs=" + json.dumps(jobs))
    if by_hand:
        write("GITHUB_STEP_SUMMARY", "\n".join(by_hand))


def play(folder):
    began, place = time.time(), ROOT / folder
    task = trials.load_task(place)
    how, fault = trials.on_github(task)
    if not how:
        sys.exit(fault or f"on_github in {folder}/task.json is empty, so GitHub cannot play this task.")

    def finish(faults, *more):
        write("GITHUB_STEP_SUMMARY", "\n".join([f"### {folder}", "", *(f"**{fault}**\n" for fault in faults), *more]))
        for fault in faults:
            print(f"::error::{fault}")  # GitHub shows this to everybody, and the page only to people who are signed in
        sys.exit(1 if faults else 0)

    for line in how["setup"]:
        print(f"$ {line}", flush=True)
        if subprocess.run(["bash", "-eo", "pipefail", "-c", line], cwd=place).returncode:
            finish([f"The setup stopped at `{line}`. The log says why."])

    threads = dict.fromkeys(("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"), "1")  # every trial has one core
    env = {**os.environ, **threads, "PYTHONUNBUFFERED": "1"}

    def run(*words):
        """The runner with these options. Its text goes into the log in one piece, because several run at the same time."""
        done = subprocess.run([sys.executable, str(SCRIPTS / "run_trials.py"), str(place), *words], env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        text = done.stdout + ("" if done.returncode in (0, 1) else f"\n{' '.join(words)}: ended with exit code {done.returncode}\n")
        print("\n".join(line for line in text.splitlines() if done.returncode or line.startswith("  ")), flush=True)
        return text

    told = run("--try", "nothing")
    idle = re.search(r"(?m)^ +nothing +seed \S+ +(completed|not completed|crashed) +(.*)", told)
    last = ["", *(line.strip() for line in told.splitlines() if line.strip() and not (idle and line == idle[0]))][-1][:300]
    if not idle:
        finish([f"The environment does not start: `{last}`"])
    faults = []
    if idle[1] == "crashed":
        faults.append(f"The first round crashed: `{last}`. It plays the policy `nothing` of policies/plans.py, which stands still until the level ends.")
    elif idle[1] == "completed":
        faults.append("A policy that does nothing completes the level.")

    rows, plans = trials.read_rows(place / "results" / "trials.csv"), trials.conditions_of(task)
    wanted = [row for row in rows if row["condition"] in plans]
    crashed = [f"{row['condition']} seed {row['seed']}" for row in wanted if trials.crashed(row)]
    wrong = [f"{row['condition']} seed {row['seed']}" for row in wanted if not trials.crashed(row) and row["plan"] != plans[row["condition"]][0]]
    jobs = list(dict.fromkeys((row["condition"], row["seed"]) for row in wanted if not trials.crashed(row) and row["plan"] == plans[row["condition"]][0]))
    with ThreadPoolExecutor(os.cpu_count()) as pool:  # every trial has a process of its own, so a simulator that dies takes no other trial with it
        told = list(pool.map(lambda job: run("--replay", "--endings", "--only", job[0], "--seeds", job[1]), jobs))
    ends = [re.search(END, text) for text in told]
    count = lambda *groups: sum(int(end[at]) for end in ends if end for at in groups if end[at] and end[at] != "none")
    played, changed, ended = count(1, 3), count(2), count(4)
    broken = [f"{condition} seed {seed}" for (condition, seed), end in zip(jobs, ends) if not end]
    if crashed:
        faults.append(f"{trials.few(crashed)} crashed in results/trials.csv and cannot be replayed.")
    if wrong:
        faults.append(f"{trials.few(wrong)} in results/trials.csv used another plan than task.json.")
    if broken:
        faults.append(f"{trials.few(broken)} broke off. The log says why.")
    if ended:
        faults.append(f"{ended} of {played} trials ended in another way than in the table.")
    if not played and not broken and not crashed and not wrong:
        faults.append("results/trials.csv holds no trial of the plans in task.json.")

    more = []
    if played and not ended:
        more.append(f"**{'' if broken or crashed or wrong else 'All '}{played} trials ended as in the table.** "
                    + (f"{changed} gave other numbers, which can happen on another processor." if changed else "Every number is the same."))
    took = time.time() - began
    more += ["", *([] if idle[1] == "crashed" else [f"- A policy that does nothing: {idle[1]}, {idle[2]}"]),
             f"- Python {sys.version.split()[0]}, {os.cpu_count()} trials at a time, " + (f"{took / 60:.0f} minutes" if took > 99 else f"{took:.0f} seconds") + " with the setup"]
    differ = [block for text in told for block in re.findall(r"(?m)^  \w+ +seed .*(?:\n {20,}.*)*", text) if not block.endswith("the same")]
    if differ:
        rest = [f"  and {len(differ) - 40} more, see the log"] if len(differ) > 40 else []
        more += ["", f"<details{' open' if ended else ''}><summary>What differs</summary>", "", "```", *differ[:40], *rest, "```", "", "</details>"]
    finish(faults, *more)


if __name__ == "__main__":
    trials.write_any_letter()
    folder = os.environ.get("FOLDER", "").strip().rstrip("/")
    if sys.argv[1:] == ["find"]:
        find(folder)
    elif sys.argv[1:] == ["play"] and folder:
        play(folder)
    else:
        sys.exit(__doc__)
