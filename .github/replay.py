"""Plays the trials of a task again on a computer of GitHub that has never seen the task.

    FOLDER=tasks/<task-id> python .github/replay.py play    set the simulator up, play every trial again, and compare
    python .github/replay.py find                           name the tasks that a pull request changes, for the job above

task.json says under `on_github` how to set the simulator up, or holds null if it cannot run there:

    "on_github": {"python": "3.12", "setup": ["pip install -r env/requirements.txt"]}

Physics may not repeat to the last digit on another processor. So every trial has to end as it did in the
table, and other numbers are only listed. If a trial stops because this computer lacks something, such as a
graphics card, nobody is to blame: the job says so and does not fail. Needs Python 3.9 or later and nothing else.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "game2sim" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import trials  # noqa: E402

EXAMPLE = "examples/parcels-toy"
DECIDES = ("env", "policies", "results", "task.json")
# a simulator may print words of its own in front, without a new line behind them
END = r"(?:All (\d+) trials came out the same|\b(\d+) of (\d+) trials differ, and (none|\d+) of them ended|The table holds none of these trials)"
IDLE = r"(?m)^.*?\bnothing +seed \S+ +(completed|not completed|crashed) +(.*)"
LACKS = [  # by the message of a crash
    ("a graphics card or its driver", r"\bEGL|\begl[A-Z]|\bGLX\b|GLFW|OpenGL|OSMesa|\blibE?GL|Vulkan|\bDISPLAY\b|(?:open|to) display|\bX11\b|X server|NoSuchDisplay|No available video device|gladLoadGL|\bGLError|Library \"GL|\bvk::|\bCUDA|NVIDIA|nvidia-smi|\bGPUs?\b"),
    ("enough memory or disk space", r"MemoryError|[Oo]ut of memory|OutOfMemory|[Cc]annot allocate memory|No space left on device|bad_alloc|exit code (?:-9|137)\b"),
    ("a system library or a processor that it needs", r"(?:^|[^\w/.+-])lib[\w.+-]+: cannot open shared object file|GLIBC|Illegal instruction|exit code (?:-4|132)\b"),
    ("enough time", r"exit code 124\b"),
    ("a steady connection", r"name resolution|resolve host|Name or service not known|Max retries|Too Many Requests|HTTP(?: ?Error)?:? (?:429|5\d\d)|Service Unavailable|Bad Gateway|Gateway Time"),
]
BROKE_OFF = r"[Cc]onnection (?:reset|refused|aborted|broken)|[Ff]ailed to connect|Couldn't connect|timed out|not enough bytes|Empty reply|transfer closed|RemoteDisconnected|IncompleteRead|early EOF|RPC failed|rate limit exceeded|returned error: (?:429|5\d\d)"  # a download of the setup. Later, it is a program of the task itself that does not answer
LIMIT_S = 280 * 60  # GitHub ends the job after 300 minutes, and then nobody gets a page
DRAW = "sudo -n apt-get update -qq && sudo -n apt-get install -y -qq --no-install-recommends libegl1 libgl1 libgles2 libgl1-mesa-dri"  # draws on the processor
FORGOTTEN = "No module named|No matching distribution|Could not find a version"  # the setup lacks something, whatever its name is


def write(name, text):
    """GitHub names a file for what the next job needs, and one for the page of the run. Both go into the log too."""
    print(text, flush=True)
    if os.environ.get(name):
        with open(os.environ[name], "a", encoding="utf-8") as file:
            file.write(text + "\n")


def lacks(words):
    """What this computer lacks, by the words of an error. The text is empty if the task itself is the more likely reason."""
    words = "\n".join(line for line in words.splitlines() if not re.search(FORGOTTEN, line))
    return next((what for what, signs in LACKS if re.search(signs, words)), "")


def complaints(text, last=6):
    """Those of the last lines that speak of something wrong, or the very last one. pip also lists packages such as glfw, and simulators print what they found."""
    lines = [line.strip() for line in text.splitlines() if line.strip()][-last:]
    wrong = [line for line in lines if re.search(r"error|fail|fatal|cannot|could not|unable|killed|connection|not found|timed out|curl:|exit code|what\(\)", line, re.I)]
    return "\n".join(wrong or lines[-1:])


def call(command, left, **more):
    """Runs a command for at most so many seconds. Returns its exit code and its text, which goes through a file, because a pipe would wait for programs that stay in the background."""
    with tempfile.TemporaryFile() as file:
        try:
            code = subprocess.run(command, stdout=file, stderr=subprocess.STDOUT, timeout=max(1, left), **more).returncode
        except subprocess.TimeoutExpired:
            code = 124  # as the program `timeout` says it
        file.seek(0)
        return code, file.read().decode("utf-8", "replace").replace("\r\n", "\n")


def short(words):
    """One line for the page: the last one that says what is missing or names an error, or simply the last one."""
    lines = words.splitlines() or ["the log says no more"]
    return next((line for line in reversed(lines) if lacks(line) or re.match(r"[\w.]*(?:Error|Exception)\b", line)), lines[-1])[:300]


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

    def finish(faults, unknown, *more):
        write("GITHUB_STEP_SUMMARY", "\n".join([f"### {folder}", "", *(f"**{fault}**\n" for fault in faults), *(f"**Not checked here:** {words}\n" for words in unknown), *more]))
        for kind, lines in (("error", faults), ("warning", unknown)):
            for line in lines:
                print(f"::{kind}::{line}")  # GitHub shows this to everybody, and the page only to people who are signed in
        sys.exit(1 if faults else 0)

    def stop(words, lack):
        """Ends the job, either as a fault of the task or as something that this computer cannot tell."""
        if lack:
            advice = "Another run can help." if "connection" in lack else "If your simulator always needs that, write `null` under `on_github`."
            finish([], [f"{words} GitHub's computer lacks {lack}, so a reviewer plays the trials. {advice}"])
        finish([words], [])

    def shell(line):
        """Runs one command and returns its last words if it fails."""
        print(f"$ {line}", flush=True)
        code, text = call(["bash", "-eo", "pipefail", "-c", line], began + LIMIT_S - time.time(), cwd=place)
        print(text, flush=True)
        return complaints(f"{text}\nexit code {code}", 30) if code else ""

    for line in how["setup"]:
        failed = shell(line)
        if failed:  # a download can break off, so every command gets a second try
            time.sleep(20 if os.environ.get("GITHUB_ACTIONS") else 0)
            failed = shell(line) and failed
        if failed:
            stop(f"The setup stopped at `{line}`. The log says why.", lacks(failed) or ("a steady connection" if re.search(BROKE_OFF, failed) else ""))

    threads = dict.fromkeys(("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"), "1")  # every trial has one core
    env = {**os.environ, **threads, "PYTHONUNBUFFERED": "1"}

    def run(*words):
        """The runner with these options. Its text goes into the log in one piece, because several run at the same time."""
        code, text = call([sys.executable, str(SCRIPTS / "run_trials.py"), str(place), *words], began + LIMIT_S - time.time(), env=env)
        text += "" if code in (0, 1) else f"\n{' '.join(words)}: ended with exit code {code}\n"
        print("\n".join(line for line in text.splitlines() if code or line.startswith("  ")), flush=True)
        return text

    def first():
        """One round in which nobody acts. Returns how it ended, or None if it did not even start, and the words of the error."""
        told = run("--try", "nothing")
        idle = re.search(IDLE, told)
        return idle, idle[2].partition("error: ")[2] if idle else complaints(told)

    drawn = []

    def draw():
        """Puts in a program that draws without a graphics card, once and only on GitHub. Returns whether another try is worth it."""
        if drawn or not os.environ.get("GITHUB_ACTIONS"):
            return False
        drawn.append(not shell(DRAW))
        env.setdefault("MUJOCO_GL", "egl")
        return drawn[0]

    def play_all(jobs):
        """Every trial has a process of its own, so a simulator that dies takes no other trial with it."""
        with ThreadPoolExecutor(os.cpu_count()) as pool:
            return dict(zip(jobs, pool.map(lambda job: run("--replay", "--endings", "--only", job[0], "--seeds", job[1]), jobs)))

    def fine(text):
        end = re.search(END, text)
        return bool(end) and end[4] in (None, "none")

    def why(text):
        """What this computer lacks if a trial stopped because of it, and the words of the error."""
        end = re.search(END, text)
        words = [] if fine(text) else re.findall(r"crashed, error: (.*)", text) if end else [complaints(text)]
        stops = [error for error in words if lacks(error)]
        if not stops or end and len(stops) < int(end[4]):  # another trial of this seed ended in another way
            return "", ""
        return lacks(stops[0]), short(stops[0])

    idle, error = first()
    if "graphics" in lacks(error) and draw():
        idle, error = first()
    if not idle:
        stop(f"The environment does not start: `{short(error)}`.", lacks(error))
    faults, unknown = [], []
    if idle[1] == "crashed":
        words = f"The first round crashed: `{short(error)}`. It plays the policy `nothing` of policies/plans.py, which stands still until the level ends."
        if lacks(error):
            stop(words, lacks(error))
        faults.append(words)
    elif idle[1] == "completed":
        faults.append("A policy that does nothing completes the level.")

    rows, plans = trials.read_rows(place / "results" / "trials.csv", task["id"]), trials.conditions_of(task)
    jobs = list(dict.fromkeys((row["condition"], row["seed"]) for row in rows if row["condition"] in plans))
    told = play_all(jobs)
    blind = [job for job in jobs if "graphics" in why(told[job])[0]]
    if blind and draw():
        told.update(play_all(blind))
    stopped = {}  # what this computer lacks, and the trials that stopped because of it
    for job in jobs:
        lack, words = why(told[job])
        if lack:
            stopped.setdefault(lack, []).append((f"{job[0]} seed {job[1]}", words))
            del told[job]
    unknown += [f"Trials that stopped because GitHub's computer lacks {lack}: {trials.few([name for name, _ in found])}. The first one says `{found[0][1]}`." for lack, found in stopped.items()]
    jobs, told = list(told), list(told.values())
    ends = [re.search(END, text) for text in told]
    count = lambda *groups: sum(int(end[at]) for end in ends if end for at in groups if end[at] and end[at] != "none")
    played, changed, ended = count(1, 3), count(2), count(4)
    broken = [f"{condition} seed {seed}" for (condition, seed), end in zip(jobs, ends) if not end]
    if broken:
        faults.append(f"{trials.few(broken)} broke off. The log says why.")
    if ended:
        faults.append(f"{ended} of {played} trials ended in another way than in the table.")
    if not played and not broken and not stopped:
        faults.append("results/trials.csv holds no trial of the plans in task.json.")

    more = []
    if played and not ended:
        more.append(f"**{'' if broken or stopped else 'All '}{played} trials ended as in the table.** "
                    + (f"{changed} gave other numbers, which can happen on another processor." if changed else "Every number is the same."))
    took = time.time() - began
    more += ["", *([] if idle[1] == "crashed" else [f"- A policy that does nothing: {idle[1]}, {idle[2]}"]),
             f"- Python {sys.version.split()[0]}, {os.cpu_count()} trials at a time, " + (f"{took / 60:.0f} minutes" if took > 99 else f"{took:.0f} seconds") + " with the setup"]
    differ = [block for text in told for block in re.findall(r"  \w+ +seed \d+ .*(?:\n {20,}.*)*", text) if not block.endswith("the same")]
    if differ:
        rest = [f"  and {len(differ) - 40} more, see the log"] if len(differ) > 40 else []
        more += ["", f"<details{' open' if ended else ''}><summary>What differs</summary>", "", "```", *differ[:40], *rest, "```", "", "</details>"]
    finish(faults, unknown, *more)


if __name__ == "__main__":
    trials.write_any_letter()
    folder = os.environ.get("FOLDER", "").strip().rstrip("/")
    if sys.argv[1:] == ["find"]:
        find(folder)
    elif sys.argv[1:] == ["play"] and folder:
        play(folder)
    else:
        sys.exit(__doc__)
