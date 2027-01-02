"""Tests of the scripts that come with the skill. Run from the root of the repository:

    python -m unittest discover tests
"""

import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "game2sim" / "scripts"
TOY = ROOT / "examples" / "parcels-toy"
sys.path.insert(0, str(SCRIPTS))

import run_trials  # noqa: E402
import trials  # noqa: E402


def call(script, *words, cwd=ROOT):
    # Python writes its cache on most computers, so it does here too
    env = {name: value for name, value in os.environ.items() if name != "PYTHONDONTWRITEBYTECODE"}
    done = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, words)], cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8")
    return done.returncode, done.stdout + done.stderr


class Scripts(unittest.TestCase):
    def setUp(self):
        self.place = tempfile.TemporaryDirectory()
        self.addCleanup(self.place.cleanup)
        self.toy = Path(self.place.name) / "parcels-toy"
        shutil.copytree(TOY, self.toy, ignore=shutil.ignore_patterns("__pycache__"))
        self.change(seeds=[0, 1, 2])
        shutil.rmtree(self.toy / "results")

    def change(self, **more):
        card = self.toy / "task.json"
        card.write_text(json.dumps({**json.loads(card.read_text(encoding="utf-8")), **more}), encoding="utf-8")

    def swap(self, name, old, new):
        text = (self.toy / name).read_text(encoding="utf-8")
        self.assertIn(old, text)
        (self.toy / name).write_text(text.replace(old, new), encoding="utf-8")

    def play(self, *words):
        return call("run_trials.py", self.toy, *words)

    def check(self, *words):
        return call("check_task.py", self.toy, "--no-tests", *words)

    def git(self, *words, cwd=None):
        subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.com", *words], cwd=cwd or self.toy, capture_output=True, check=True)

    def github(self, job, folder="", repo=ROOT, on_github=False):
        """Runs .github/replay.py as GitHub does. Returns the exit code, what the next job gets, the page of the run, and the log."""
        files = {name: Path(self.place.name) / name for name in ("GITHUB_OUTPUT", "GITHUB_STEP_SUMMARY")}
        for file in files.values():
            file.write_text("", encoding="utf-8")
        env = {**os.environ, **{name: str(file) for name, file in files.items()}, "FOLDER": str(folder)}
        env.pop("GITHUB_ACTIONS", None)  # so that the job installs nothing here
        if on_github:
            env["GITHUB_ACTIONS"] = "true"
        done = subprocess.run([sys.executable, str(repo / ".github" / "replay.py"), job], env=env, capture_output=True, text=True, encoding="utf-8")
        following, page = (file.read_text(encoding="utf-8") for file in files.values())
        return done.returncode, following, page, done.stdout + done.stderr

    def table(self):
        return (self.toy / "results" / "trials.csv").read_text(encoding="utf-8")

    def test_the_example_passes(self):
        self.assertEqual(self.play()[0], 0)
        code, said = call("check_task.py", self.toy, "--write")
        self.assertEqual(code, 0, said)
        self.assertEqual(said.count("PASS"), 3, said)
        self.assertIn("| 3/3 |", (self.toy / "README.md").read_text(encoding="utf-8"))
        self.assertEqual(self.check()[0], 0, "the table in the README now agrees with the trials")

    def test_shares_give_the_same_table_as_one_run(self):
        self.play()
        whole = self.table()
        shutil.rmtree(self.toy / "results")
        for share in ("1/3", "2/3", "3/3"):
            self.assertEqual(self.play("--part", share)[0], 0)
        self.assertEqual(self.play("--merge")[0], 0)
        self.assertEqual(self.table(), whole)
        self.assertIn("0 trials to play", self.play()[1])

    def test_a_trial_that_breaks_down_is_no_loss_and_runs_again(self):
        self.swap("env/world.py", "def __init__(self, seed):", "def __init__(self, seed):\n        if seed == 1: raise RuntimeError('the arm is stuck')")
        code, said = self.play()
        self.assertNotEqual(code, 0)
        self.assertIn("4 trials crashed", said)
        self.assertIn("the arm is stuck", self.table())
        code, said = self.check()
        self.assertNotEqual(code, 0)
        self.assertIn("win: no result for seeds 1", said)
        self.swap("env/world.py", "raise RuntimeError('the arm is stuck')", "pass")
        self.assertIn("4 trials to play", self.play()[1])
        self.assertNotIn("the arm is stuck", self.table())

    def test_a_shortcut_that_pays_off_fails_the_third_check(self):
        self.swap("env/trial.py", 'world.speeds[name] < 0.05 and world.held != name', "True")
        self.swap("env/trial.py", "Held(start_s=STILL_S)", "Held()")
        self.swap("env/trial.py", "if change:", 'if change == "began":')
        self.play()
        code, said = self.check("--strict")
        self.assertNotEqual(code, 0)
        self.assertRegex(said, r"(it ties on|it scores more on) seeds")

    def test_another_cause_of_the_loss_fails_the_second_check(self):
        self.swap("policies/plans.py", "return carry_all(world, [CORNER, LOADING])", "return carry_all(world, [CORNER])")
        self.play()
        said = self.check()[1]
        self.assertIn("FAIL  With the tested rule off", said)
        self.assertIn("read their traces for another cause", said)

    def test_a_start_that_depends_on_the_plan_is_found(self):
        self.swap("env/trial.py", "place.World(seed)", "place.World(seed + (plan == 'long_way'))")
        self.play()
        self.assertIn("the same seed gives different starts", self.check()[1])

    def test_a_folder_without_a_losing_plan_tests_or_traces_is_not_ready(self):
        self.change(plans={"win": "short_way", "shortcut": "short_way"}, tested_rule=None)
        self.play("--only", "win")
        shutil.rmtree(self.toy / "results" / "traces")
        shutil.rmtree(self.toy / "tests")
        (self.toy / "tests").mkdir()
        code, said = call("check_task.py", self.toy, "--write")
        self.assertNotEqual(code, 0)
        for what in ("names no plan for lose", "names one plan twice", "names no tested_rule", "3 traces are missing", "tests/ holds no file"):
            self.assertIn(what, said)

    def test_seeds_that_change_nothing_are_found(self):
        self.swap("env/trial.py", "place.World(seed)", "place.World(0)")
        self.play()
        self.assertIn("every seed gives the same start", self.check("--write")[1])

    def test_new_seeds_get_a_line_of_their_own_and_stay_out_of_the_checks(self):
        self.play()
        self.play("--only", "win", "--seeds", "100-103")
        code, said = self.check("--write")
        self.assertEqual(code, 0, said)
        self.assertIn("| Winning plan | `short_way` | 3/3 |", said)
        self.assertIn("| Winning plan, new seeds | `short_way` | 4/4 |", said)
        self.assertEqual(said.count("PASS"), 3, said)
        self.swap("env/rules.py", '"time_limit": (None, 38.0', '"time_limit": (None, 31.0')
        self.assertIn("16 trials to play", self.play("--again")[1], "the new seeds are played again too")
        self.assertRegex(self.check()[1], r"the winning plan fails on new seeds \d+")

    def test_old_results_are_found_when_git_no_longer_knows_their_commit(self):
        self.git("init", "-q")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "first version")
        self.play()
        self.check("--write")
        self.git("add", ".")
        self.git("commit", "-q", "--amend", "-m", "one commit with everything, as after a squash merge")
        self.assertEqual(self.check()[0], 0)
        self.change(prohibited_events=["placed"])
        self.assertIn("the code has changed since the trials", self.check()[1])

    def test_results_of_code_that_nobody_committed_are_followed_too(self):
        self.git("init", "-q")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "first version")
        self.swap("env/rules.py", '"time_limit": (None, 38.0', '"time_limit": (None, 39.0')
        self.play()
        self.assertIn("-changed", self.table())
        self.check("--write")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "the version that was played")
        self.assertEqual(self.check()[0], 0, "the code is the same, so the results count")
        self.swap("env/rules.py", '"time_limit": (None, 39.0', '"time_limit": (None, 31.0')
        self.assertIn("the code has changed since the trials", self.check()[1])

    def test_a_filled_in_page_is_no_new_code(self):
        self.git("init", "-q")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "first version")
        self.swap("README.md", "## Results", "## What came out")
        (self.toy / "NOTES.md").write_text("# Notes", encoding="utf-8")
        (self.toy / "env" / ".rules.py.swp").write_bytes(b"an editor has the file open")
        self.play()
        self.assertNotIn("-changed", self.table())
        self.assertIn("nothing was played, because the table holds these trials already", self.play("--again")[1])

    def test_code_that_a_pull_request_would_lack_is_found(self):
        self.git("init", "-q")
        (self.toy / ".gitignore").write_text("__pycache__/\nenv/\ndownloads/\n", encoding="utf-8")
        (self.toy / "downloads").mkdir()
        (self.toy / "downloads" / "scene.bin").write_bytes(b"0" * 11_000_000)
        self.git("add", ".")
        self.git("commit", "-q", "-m", "first version")
        self.play()
        said = self.check("--write")[1]
        self.assertIn("git ignores env, so a pull request would lack it", said)
        self.assertNotIn("scene.bin", said, "it never gets into a pull request")
        self.swap("env/rules.py", '"time_limit": (None, 38.0', '"time_limit": (None, 31.0')
        self.assertIn("the code has changed since the trials", self.check()[1])
        (self.toy / ".gitignore").write_text("__pycache__/\ndownloads/\n", encoding="utf-8")
        self.assertIn("not committed, so GitHub would check other code than this: env/", self.check()[1])
        (self.toy / "env" / "models").mkdir()
        (self.toy / "env" / "models" / "arm.xml").write_text("<mujoco/>", encoding="utf-8")
        self.git("-C", "env/models", "init", "-q")
        self.assertIn("env/models/ is a git repository of its own", self.check()[1])

    def test_results_of_older_code_are_found_without_git_too(self):
        self.play("--only", "win")
        self.swap("env/rules.py", '"time_limit": (None, 38.0', '"time_limit": (None, 31.0')
        self.assertIn("the code has changed since the trials of version no-git", self.check()[1])

    def test_a_simulator_that_ends_the_process_is_a_crash(self):
        self.swap("env/world.py", "def __init__(self, seed):", "def __init__(self, seed):\n        if seed == 1: raise SystemExit")
        code, said = self.play("--only", "win")
        self.assertNotEqual(code, 0)
        self.assertIn("1 trials crashed", said)
        self.assertRegex(said, "seed 2 +completed")

    def test_files_that_other_programs_saved_are_read(self):
        self.play()
        self.assertIn(",38.0,", self.table())
        table, card = self.toy / "results" / "trials.csv", self.toy / "task.json"
        card.write_text("\ufeff" + card.read_text(encoding="utf-8"), encoding="utf-8")  # as some editors do
        table.write_text("\ufeff" + self.table().replace(",38.0,", ",38,") + "," * 16 + "\n", encoding="utf-8")  # as a spreadsheet does
        code, said = self.play("--replay")
        self.assertEqual(code, 0, said)
        table.write_text(self.table().replace(",", ";"), encoding="utf-8")
        self.assertIn("trials.csv has no column", self.check()[1])

    @unittest.skipUnless(os.name == "nt", "only Windows refuses to replace a file that is open")
    def test_a_table_that_is_open_in_a_spreadsheet_costs_no_trial(self):
        table = self.toy / "trials.csv"
        rows = [{**dict.fromkeys(trials.FIELDS, ""), "condition": "win", "seed": "0", "trial": "0"}]
        trials.write_rows(table, rows)
        spreadsheet = table.open()
        threading.Timer(0.3, spreadsheet.close).start()
        trials.write_rows(table, rows * 2)
        self.assertEqual(len(trials.read_rows(table)), 2)

    def test_what_is_the_same_gets_the_same_number(self):
        class Grid:  # numpy shortens the text of a large array
            def __init__(self, last):
                self.last = last

            def tolist(self):
                return [0, self.last]

            def __str__(self):
                return "[0 ... 0]"

        self.assertEqual(trials.digest([0.0, 0.05]), trials.digest([-0.0, 0.05]))
        self.assertNotEqual(trials.digest([0.05]), trials.digest([-0.05]))
        self.assertNotEqual(trials.digest(Grid(1)), trials.digest(Grid(2)))
        self.assertRaises(TypeError, trials.digest, {"world": object()})
        self.assertEqual(trials.mean([0.1] * 10), 0.1, "sum() gives another number before Python 3.12")

    def test_an_old_share_does_not_replace_new_results(self):
        for share in ("1/2", "2/2"):
            self.play("--part", share)
        self.assertIn("Put them in with run_trials.py --merge", self.check()[1])
        self.swap("policies/plans.py", "return carry_all(world, [LOADING])", "return carry_all(world, [CORNER, LOADING])")
        self.play()
        new = self.table()
        self.play("--merge")
        self.assertEqual(self.table(), new)

    def test_a_second_run_with_again_goes_on(self):
        self.play("--repeats", "2")
        self.swap("policies/plans.py", "return carry_all(world, [LOADING])", "return carry_all(world, [CORNER, LOADING])")
        self.assertIn("8 trials to play", self.play("--again", "--seeds", "1")[1])
        self.assertIn("16 trials to play", self.play("--again")[1])
        self.assertNotIn("the code has changed", self.check()[1])

    def test_on_another_computer_the_numbers_may_differ_and_the_endings_may_not(self):
        self.play()
        table, before = self.toy / "results" / "trials.csv", self.table()
        table.write_text(before.replace(",38.0,", ",37.9,"), encoding="utf-8")
        self.assertNotEqual(self.play("--replay")[0], 0)
        code, said = self.play("--replay", "--endings")
        self.assertEqual(code, 0, said)
        self.assertIn("6 of 12 trials differ, and none of them ended in another way", said)
        self.assertIn("seconds was 37.9, is 38.0", said)
        self.assertIn("--endings needs --replay", self.play("--endings")[1])
        rows = trials.read_rows(table)
        rows[0]["completed"] = "0"
        trials.write_rows(table, rows)
        code, said = self.play("--replay", "--endings", "--only", "win")
        self.assertNotEqual(code, 0)
        self.assertIn("1 of 3 trials differ, and 1 of them ended in another way", said)
        table.write_text(before, encoding="utf-8")
        self.swap("env/world.py", "def __init__(self, seed):", "def __init__(self, seed):\n        if seed == 1: raise RuntimeError('the arm is stuck')")
        said = self.play("--replay", "--endings", "--only", "win")[1]
        self.assertIn("seed 1    crashed, error: RuntimeError: the arm is stuck", said)
        self.assertIn("1 of 3 trials differ, and 1 of them ended in another way", said)

    def test_a_task_says_how_github_sets_it_up(self):
        self.play()
        self.check("--write")
        self.assertNotIn("on_github", self.check()[1])
        self.change(on_github=None)
        self.assertNotIn("on_github", self.check()[1])
        for wrong in ({"python": 3.12, "setup": []}, {"python": "3.8", "setup": []}, {"python": "3.12", "setup": "pip install mujoco"}, {"python": "3.12"}, "3.12"):
            self.change(on_github=wrong)
            code, said = self.check()
            self.assertNotEqual(code, 0, wrong)
            self.assertIn('problem  on_github in task.json needs "python"', said, wrong)
        card = json.loads((self.toy / "task.json").read_text(encoding="utf-8"))
        del card["on_github"]
        (self.toy / "task.json").write_text(json.dumps(card), encoding="utf-8")
        code, said = self.check()
        self.assertEqual(code, 0, said)
        self.assertIn("note     task.json has no on_github", said)

    def test_github_plays_a_task_again(self):
        self.play()
        code, _, page, log = self.github("play", self.toy)
        self.assertEqual(code, 0, log)
        self.assertIn("**All 12 trials ended as in the table.** Every number is the same.", page)
        self.assertIn("- A policy that does nothing: not completed, score 0, 38.0 s, last event: time is up", page)
        rows = trials.read_rows(self.toy / "results" / "trials.csv")
        rows[1]["seconds"] = "1.5"
        trials.write_rows(self.toy / "results" / "trials.csv", rows)
        code, _, page, log = self.github("play", self.toy)
        self.assertEqual(code, 0, log)
        self.assertIn("**All 12 trials ended as in the table.** 1 gave other numbers", page)
        self.assertRegex(page, r"<details><summary>What differs</summary>\n\n```\n  win +seed 1 +seconds was 1.5, is ")
        rows[2]["completed"] = "0"
        trials.write_rows(self.toy / "results" / "trials.csv", rows)
        code, _, page, log = self.github("play", self.toy)
        self.assertNotEqual(code, 0)
        self.assertIn("**1 of 12 trials ended in another way than in the table.**", page)
        self.assertIn("\n::error::1 of 12 trials ended in another way", log, "people who are not signed in see only this")
        self.assertRegex(page, r"  win +seed 2 +completed was 0, is 1\n")
        self.assertNotIn("ended as in the table", page)

    def test_a_simulator_that_prints_in_front_of_our_lines_does_no_harm(self):
        self.play("--only", "win")
        self.swap("env/world.py", "def __init__(self, seed):", "def __init__(self, seed):\n        print('name_of_a_link', end='')")
        code, _, page, log = self.github("play", self.toy)
        self.assertEqual(code, 0, log)
        self.assertIn("**All 3 trials ended as in the table.**", page)
        self.assertIn("- A policy that does nothing: not completed", page)

    def test_what_github_lacks_is_no_fault_of_the_task(self):
        self.play("--only", "win")
        fresh = (self.toy / "env" / "world.py").read_text(encoding="utf-8")
        for stops, lack in (("raise RuntimeError('No usable EGL device')", "a graphics card or its driver"), ("import os; os._exit(137)", "enough memory or disk space")):
            (self.toy / "env" / "world.py").write_text(fresh, encoding="utf-8")
            self.swap("env/world.py", "def __init__(self, seed):", f"def __init__(self, seed):\n        if seed == 1: {stops}")
            code, _, page, log = self.github("play", self.toy)
            self.assertEqual(code, 0, log)
            self.assertIn(f"**Not checked here:** Trials that stopped because GitHub's computer lacks {lack}: win seed 1. The first one says", page)
            self.assertIn("\n::warning::Trials that stopped", log)
            self.assertIn("**2 trials ended as in the table.**", page)
            self.swap("env/world.py", "if seed == 1:", "if True:")
            code, _, page, log = self.github("play", self.toy)
            self.assertEqual(code, 0, log)
            self.assertIn(f"GitHub's computer lacks {lack}, so a reviewer plays the trials.", page)
            self.assertNotIn("ended as in the table", page)
        (self.toy / "env" / "world.py").write_text(fresh, encoding="utf-8")
        self.swap("env/world.py", "def __init__(self, seed):", "def __init__(self, seed):\n        import os, sys\n        if seed == 1: print('  what():  std::bad_alloc', file=sys.stderr, flush=True); os.abort()")
        self.assertIn("The first one says `what():  std::bad_alloc`.", self.github("play", self.toy)[2])

    def test_a_fault_of_the_task_does_not_hide_behind_a_word(self):
        code = "import json, sys; sys.path.insert(0, sys.argv[1]); import replay; print(json.dumps([replay.lacks(words) for words in json.load(sys.stdin)]))"
        lacks = lambda *words: json.loads(subprocess.run([sys.executable, "-c", code, str(ROOT / ".github")], input=json.dumps(words), capture_output=True, text=True, check=True).stdout)
        self.assertNotIn("", lacks(
            "RuntimeError: No usable EGL device. Install Mesa EGL and DRI.", "ImportError: Cannot initialize a EGL device display.", "mujoco.FatalError: gladLoadGL error", "GLFWError: (65550) X11: The DISPLAY environment variable is missing",
            "qt.qpa.xcb: could not connect to display", "pygame.error: No available video device", "ImportError: libGL.so.1: cannot open shared object file: No such file or directory", "RuntimeError: No CUDA GPUs are available",
            "MemoryError", "nothing: ended with exit code -9", "OSError: [Errno 28] No space left on device", "urllib.error.URLError: <urlopen error [Errno -3] Temporary failure in name resolution>"))
        self.assertEqual({""}, set(lacks(
            "ModuleNotFoundError: No module named 'OpenGL'", "ERROR: No matching distribution found for glfw==99", "KeyError: 'gpu'", "AttributeError: 'Game' object has no attribute 'display'", "ValueError: the graphics card does not fit into the slot",
            "ConnectionRefusedError: [Errno 111] Connection refused", "OSError: env/arm/plugin.so: cannot open shared object file: No such file or directory", "RuntimeError: the robot has run out of energy", "ended with exit code 1")))

    @unittest.skipUnless(os.name == "posix", "GitHub runs the setup with bash")
    def test_a_command_of_the_setup_gets_a_second_try(self):
        self.play("--only", "win")
        self.change(on_github={"python": "3.12", "setup": ["test -f tried || { touch tried; echo 'pip: the file is cut off'; exit 1; }"]})
        code, _, page, log = self.github("play", self.toy)
        self.assertEqual(code, 0, log)
        self.assertIn("**All 3 trials ended as in the table.**", page)
        self.change(on_github={"python": "3.12", "setup": ["echo 'curl: (56) Recv failure: Connection reset by peer'; exit 56"]})
        code, _, page, log = self.github("play", self.toy)
        self.assertEqual(code, 0, log)
        self.assertIn("GitHub's computer lacks a steady connection, so a reviewer plays the trials. Another run can help.", page)

    def copy_of_the_job(self, name, value):
        """A copy of the repository whose job has another constant."""
        repo = Path(self.place.name) / "repo"
        for part in (".github", "skills/game2sim/scripts"):
            shutil.copytree(ROOT / part, repo / part)
        script = repo / ".github" / "replay.py"
        text, changed = re.subn(rf"(?m)^{name} = .*$", lambda _: f"{name} = {value!r}", script.read_text(encoding="utf-8"))
        self.assertEqual(changed, 1)
        script.write_text(text, encoding="utf-8")
        return repo

    @unittest.skipUnless(os.name == "posix", "the program sleep")
    def test_a_trial_without_an_end_leaves_the_others_their_result(self):
        self.play("--only", "win")
        repo = self.copy_of_the_job("LIMIT_S", 6)
        self.swap("env/world.py", "def __init__(self, seed):", "def __init__(self, seed):\n        import subprocess, time\n        if seed == 0: subprocess.Popen(['sleep', '30'])\n        if seed == 2: time.sleep(30)")
        code, _, page, log = self.github("play", self.toy, repo)
        self.assertEqual(code, 0, log)
        self.assertIn("**Not checked here:** Trials that stopped because GitHub's computer lacks enough time: win seed 2.", page)
        self.assertIn("**2 trials ended as in the table.**", page, "a program that stays in the background holds nobody up")

    @unittest.skipUnless(os.name == "posix", "GitHub runs the setup with bash")
    def test_what_only_has_to_draw_needs_no_graphics_card(self):
        self.play("--only", "win")
        drawn = Path(self.place.name) / "drawn"
        repo = self.copy_of_the_job("DRAW", f"echo put in >> {drawn}")
        fresh = (self.toy / "env" / "world.py").read_text(encoding="utf-8")
        for who in ("seed == 1", "True"):  # one trial draws, or all of them and the first round too
            drawn.unlink(missing_ok=True)
            (self.toy / "env" / "world.py").write_text(fresh, encoding="utf-8")
            self.swap("env/world.py", "def __init__(self, seed):", f"def __init__(self, seed):\n        import os\n        if {who} and not os.path.exists('{drawn}'):\n            raise RuntimeError('No usable EGL device')")
            code, _, page, log = self.github("play", self.toy, repo, on_github=True)
            self.assertEqual(code, 0, log)
            self.assertIn("**All 3 trials ended as in the table.** Every number is the same.\n", page)
            self.assertEqual(drawn.read_text(encoding="utf-8"), "put in\n", "once is enough")

    def test_github_says_what_went_wrong(self):
        self.play("--only", "win")
        self.swap("policies/plans.py", "    return iter(())", "    return iter(1)")
        self.swap("env/world.py", "def __init__(self, seed):", "def __init__(self, seed):\n        if seed == 1: import os; os._exit(9)")
        code, _, page, log = self.github("play", self.toy)
        self.assertNotEqual(code, 0)
        self.assertIn("**The first round crashed: `TypeError: 'int' object is not iterable`.", page)
        self.assertIn("**win seed 1 broke off. The log says why.**", page)
        self.assertIn("--only win --seeds 1: ended with exit code 9", log)
        self.assertIn("**2 trials ended as in the table.**", page, "the others are played all the same")
        self.swap("policies/plans.py", "    return iter(1)", "    world.parcels = dict.fromkeys(world.parcels, LOADING)\n    return iter(())")
        self.assertIn("**A policy that does nothing completes the level.**", self.github("play", self.toy)[2])
        shutil.rmtree(self.toy / "results")
        self.assertIn("**results/trials.csv holds no trial of the plans in task.json.**", self.github("play", self.toy)[2])
        self.swap("env/trial.py", "import math\n", "import math\nimport a_simulator_that_nobody_installed\n")
        code, _, page, log = self.github("play", self.toy)
        self.assertNotEqual(code, 0)
        self.assertIn("**The environment does not start: `ModuleNotFoundError: No module named 'a_simulator_that_nobody_installed'`.**", page)
        self.swap("env/trial.py", "import a_simulator_that_nobody_installed", "raise SystemExit('Put the arm into downloads/ first')")
        self.assertIn("**The environment does not start: `Put the arm into downloads/ first`.**", self.github("play", self.toy)[2])

    @unittest.skipUnless(os.name == "posix", "GitHub runs the setup with bash")
    def test_github_sets_the_simulator_up_in_the_folder_of_the_task(self):
        self.play()
        self.change(on_github={"python": "3.12", "setup": ["echo ready > made-by-setup", "test -f task.json && ls nowhere | cat", "echo too far > not-reached"]})
        code, _, page, log = self.github("play", self.toy)
        self.assertNotEqual(code, 0)
        self.assertIn("**The setup stopped at `test -f task.json && ls nowhere | cat`. The log says why.**", page)
        self.assertTrue((self.toy / "made-by-setup").is_file())
        self.assertFalse((self.toy / "not-reached").exists())
        self.change(on_github=None)
        self.assertIn("task.json is empty, so GitHub cannot play this task", self.github("play", self.toy)[3])

    def test_github_finds_the_tasks_that_a_pull_request_changes(self):
        repo = Path(self.place.name) / "repo"
        for part in (".github", "skills/game2sim/scripts"):
            shutil.copytree(ROOT / part, repo / part, ignore=shutil.ignore_patterns("__pycache__"))
        ready = {"python": "3.12", "setup": []}
        for name, how in {"tasks/gives-a-file": ready, "tasks/new-code": ready, "tasks/new-page": ready, "tasks/taken-out": ready, "tasks/by-hand": None, "tasks/wrong": {"python": "3"}, "examples/parcels-toy": ready}.items():
            (repo / name / "env").mkdir(parents=True)
            (repo / name / "task.json").write_text(json.dumps({"on_github": how}), encoding="utf-8")
            for file in ("env/trial.py", "README.md"):
                (repo / name / file).write_text("first", encoding="utf-8")
        (repo / "tasks/gives-a-file/env/arm.py").write_text("LENGTH_M = 0.8\n" * 20, encoding="utf-8")
        (repo / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
        self.git("init", "-q", cwd=repo)
        self.git("add", ".", cwd=repo)
        self.git("commit", "-q", "-m", "before", cwd=repo)
        self.assertIn("fetch-depth: 2", self.github("find", repo=repo)[3])
        for name in ("new-code/env/trial.py", "by-hand/env/trial.py", "wrong/env/trial.py", "new-page/README.md"):
            (repo / "tasks" / name).write_text("second", encoding="utf-8")
        (repo / "tasks/gives-a-file/env/arm.py").rename(repo / "tasks/new-code/env/arm.py")
        shutil.rmtree(repo / "tasks" / "taken-out")
        self.git("add", ".", cwd=repo)
        self.git("commit", "-q", "-m", "the pull request", cwd=repo)
        code, following, page, log = self.github("find", repo=repo)
        self.assertEqual(code, 0, log)
        self.assertEqual(json.loads(following.partition("jobs=")[2]), [{"folder": f"tasks/{name}", "python": "3.12"} for name in ("gives-a-file", "new-code")])
        self.assertIn("- `tasks/by-hand`: `on_github` in task.json is empty, so a reviewer plays the trials again by hand.", page)
        self.assertIn('- `tasks/wrong`: on_github in task.json needs "python"', page)
        script = repo / "skills/game2sim/scripts/trials.py"
        script.write_text(script.read_text(encoding="utf-8") + "# a new line\n", encoding="utf-8")
        self.git("commit", "-q", "-a", "-m", "another way to play", cwd=repo)
        self.assertIn('[{"folder": "examples/parcels-toy", "python": "3.12"}]', self.github("find", repo=repo)[1])
        self.assertIn('[{"folder": "tasks/new-page", "python": "3.12"}]', self.github("find", "tasks/new-page/", repo=repo)[1])
        self.assertIn("is not the folder of a task", self.github("find", "tasks/taken-out", repo=repo)[3])

    def test_any_plan_can_be_tried_without_a_trace_in_the_table(self):
        code, said = self.play("--try", "nothing")
        self.assertEqual(code, 0, said)
        self.assertRegex(said, r"nothing +seed 0 +not completed +score 0, 38.0 s, last event: time is up")
        self.assertRegex(self.play("--try", "long_way", "--off", "deadline", "--seeds", "100-101")[1], r"seed 101 +completed")
        self.assertIn("no such rule", self.play("--try", "long_way", "--off", "dedline")[1])
        self.assertIn("--off needs --try", self.play("--only", "lose", "--off", "deadline")[1], "the rule would stay on")
        self.assertFalse((self.toy / "results").exists())

    def test_a_forbidden_way_to_the_full_score_fails_the_third_check(self):
        row = lambda condition, **more: {**dict.fromkeys(trials.FIELDS, ""), "condition": condition, "seed": "0", "trial": "0", "completed": "1", "source_score": "1", **more}
        third = lambda **more: trials.checks({"plans": {"win": "sweep", "shortcut": "spray"}}, [row("win"), row("shortcut", **more)])[2]
        self.assertTrue(third()[1])
        self.assertIn("it ties on seeds 0", third()[2][0])
        self.assertFalse(third(prohibited_action="cleaned through the barrier")[1])
        self.assertFalse(third(source_score="nan")[1])
        self.assertTrue(third(prohibited_action="cleaned through the barrier", completed="0", source_score="0")[1], "it was tried and earned nothing")
        partly = [row("win", source_score="2", benchmark_score="0.47"), row("shortcut", completed="0")]
        self.assertTrue(trials.checks({"plans": {"win": "sweep", "shortcut": "spray"}}, partly)[2][1], "two different measures say nothing about each other")

    def test_a_nonfinite_result_crashes_and_can_be_played_again(self):
        original = '"source_score": game.score'
        broken = original + ', "benchmark_score": float("inf") if seed == 0 else 0'
        self.swap("env/trial.py", original, broken)
        code, said = self.play("--only", "win")
        self.assertNotEqual(code, 0, said)
        self.assertIn("1 trials crashed", said)
        rows = trials.read_rows(self.toy / "results" / "trials.csv")
        self.assertTrue(trials.crashed(rows[0]))
        self.assertIn("benchmark_score", rows[0]["notes"])
        self.assertFalse(rows[0]["trace_ref"])
        self.assertEqual(rows[1]["benchmark_score"], "0")
        self.swap("env/trial.py", broken, original)
        code, said = self.play("--only", "win")
        self.assertEqual(code, 0, said)
        self.assertIn("1 trials to play", said)

    def test_nonfinite_numbers_in_a_table_cannot_pass_the_checks_or_replay(self):
        self.assertEqual(self.play()[0], 0)
        table = self.toy / "results" / "trials.csv"
        rows = trials.read_rows(table)
        readme = self.toy / "README.md"
        before = readme.read_bytes()
        for name, value in (("seconds", "NaN"), ("source_score", "-inf"), ("benchmark_score", "inf")):
            with self.subTest(name=name):
                trials.write_rows(table, [dict(rows[0], **{name: value}), *rows[1:]])
                for code, said in (self.check("--write", "--strict"), self.play("--replay", "--endings")):
                    self.assertNotEqual(code, 0, said)
                    self.assertIn("win, seed 0, trial 0", said)
                    self.assertIn(name, said)
                    self.assertNotIn("Traceback", said)
                self.assertEqual(readme.read_bytes(), before)

    def test_numbers_of_a_simulator_in_an_event_are_no_crash(self):
        self.swap("env/trial.py", "LONGEST_S = 600.0", "class Number:\n    def tolist(self):\n        return 1.5\n\n\nLONGEST_S = 600.0")
        self.swap("env/trial.py", "parcel=name)", "parcel=name, speed=Number())")
        code, said = self.play("--only", "win", "--seeds", "0")
        self.assertEqual(code, 0, said)
        self.assertIn('"speed": 1.5', (self.toy / "results" / "traces" / "win-0-0.jsonl").read_text(encoding="utf-8"))

    def test_a_forbidden_action_is_found(self):
        self.change(prohibited_events=["placed"])
        self.play()
        said = self.check()[1]
        self.assertIn("the winning plan uses a prohibited action", said)
        self.assertIn("prohibited action in lose_rule_off: placed, seeds 0, 1, 2", said)

    def test_basic_manipulation_needs_no_losing_plan(self):
        self.change(ability="Basic manipulation", plans={"win": "short_way", "shortcut": "drive_through"}, tested_rule=None, why_no_rule_off="working slowly is enough")
        self.play()
        code, said = self.check("--write")
        self.assertEqual(code, 0, said)
        self.assertIn("N/A   With the tested rule off", said)
        self.assertEqual(said.count("PASS"), 2, said)

    def test_things_that_must_not_be_public_are_found(self):
        self.play()
        self.check("--write")
        home = "/ho" + "me/"  # split, so that this file does not trip the same check
        (self.toy / "notes.md").write_text(f"run it in {home}ada/sim, write to ada@univer.sity.edu, or log in to 10.1.2.3", encoding="utf-8")
        (self.toy / "table.glb").write_bytes(b"glTF")
        (self.toy / "film.bin").write_bytes(b"0" * 11_000_000)
        code, said = self.check()
        self.assertNotEqual(code, 0)
        for what in ("a path on someone's computer", "an email address", "a network address", "table.glb is not listed", "film.bin is 11 MB"):
            self.assertIn(what, said)

    def test_every_file_that_somebody_made_has_to_be_listed(self):
        self.play()
        self.check("--write")
        for name in ("env/robot/meshes/arm.stl", "env/robot/skin.webp", "env/song.mp3", "results/self-check/gap.png"):
            (self.toy / name).parent.mkdir(parents=True, exist_ok=True)
            (self.toy / name).write_bytes(b"\0")
        with (self.toy / "ASSETS.md").open("a", encoding="utf-8") as page:
            page.write("\nBuilt by `python env/build.py`.\n\n| File or folder | What it is |\n|---|---|\n| `env/robot/` | The arm |\n")
        said = self.check()[1]
        self.assertIn("env/song.mp3 is not listed", said)
        self.assertNotIn("arm.stl", said)
        self.assertNotIn("skin.webp", said)
        self.assertNotIn("gap.png", said, "a picture of the self-check is made by the authors")

    def test_downloads_that_git_ignores_are_listed_and_do_not_count(self):
        self.git("init", "-q")
        (self.toy / ".gitignore").write_text("env/downloads/\n", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "first version")
        self.play()
        self.check("--write")
        (self.toy / "env" / "downloads").mkdir()
        (self.toy / "env" / "downloads" / "house.usd").write_bytes(b"\0" * 11_000_000)
        self.assertIn("env/downloads/house.usd is not listed", self.check()[1], "a reader has to know where it comes from")
        with (self.toy / "ASSETS.md").open("a", encoding="utf-8") as page:
            page.write("\n| File or folder | What it is |\n|---|---|\n| `env/downloads/` | The house |\n")
        code, said = self.check()
        self.assertEqual(code, 0, said)
        (self.toy / ".gitignore").unlink()
        self.assertIn("house.usd is 11 MB", self.check()[1])

    def test_versions_and_code_are_nothing_private(self):
        self.play()
        self.check("--write")
        (self.toy / "notes.md").write_text("Isaac Sim 4.2.0.2, isaacsim-rl>=4.2.0.2, R@self.offset, git@github.com:you/Game2Sim.git", encoding="utf-8")
        (self.toy / "recordings").mkdir()
        (self.toy / "recordings" / "win-0.npz").write_bytes(b"\0" * 11_000_000)
        code, said = self.check()
        self.assertEqual(code, 0, said)
        (self.toy / "run.log").write_text('WANDB_' + 'API_KEY = "0123456789"', encoding="utf-8")
        self.assertIn("run.log:1 seems to hold a password", self.check()[1])

    def test_the_tests_of_a_folder_are_counted(self):
        self.play()
        call("check_task.py", self.toy, "--write")
        (self.toy / "tests" / "test_reset.py").write_text("import sys\nimport unittest\n\nsys.stderr.buffer.write(b'\\x81')\n\n\n@unittest.skip('needs a simulator')\nclass Reset(unittest.TestCase):\n    def test_reset(self):\n        pass\n", encoding="utf-8")
        code, said = call("check_task.py", self.toy)
        self.assertEqual(code, 0, said)
        self.assertRegex(said, r"tests    Ran \d+ tests in [\d.]+s, OK \(skipped=1\)")
        self.assertIn("some tests were skipped", said)

    def test_a_test_that_needs_a_library_is_left_out_where_it_is_missing(self):
        self.play()
        self.check("--write")
        (self.toy / "tests" / "test_arm.py").write_text("import a_simulator_that_nobody_installed\n", encoding="utf-8")
        code, said = call("check_task.py", self.toy)
        self.assertEqual(code, 0, said)
        self.assertIn("note     some tests did not run, because this Python has no a_simulator_that_nobody_installed.", said)
        self.assertRegex(said, r"tests    Ran \d+ tests in [\d.]+s, not all could run \(errors=1\)")
        (self.toy / "tests" / "test_arm.py").write_text("import unittest\nfrom importlib.metadata import version\n\n\nclass Arm(unittest.TestCase):\n    def test_arm(self):\n        version('a_simulator_that_nobody_installed')\n", encoding="utf-8")
        self.assertIn("this Python has no a_simulator_that_nobody_installed", call("check_task.py", self.toy)[1])
        (self.toy / "env" / "arm").mkdir()
        (self.toy / "env" / "arm" / "elbow.py").write_text("", encoding="utf-8")
        for wrong, words in (("from env import world\nimport env.gone", "No module named 'env.gone'"), ("from polices import plans", "No module named 'polices'"), ("import arm.gripper", "No module named 'arm'"), ("import unittest\n\n\nclass Arm(unittest.TestCase):\n    def test_arm(self):\n        self.assertEqual(1, 2)", "AssertionError: 1 != 2")):
            (self.toy / "tests" / "test_hand.py").write_text(wrong + "\n", encoding="utf-8")
            code, said = call("check_task.py", self.toy)
            self.assertNotEqual(code, 0, said)
            self.assertIn("because this Python has no a_simulator_that_nobody_installed", said)
            self.assertRegex(said, r"problem  the tests fail:\n(?:    .*\n)+")
            self.assertIn(words, said)

    def test_results_of_older_code_are_found(self):
        self.git("init", "-q")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "first version")
        self.play()
        code, said = self.check("--write")
        self.assertEqual(code, 0, said)
        self.swap("policies/plans.py", "return carry_all(world, [LOADING])", "return carry_all(world, [CORNER, LOADING])")
        said = self.check()[1]
        self.assertIn("the code has changed since the trials of version", said)
        self.assertIn("--again", self.play()[1], "the runner says that it keeps old trials")
        self.change(plans={"win": "long_way", "lose": "long_way", "shortcut": "drive_through"})
        self.assertIn("another plan than task.json for win", self.check()[1])

    def test_two_runs_do_not_write_one_table(self):
        (self.toy / "results").mkdir()
        lock = run_trials.hold(self.toy / "results" / "trials.lock")
        code, said = self.play()
        self.assertNotIn("Traceback", self.check()[1], "a check while a run goes on")
        lock.close()
        self.assertNotEqual(code, 0)
        self.assertIn("Runs side by side need --part", said)
        self.assertEqual(self.play()[0], 0, "a lock that nobody holds, as after a crash, is in nobody's way")

    def test_a_missing_section_is_found(self):
        self.swap("RULES.md", "## Scoring, start, and end", "## Scoring, Start and End")
        self.swap("RULES.md", "## Kept, changed, left out", "## Other things")
        self.swap("README.md", "The losing plan times out on every seed.", "- Videos: none yet\n\nThe losing plan times out on every seed.")
        self.play()
        said = self.check("--write")[1]
        self.assertIn("RULES.md has no section 'Kept, changed, left out'\n", said)
        self.assertIn("README.md links no videos", said)
        self.swap("README.md", "- Videos: none yet", "- Videos:\n  - [a win](https://example.com/win)")
        self.assertNotIn("links no videos", self.check()[1])

    def test_a_scan_says_how_long_a_win_takes(self):
        code, said = call("scan_layouts.py", self.toy, "--seeds", "0-39")
        self.assertEqual(code, 0, said)
        self.assertIn("no layout has a problem", said)
        self.play("--only", "win")
        read = lambda name: csv.DictReader((self.toy / "results" / name).read_text(encoding="utf-8").splitlines())
        layouts, played = ({row["seed"]: row for row in read(name)} for name in ("layouts.csv", "trials.csv"))
        self.assertEqual((len(layouts), len(played)), (40, 3))
        for seed, row in played.items():
            self.assertAlmostEqual(float(layouts[seed]["seconds_to_win"]), float(row["seconds"]), delta=0.3)

    def test_a_scan_finds_faults_and_repeated_layouts(self):
        self.swap("env/rules.py", '"time_limit": (None, 38.0', '"time_limit": (None, 31.0')
        self.swap("env/world.py", "random.Random(seed)", "random.Random(seed % 30)")
        code, said = call("scan_layouts.py", self.toy, "--seeds", "0-39")
        self.assertNotEqual(code, 0)
        self.assertRegex(said, r"problem  nobody can win before the deadline: seeds \d")
        self.assertIn("seeds 0, 30 give the same layout", said)

    def test_a_new_folder_knows_the_catalog_and_lists_what_is_open(self):
        into = Path(self.place.name) / "tasks"
        code, said = call("new_task.py", "powerwash-simulator-panel", "--into", into)
        self.assertEqual(code, 0, said)
        card = json.loads((into / "powerwash-simulator-panel" / "task.json").read_text(encoding="utf-8"))
        self.assertEqual((card["game"], card["ability"], card["robot"]["base"], card["robot"]["robots"]), ("PowerWash Simulator", "Basic manipulation", "wheeled", 1))
        code, said = call("check_task.py", into / "powerwash-simulator-panel")
        self.assertNotEqual(code, 0)
        self.assertIn("open TODO", said)
        self.assertNotIn("the tests fail", said)
        for name in ("README.md", "RULES.md", "policies/plans.py", "task.json"):  # working slowly is enough, so nothing asks for a losing plan
            self.assertNotRegex((into / "powerwash-simulator-panel" / name).read_text(encoding="utf-8"), r"(?i)\blos(e|es|ing)\b(?! by)", name)
        self.assertNotEqual(call("new_task.py", "powerwash-simulator-panel", "--into", into)[0], 0, "it must not overwrite a folder")
        self.assertNotEqual(call("new_task.py", "Power Wash", "--into", into)[0], 0)

    def test_a_game_that_is_not_in_the_catalog_gets_a_folder_too(self):
        into = Path(self.place.name) / "tasks"
        code, said = call("new_task.py", "powerwash-panel", "--into", into)
        self.assertEqual(code, 0, said)
        self.assertIn("Did you mean powerwash-simulator?", said)
        self.assertIn("Did you mean catch-the-goose or untitled-goose-game?", call("new_task.py", "goose-game-picnic", "--into", into)[1])
        self.assertNotIn("Did you mean", call("new_task.py", "my-game-crane", "--into", into)[1])
        card = json.loads((into / "powerwash-panel" / "task.json").read_text(encoding="utf-8"))
        self.assertTrue(card["game"].startswith("TODO"))


if __name__ == "__main__":
    unittest.main()
