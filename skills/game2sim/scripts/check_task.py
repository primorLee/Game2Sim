"""Check a task folder before a review: files, trial table, the three checks, and things that must not be public.

    python check_task.py tasks/<task-id>            report
    python check_task.py tasks/<task-id> --write    also put the results table into README.md

A problem in the folder makes the script end with an error. One of the three checks that does not pass is
reported, but it is not an error, because a negative result is a result. Use --strict to count it as one.
Needs Python 3.9 or later and nothing else.
"""

import argparse
import difflib
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import trials

NEEDED = ["README.md", "RULES.md", "ASSETS.md", "task.json", "env", "policies", "tests", "results/trials.csv"]
MEDIA = {".usd", ".usda", ".usdc", ".usdz", ".glb", ".gltf", ".obj", ".fbx", ".stl", ".dae", ".blend", ".png", ".jpg", ".jpeg", ".hdr", ".exr", ".wav", ".mp3", ".ogg", ".mp4",
         ".webp", ".gif", ".svg", ".tif", ".tiff", ".tga", ".dds", ".bmp", ".ply", ".mtl", ".mdl", ".ttf", ".otf", ".flac", ".mov", ".webm"}
SECTIONS = {"README.md": ["Task", "Environment", "Run it", "Results", "Work record"], "RULES.md": ["Rules", "Kept, changed, left out", "Scoring, start, and end"]}
SKIP = {".git", "__pycache__", ".venv", "venv", "node_modules", "recordings"}
BIG_MB, ALL_MB = 10, 50
MARKS = ("<!-- results -->", "<!-- /results -->")
PRIVATE = {
    "a path on someone's computer": r"(?:[A-Za-z]:[\\/]+Users[\\/]+|/home/|/Users/)(?!<|\$|you\b|user\b|name\b)[\w.-]+",
    "an email address": r"\b(?!git@)[\w.+-]+@(?!example\.)[\w-]+\.(?:[\w-]+\.)*(?:com|org|net|edu|gov|info|[a-z]{2})\b(?![(\[])",
    "a network address": r"(?<![\d.])(?<!==)(?!127\.|0\.0\.0\.0|\d(?:\.1?\d){3}(?![\d.]))(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?!0\b)(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d.])",
    "an access token": r"\b(?:gh[pousr]_\w{20,}|github_pat_\w{20,}|hf_\w{20,}|sk-[\w-]{20,}|AKIA[0-9A-Z]{16}|xox[abprs]-[\w-]{10,})",
    "a private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "a password": r"(?i)(?:password|passwd|secret|api_?key)['\"]?\s*[:=]\s*['\"][^'\"<{$]{4,}['\"]",
}


def look_at_git(folder, known, problems):
    """GitHub sees what is committed, and nothing else."""
    for name in [*NEEDED, "results/traces"]:
        files = [p.relative_to(folder).as_posix() for p in [folder / name, *(folder / name).rglob("*")] if p.is_file()]
        files = [file for file in files if trials.decides(file)]
        if files and not known & set(files):
            problems.append(f"git ignores {name}, so a pull request would lack it. In this folder, `git check-ignore -v {files[0]}` shows the rule. "
                            "Put the same rule with ! in front, such as !env/, into a .gitignore here")
    for name in sorted(known):
        if (folder / name).is_dir() and not (folder / name).is_symlink():
            problems.append(f"{name} is a git repository of its own, so a pull request would hold only its name. Copy the files you need, or let git ignore it and say in ASSETS.md how to get it")
    loose = trials.not_committed(folder)
    if loose:
        problems.append(f"not committed, so GitHub would check other code than this: {trials.few(loose)}")


def look_at_files(folder, known, problems):
    files = [p for p in folder.rglob("*") if p.is_file() and not SKIP & set(p.relative_to(folder).parts)]
    ignored = {p for p in files if known and p.relative_to(folder).as_posix() not in known}  # such as downloaded assets
    assets = (folder / "ASSETS.md").read_text(encoding="utf-8") if (folder / "ASSETS.md").exists() else ""
    cells = [line.split("|")[1] for line in assets.splitlines() if line.startswith("|")]  # the column "File or folder"
    listed = {entry.strip(" `*/") for cell in cells for entry in cell.split(",")} - {""}
    total = sum(path.stat().st_size for path in files if path not in ignored) / 1e6
    if total > ALL_MB:
        problems.append(f"the files add up to {total:.0f} MB. Keep recordings in recordings/, which git ignores, and put large assets into a public dataset")
    for path in files:
        name, size = path.relative_to(folder).as_posix(), path.stat().st_size / 1e6
        if path.suffix.lower() in MEDIA and not name.startswith("results/self-check/") and not any(f"/{entry}/" in f"/{name}/" for entry in listed):
            problems.append(f"{name} is not listed in ASSETS.md. Name it or its folder in the first column of the table")
        if path in ignored:  # it never gets into a pull request
            continue
        if size > BIG_MB:
            problems.append(f"{name} is {size:.0f} MB. Put it into a public dataset, and write into ASSETS.md how to download it")
        if 0 < size < BIG_MB and b"\0" not in path.read_bytes()[:2000]:  # a text file. Windows lets nobody read the empty .lock of a run
            text = path.read_text(encoding="utf-8", errors="replace")
            for what, pattern in PRIVATE.items():
                found = re.search(pattern, text)
                if found:
                    line = text.count("\n", 0, found.start()) + 1
                    problems.append(f"{name}:{line} seems to hold {what}")
            if path.suffix in (".md", ".json", ".py", ".txt") and "TODO" in text:
                line = text.count("\n", 0, text.index("TODO")) + 1
                problems.append(f"{name}:{line} still has {text.count('TODO')} open TODO")


def look_at_pages(folder, problems):
    words = lambda title: [word for word in re.findall(r"\w+", title.lower()) if word != "and"]
    for name, wanted in SECTIONS.items():
        if (folder / name).exists():
            text = (folder / name).read_text(encoding="utf-8")
            there = [words(line) for line in text.splitlines() if line.startswith("#")]
            missing = [title for title in wanted if words(title) not in there]
            if missing:
                problems.append(f"{name} has no section {', '.join(repr(title) for title in missing)}")
            videos = re.search(r"(?m)^- Videos:.*(?:\n+[ \t]+.*)*", text)  # the links can also stand on lines of their own below
            if videos and not re.search(r"\]\(|http|TODO", videos.group()):
                problems.append(f"{name} links no videos")


def look_at_plans(task, problems, remarks):
    if "on_github" not in task:
        remarks.append("task.json has no on_github, so a reviewer has to play the trials again by hand")
    elif trials.on_github(task)[1]:
        problems.append(trials.on_github(task)[1])
    plans = task.get("plans", {})
    needed = ["win", "shortcut"] if task.get("ability") == "Basic manipulation" else ["win", "lose", "shortcut"]
    missing = [name for name in needed if not plans.get(name)]
    if missing:
        problems.append(f"task.json names no plan for {', '.join(missing)}")
    if len(set(plans.values())) < len(plans):
        problems.append("task.json names one plan twice, and each condition needs its own")
    if not task["seeds"]:
        problems.append("task.json lists no seeds")
    if not (plans.get("lose") and task.get("tested_rule")) and not task.get("why_no_rule_off"):
        problems.append("task.json names no tested_rule and gives no reason under why_no_rule_off")


def duplicate_results(rows):
    # Replay indexes by this key, while the summary counts every row.
    counts = Counter((r["condition"], *trials.key(r)) for r in rows)
    for (condition, seed, trial), count in counts.items():
        if count > 1:
            yield f"duplicate result for {condition} seed {seed} trial {trial}: {count} rows in trials.csv"


def look_at_rows(folder, task, rows, problems, remarks):
    wanted = trials.conditions_of(task)
    other = sorted({r["condition"] for r in rows if r["plan"] != wanted[r["condition"]][0]})
    if other:
        problems.append(f"the table holds another plan than task.json for {', '.join(other)}. Play the trials again")
    shares = [path.name for path in sorted((folder / "results").glob("trials.part-*.csv"))]
    if shares:
        problems.append(f"not in the table yet: {trials.few(shares)}. Put them in with run_trials.py --merge, and check again")
    code, here = trials.code_of(folder, task), trials.commit_of(folder)
    # without git the hash covers all files, also those that git would ignore, so it can differ from one made with git
    old = sorted({r["commit"] for r in rows if r.get("code") != code and (r["commit"] != "no-git" or not here)})
    if old:
        problems.append(f"the code has changed since the trials of version {', '.join(old)}. Play them again with run_trials.py --again"
                        + (". If you changed nothing, commit the files that they used" if any(name.endswith("-changed") for name in old) else ""))
    if here and any(r.get("code") != code and r["commit"] == "no-git" for r in rows):
        remarks.append("some trials ran where git is missing, with other files than this folder holds. Play them again, or say why in README.md")
    lost = [r["trace_ref"] for r in rows if r["trace_ref"] and not (folder / r["trace_ref"]).is_file()]
    if lost:
        problems.append(f"{len(lost)} traces are missing, such as {lost[0]}")
    broken = [f"{r['condition']} {r['seed']}" for r in rows if trials.crashed(r)]
    if broken:
        problems.append("trials crashed and need another run: " + ", ".join(broken))
    if len({bool(str(r["benchmark_score"]).strip()) for r in rows if not trials.crashed(r)}) == 2:
        remarks.append("some trials have no benchmark_score. The third check compares those by the score of the game, and the mean leaves them out. Return it for every trial")
    listed, new = trials.split(task, rows)
    groups = trials.by_condition(listed)
    due = {(seed, trial) for seed in task["seeds"] for trial in range(1 + max((int(r["trial"]) for r in listed), default=0))}
    for condition in wanted:
        missing = sorted(due - {trials.key(r) for r in groups.get(condition, []) if not trials.crashed(r)})
        if missing:
            problems.append(f"{condition}: no result for seeds " + ", ".join(f"{seed} (trial {trial})" if trial else str(seed) for seed, trial in missing))
    fails = [r["seed"] for r in new if r["condition"] == "win" and not trials.crashed(r) and not trials.yes(r["completed"])]
    if fails:
        remarks.append(f"the winning plan fails on new seeds {', '.join(fails)}, so name them in README.md")
    starts = {}
    for row in rows:
        if row.get("start"):
            starts.setdefault(row["seed"], set()).add(row["start"])
    if not starts and rows:
        remarks.append("run() does not return the start, so nobody can tell whether two plans began from the same state")
    if len(starts) > 1 and len(set.union(*starts.values())) == 1:
        problems.append("every seed gives the same start. If a seed changes something else, return that in start too. Otherwise the seeds repeat one trial")
    differ = [seed for seed, found in starts.items() if len(found) > 1]
    if differ:
        problems.append(f"the same seed gives different starts on seeds {', '.join(differ)}")


def failed_tests(words, folder):
    """Sorts the failed tests, as unittest prints them: the libraries that are missing on this computer, and the text of the tests that failed for another reason."""
    missing, others = set(), []
    own = {name for path in folder.rglob("*.py") for name in (path.stem, path.parent.name)}
    near = {path.stem for path in [*folder.iterdir(), *folder.glob("tests/*")]} | {"tasks", "examples", "skills"}
    for block in re.split(r"(?m)^={70}\n", words)[1:]:
        block = re.split(r"(?m)^-{70}\n(?=Ran \d)", block)[0].strip()
        named = {name.split(".")[0] for name in re.findall(r"(?:No module named '|PackageNotFoundError: (?:No package metadata was found for )?)([\w.-]+)", block)}
        foreign = {name for name in named if name not in own and not difflib.get_close_matches(name, near, 1, 0.8)}  # a lost or misspelled file of the task itself is a fault
        missing |= foreign
        if not foreign:
            others.append(block)
    return sorted(missing), others


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("task", type=Path)
    parser.add_argument("--write", action="store_true", help="put the results table into README.md")
    parser.add_argument("--strict", action="store_true", help="a check that does not pass is an error too")
    parser.add_argument("--no-tests", action="store_true", help="do not run the tests of the task")
    asked = parser.parse_args()
    trials.write_any_letter()
    folder, problems, remarks = asked.task.resolve(), [], []
    if not folder.is_dir():
        sys.exit(f"{asked.task} is not a folder")

    problems += [f"{name} is missing" for name in NEEDED if not (folder / name).exists()]
    known = set(trials.taken(folder, "."))  # empty without git, and in a folder that git ignores as a whole
    if known:
        look_at_git(folder, known, problems)
    look_at_files(folder, known, problems)
    look_at_pages(folder, problems)
    verdicts, rows, summary = [], trials.read_rows(folder / "results" / "trials.csv"), ""
    if (folder / "task.json").exists():
        task = trials.load_task(folder)
        if task.get("id") != folder.name:
            problems.append(f"task.json says {task.get('id')!r}, and the folder is called {folder.name!r}")
        look_at_plans(task, problems, remarks)
        rows = [r for r in rows if r["condition"] in trials.conditions_of(task)]  # rows of a plan that was taken out say nothing
        look_at_rows(folder, task, rows, problems, remarks)
        duplicates = list(duplicate_results(rows))
        if duplicates:
            problems.extend(duplicates)
            rows = []  # Do not publish ambiguous counts with --write or print verdicts based on them.
        else:
            summary = trials.summary(task, rows)
            rows = trials.split(task, rows)[0]
            verdicts = trials.checks(task, rows) if rows else []

    readme = folder / "README.md"
    if rows and readme.exists():
        text = readme.read_text(encoding="utf-8")
        if all(mark in text for mark in MARKS):
            before, rest = text.split(MARKS[0], 1)
            table, after = rest.split(MARKS[1], 1)
            if asked.write:
                text = f"{before}{MARKS[0]}\n{summary}\n{MARKS[1]}{after}"
                readme.write_bytes(text.encode("utf-8"))
            elif table.strip() != summary.strip():
                problems.append("the results table in README.md differs from results/trials.csv. Run this again with --write")
        else:
            problems.append(f"README.md has no place for the results. Add the lines {MARKS[0]} and {MARKS[1]}")

    told = "not run"
    if not list((folder / "tests").glob("test*.py")):
        problems.append("tests/ holds no file test_*.py")
    elif not asked.no_tests:
        tests = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=folder, capture_output=True, text=True, errors="replace")
        told = ", ".join(line for line in tests.stderr.splitlines() if line.startswith(("Ran ", "OK", "FAILED", "NO TESTS"))) or "they did not finish"
        if "skipped=" in told:
            remarks.append("some tests were skipped, which is right only where the simulator is missing")
        if tests.returncode or "Ran 0 tests" in told and "skipped=" not in told:
            missing, others = failed_tests(tests.stderr, folder)
            if missing:
                remarks.append(f"some tests did not run, because this Python has no {', '.join(missing)}. Run them with the Python that has your simulator. If that is a file of yours, commit it")
                told = told if others else told.replace("FAILED", "not all could run")
            if others or not missing:
                last = (others[-1] if others else tests.stderr).strip().splitlines()[-15:] or [f"the process ended with exit code {tests.returncode}"]
                problems.append("the tests fail:\n" + "\n".join("    " + line for line in last))

    print(f"{folder.name}\n")
    if rows:
        print(summary + "\n")
    for title, passed, notes in verdicts:
        print({True: "PASS  ", False: "FAIL  ", None: "N/A   "}[passed] + title)
        for note in notes:
            print("        " + note)
    if verdicts:
        print()
    for condition, counts in trials.endings(folder, rows).items():
        print(f"ended    {condition}: " + ", ".join(f"{what} × {count}" for what, count in sorted(counts.items(), key=lambda c: -c[1])))
    print(f"tests    {told}")
    for note in remarks:
        print("note     " + note)
    for problem in problems:
        print("problem  " + problem)
    failed = [title for title, passed, _ in verdicts if passed is False]
    found = f"{len(problems)} problem{'' if len(problems) == 1 else 's'} in the folder"
    not_passed = f"{len(failed)} check{' does' if len(failed) == 1 else 's do'} not pass"
    if problems or (asked.strict and failed):
        sys.exit(f"\n{found}, " + (f"{not_passed}." if verdicts else "and the three checks have not run yet."))
    print("\nThe folder is ready for a review." + (f" {not_passed}, so say why in README.md." if failed else ""))


if __name__ == "__main__":
    main()
