"""Tests of the script that looks at every pull request and proposal first. Run from the root of the repository:

    python -m unittest discover tests
"""

import contextlib
import importlib.util
import io
import json
import re
import unittest
from pathlib import Path

GITHUB = Path(__file__).resolve().parent.parent / ".github"
spec = importlib.util.spec_from_file_location("gate", GITHUB / "gate.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

PAGE = (GITHUB / "pull_request_template.md").read_text(encoding="utf-8")
ASKED, LINK = gate.questions(PAGE), "https://example.com/"
SAYS = {
    "Simulator, and the robots": "MuJoCo 3.3, Franka Panda, UR5e, Kinova Gen3",
    "What draws the pictures": "Filament, the live renderer of MuJoCo",
    "One picture each": " ".join(f"{LINK}{n}.png" for n in range(4)),
    "Links to the videos": " ".join(f"{LINK}{n}.mp4" for n in range(4)),
    "Link to the recordings": LINK,
}
TOLD = {1: "3 robots, 16 seeds", 2: "12 trials played again", 3: "11 ways tried", 4: "38 kinds of things, 36 pass", 5: "model A 6 of 6 and 3 of 6 sub-goals, model B 2 of 6 and 1 of 6", 6: "level 4 of 5, pictures 4 of 5, 63% close to the game. No yes yet: 3 and 7", 7: "Ann: the tap had no handle"}
GOOD = f"Panda, UR5e, Kinova Gen3, and the level {LINK}level\n![the corner]({LINK}1.png)"
FIRST = [("Rules and robot", "Robots, at least three different models that exist, or one with a dexterous hand"), ("Rules and robot", "What draws the pictures")]


def filled(**other):
    """The form with an answer to every question. `other` gives another answer to the question that begins with these words."""
    says = [*((name.replace("_", " "), words) for name, words in other.items()), *SAYS.items()]
    answer = lambda line: next((words for begin, words in says if line[2:].startswith(begin)), "an answer")
    return tested({}, "\n".join(f"{line.rstrip('#')} {answer(line)}" if line.startswith("- ") and not line.startswith("- [") else line for line in PAGE.splitlines()))


def tested(other, text=None):
    """The same form, where `other` gives another end to the lines of the self-check, such as {2: "no | one trial ended in another way"}."""
    for n, words in {**{n: f"yes | {words}" for n, words in TOLD.items()}, **other}.items():
        text = re.sub(rf"(?m)^(\| {n} \| [^|]+ \|).*$", lambda row: f"{row[1]} {words} |", text or filled())
    return text


def folder(seeds=16, hand="Franka Hand"):
    return {"card": {"seeds": list(range(seeds)), "robot": {"base": "fixed", "hand": hand}}, "table": True, "evidence": True}


def pull(**other):
    return {"number": 5, "by": "somebody", "body": filled(), "tasks": {name: folder() for name in "abc"}, "isDraft": False, "labels": [], "comments": [], "waits": False, "told": False, **other}


def judged(**other):
    one = pull(**other)
    return {**one, **gate.judge_pull(one, ASKED)}


def lacks(**other):
    return [name for name, _ in judged(**other)["miss"]]


def idea(body, *comments):
    return {"number": 7, "by": "somebody", "body": body, "createdAt": "2027-01-01T00:00:00Z", "lastEditedAt": None, "labels": [], "pulls": [], "comments": list(comments)}


def wants(issue):
    return [name for name, _ in gate.judge_proposal(issue, FIRST)["miss"]]


class Form(unittest.TestCase):
    def test_the_empty_form_lacks_every_line_that_has_no_if(self):
        needed = [(section, q) for section, q in ASKED if " if " not in q]
        self.assertGreater(len(needed), 12)
        self.assertEqual(needed, gate.unanswered(ASKED, PAGE))

    def test_boxes_and_reviewers_are_not_asked(self):
        self.assertIn(("Task", "Proposal"), ASKED)
        self.assertNotIn("For reviewers", {section for section, _ in ASKED})
        self.assertNotIn("Checks", {section for section, _ in ASKED})

    def test_a_filled_form_lacks_nothing(self):
        self.assertEqual([], gate.unanswered(ASKED, filled()))
        self.assertEqual([], gate.unanswered(ASKED, filled(What_looks_least_real_so_far="没有")))

    def test_an_answer_can_stand_below_its_question(self):
        text = filled().replace("What looks least real so far: an answer", "What looks least real so far:\n\n  The window.\n  It is flat.")
        self.assertEqual([], gate.unanswered(ASKED, text))

    def test_a_question_in_bold_or_cut_short_is_found(self):
        self.assertEqual([], gate.unanswered(ASKED, filled().replace("- What looks least real so far:", "- **What looks least real so far:** ")))
        self.assertEqual([], gate.unanswered(ASKED, re.sub(r'(?m)^- Lines of "Kept.*$', '- Lines of "Kept, changed, left out": 5 kept, 6 changed, 4 left out', filled())))

    def test_questions_can_be_cut_short(self):
        short = {"Proposal": "#12", "Task folders": "tasks/a, tasks/b, tasks/c", "AI assistant": "Claude Code", "OpenReview IDs": "~Ann_B1", "Game and level": f"Overcooked, 1-1 {LINK}", "What a player would recognize": "the kitchen",
                 'Lines of "Kept, changed, left out"': "10, 5, 5", "How points are won": "dishes", "Scored sub-goals": "6\n  Kinds of action: pushing, opening, pouring", "What draws the pictures": "Filament",
                 "One picture each": f"{LINK}1.png\n  - What the model sees: {LINK}2.png", "Links to the videos": f"{LINK}1.mp4", "What looks least real": "窗户", "Simulator and robots": "MuJoCo", "Soft things": "rope", "Liquids": "none",
                 "The evidence": "results/self-check.md", "What has no yes": "4, the poster", "Links to a video and the recording": f"{LINK}m.mp4", "The fastest way": "2 min", "Commands": "python x", "Link to the recordings": LINK, "What was checked": "the clock"}
        for sign in (": ", "："):
            text = "\n".join(f"- {q}{sign}{words}" for q, words in short.items())
            self.assertEqual([], gate.unanswered(ASKED, text))
            got = {q: words for q, words in gate.answers(ASKED, text).items()}
            self.assertEqual([f"{LINK}1.mp4", f"{LINK}m.mp4"], [words.strip() for q, words in got.items() if q.startswith("Links to")])
            self.assertIn("2.png", next(words for q, words in got.items() if q.startswith("One picture each")))

    def test_what_says_nothing_is_no_answer(self):
        for nothing in ("", "TODO", "TBD", " - ", "<!-- later -->"):
            self.assertEqual([("Pictures", "What looks least real so far")], gate.unanswered(ASKED, filled(What_looks_least_real_so_far=nothing)), nothing)

    def test_the_next_heading_ends_an_answer(self):
        text = filled().replace("What looks least real so far: an answer", "What looks least real so far:\n\n## Notes\n\nMany words")
        self.assertEqual([("Pictures", "What looks least real so far")], gate.unanswered(ASKED, text))


class Pulls(unittest.TestCase):
    def test_with_everything_on_the_list_it_is_complete(self):
        self.assertEqual([], lacks())

    def test_robots_and_seeds_are_counted(self):
        self.assertEqual(["robots"], lacks(tasks={"a": folder(), "b": folder()}))
        self.assertEqual([], lacks(tasks={name: folder() for name in "abcd"}, body=filled(Links_to_the_videos=" ".join(f"{LINK}{n}.mp4" for n in range(5)))))
        self.assertEqual([], lacks(body=filled(Simulator="MuJoCo, and three arms that nobody here has heard of")))  # a person looks at that
        self.assertEqual(["seeds"], lacks(tasks={"a": folder(), "b": folder(), "c": folder(4)}))
        self.assertEqual(["card", "table"], lacks(tasks={"a": folder(), "b": folder(), "c": {**folder(), "card": None, "table": False}}))

    def test_three_kinds_of_action_or_basic_manipulation(self):
        two = filled(Scored_sub="6 goals and 2 kinds of action")
        self.assertEqual(["actions"], lacks(body=two))
        basic = {**folder(), "card": {**folder()["card"], "ability": "Basic manipulation"}}
        self.assertEqual([], lacks(body=two, tasks=dict.fromkeys("abc", basic)))
        self.assertEqual(["actions"], lacks(body=two, tasks={"a": folder(), "b": basic, "c": basic}))
        self.assertEqual(["card", "actions"], lacks(body=two, tasks=dict.fromkeys("abc", {**folder(), "card": None})))

    def test_one_robot_with_a_dexterous_hand_is_enough(self):
        for hand in ("Allegro hand, right", "LEAP Hand", "Unitree Dex3-1", "Inspire RH56", "ORCA Hand"):
            self.assertEqual([], lacks(tasks={"a": folder(hand=hand)}), hand)
        for hand in ("Franka Hand", "Robotiq 2F-85", "Stretch gripper with two fingers", "two-finger hand"):
            self.assertEqual(["robots"], lacks(tasks={"a": folder(hand=hand)}), hand)
        self.assertEqual([], lacks(tasks={"a": folder(hand="our own name for it")}, body=filled(Simulator="MuJoCo 3.3, Unitree G1 with two dexterous hands, not grippers")))
        for words in ("no dexterous hand", "without any dexterous hand", "没有灵巧手"):
            self.assertEqual(["robots"], lacks(tasks={"a": folder()}, body=filled(Simulator=f"MuJoCo 3.3, Franka Panda with the Franka Hand, {words}")), words)
        self.assertIn("needs at least two: a win and a loss with the first robot. For", dict(judged(tasks={"a": folder(hand="Allegro")}, body=filled(Links_to_the_videos=f"{LINK}1.mp4"))["miss"])["videos"])

    def test_every_item_of_the_self_check_says_yes(self):
        self.assertEqual(list(range(1, 8)), list(gate.items(PAGE)))
        miss = lambda **lines: judged(body=tested({int(n[1:]): words for n, words in lines.items()}))["miss"]
        self.assertEqual([], miss())
        self.assertIn("no yes yet: 2. The trials repeat, 5. A model can play it.", dict(miss(_2="no | one trial", _5="  | "))["check"])
        self.assertIn("This item has no yes yet: 4. The things are real.", dict(miss(_4="no | two lamps"))["check"])
        self.assertIn("This item has no yes yet: 5. A model can play it.", dict(miss(_5="not checked | no key for a model"))["check"])
        self.assertIn("here it has no results yet", dict(judged(body=filled().replace("| yes |", "| |"))["miss"])["check"])
        self.assertEqual(["check"], lacks(body=re.sub(r"(?m)^\| \d \|.*\n", "", filled())))

    def test_a_person_decides_about_a_reason(self):
        result = lambda why, **lines: dict(judged(body=tested({int(n[1:]): words for n, words in lines.items()}, filled(What_has_no_yes=why)))["miss"])
        self.assertEqual({}, result("Item 5: both models stop at the second door, after ten rounds", _5="no | model A 4 of 6, model B 1 of 6"))
        self.assertEqual({}, result("2 and 5, because we have no network", _2="not checked | no network", _5="not checked | no network"))
        self.assertIn("This item has no yes yet: 4. The things are real.", result("Item 5: too hard. We tried 14 times", _4="no | two lamps", _5="no | 1 of 6")["check"])
        self.assertIn("This item has no yes yet: 7. A person has looked at it.", result("7: nobody had time", _7="not checked | nobody had time")["check"])
        self.assertNotIn("a person decides", result("7: nobody had time", _7="not checked | nobody had time")["check"])

    def test_only_the_table_of_the_self_check_counts(self):
        seeds, ten = "| Seed | Result | Score |\n|---|---|---|\n| 1 | completed | 120 |\n| 2 | lost | 8 |\n\n", "\n\n| | The level | Answer | Why |\n|---|---|---|---|\n| 1 | Would a player recognize it? | yes | a |\n| 3 | Is everything there? | no | b |\n"
        self.assertEqual([], lacks(body=seeds + filled() + ten))
        for word in ("Yes", "**yes**", "`yes`", "✅", "✅ yes", "passed", "是", "通过", "过"):
            self.assertEqual([], lacks(body=tested({2: f"{word} | 12 trials"})), word)
        for word in ("no", "not checked", "not passed", "❌", "不是", "未通过", "没过", "过不了", ""):
            self.assertEqual(["check"], lacks(body=tested({2: f"{word} | 12 trials"})), word)

    def test_a_yes_needs_a_result(self):
        self.assertEqual(["results"], lacks(body=tested({2: "yes | "})))
        self.assertIn("nothing more for 1. Everything is there, 4. The things are real.", dict(judged(body=tested({1: "yes | -", 4: "yes | "}))["miss"])["results"])

    def test_one_folder_holds_the_evidence(self):
        bare = {**folder(), "evidence": False}
        self.assertEqual([], lacks(tasks={"a": folder(), "b": bare, "c": bare}))
        self.assertEqual(["evidence"], lacks(tasks=dict.fromkeys("abc", bare)))

    def test_the_results_can_be_written_in_many_ways(self):
        result = lambda n, words: lacks(body=tested({n: f"yes | {words}"}))
        for words in ("done", "level 4 of 5", "level 2 of 5, pictures 5 of 5, and 37.5 % close", "level 5 of 5 (100%), pictures 4 of 5 (80%), 35% close", "level 4 of 5, pictures 5 of 5, 63% close. No yes yet: 2", "63% close. Not yet: 2, 9"):
            self.assertEqual(["alike"], result(6, words), words)
        for words in ("关卡 4/5，画面 5/5，还原度 40%", "Level 4 / 5, pictures 4 / 5", "about 70 percent is there", "3 of 20 lines are missing (15%), 62,5 % close to the game", "level 4 of 5, pictures 4 of 5, 63% close. No yes yet: 12 and 3"):
            self.assertEqual([], result(6, words), words)
        self.assertEqual(["model"], result(5, "two models have played"))
        self.assertEqual([], result(5, "Opus 5.6 finished with the Panda, and Haiku did not"))
        for words in ("done", "looked at it"):
            self.assertEqual(["person"], result(7, words), words)
        for words in ("Ann: nothing", "I watched both videos, and the tap had no handle", "王芳看过，水龙头没有把手", "李明：没问题"):
            self.assertEqual([], result(7, words), words)

    def test_a_list_inside_an_answer_stays_there(self):
        self.assertEqual([], lacks(body=filled(Links_to_the_videos=f"\n  - Links to the videos of the wins: {LINK}1.mp4 {LINK}2.mp4 {LINK}3.mp4\n  - Links to the videos of the loss: https://youtu.be/b")))

    def test_films_and_pictures_are_counted(self):
        self.assertEqual(["videos"], lacks(body=filled(Links_to_the_videos=f"{LINK}1.mp4")))
        for text in (f"win {LINK}1.mp4, loss {LINK}2.mp4, UR5e {LINK}3.mp4, and Gen3 {LINK}4.mp4.", f"赢：{LINK}1.mp4，输：{LINK}2.mp4、{LINK}3.mp4；{LINK}4.mp4。", f"{LINK}1.mp4,{LINK}2.mp4,{LINK}3.mp4?download=true | `{LINK}4.mp4`",
                     f"[win]({LINK}1.mp4) [loss]({LINK}2.mp4) https://youtu.be/a https://b23.tv/b", "https://huggingface.co/datasets/ann/level/tree/main/videos"):
            self.assertEqual([], lacks(body=filled(Links_to_the_videos=text)), text)
        self.assertEqual(["pictures"], lacks(body=filled(One_picture_each=f"{LINK}1.png")))
        self.assertEqual([], lacks(body=filled(One_picture_each="see below") + "\n" + " ".join(f"[view {n}]({LINK}{n}.jpg)" for n in range(4))))
        self.assertEqual(["pictures"], lacks(body=filled(One_picture_each=" ".join(f"![scene](results/self-check/{n}.png)" for n in range(4)))))
        self.assertEqual([], lacks(body=filled(One_picture_each=" ".join(f"![scene]({LINK}{n}.png)" for n in range(4)))))

    def test_blender_may_build_the_models_but_not_draw_the_pictures(self):
        ASK = f"- What draws the pictures, see [the renderer]({gate.RENDERER}):"
        for text in ("Films are rendered in Blender from recordings.", "Blender 4.5.3 Cycles renders the recorded 50 Hz poses.", "MuJoCo runs the physics, and Blender draws the same poses.",
                     f"{ASK} Blender", f"{ASK} Blender Cycles", "Filament for the model, Blender for the videos", "MuJoCo for the model and Blender for the videos", "the videos are made in Blender"):
            self.assertTrue(gate.by_blender(text), text)
        for text in ("No Blender renders.", "Blender is only used to build the 3D models.", "Isaac Sim draws the pictures. Blender authored meshes. Pillow draws the meters.",
                     "All views use MuJoCo, not Blender rendering.", "The video shows eight cycles.", "Blender no longer draws anything.",
                     "Nothing is rendered in Blender.", "Blender doesn't draw any pictures.", "We don't use Blender for the videos.", "Blender isn’t used for any picture", "Pictures from Blender: none",
                     f"{ASK} MuJoCo, Blender only for building 3D models", f"{ASK} Isaac Sim, and Blender for the meshes", "We model the assets in Blender, and MuJoCo renders all pictures and videos.", "MuJoCo renders meshes that were made in Blender",
                     "Isaac Sim renders the pictures and videos, with meshes modelled in Blender.", "Assets: meshes made in Blender, pictures for the posters from Poly Haven", "furniture modelled in Blender, rendered live by MuJoCo"):
            self.assertFalse(gate.by_blender(text), text)

    def test_names_of_robots(self):
        self.assertEqual(["Franka Panda", "UR5e", "Fetch"], gate.arms("a UR5e and a Fetch next to the Panda"))
        self.assertEqual(["UR5e"], gate.arms("用UR5e机械臂"))
        self.assertEqual(["Franka Panda", "UR5e", "Fetch"], gate.arms("Franka Panda, UR5e, Fetch"))
        self.assertEqual(["Stretch", "PiPER", "RB-Y1"], gate.arms("AgileX Piper, Stretch SE3, and RB-Y1"))
        self.assertEqual(["UR10e", "UR16e", "Toyota HSR"], gate.arms("UR10e, UR16e, Toyota HSR"))
        for text in ("Franka Panda, UR5e and Fetch", "- Franka Panda\n- UR5e\n- Fetch\n", "Fetch and UR5e, Franka Panda", "Franka Panda | UR5e | Fetch |"):
            self.assertEqual(["Franka Panda", "UR5e", "Fetch"], gate.arms(text), text)
        for text in ("Fetch the box. One digit, on the spot.", "- Fetch: the parcel from the shelf", "Fetch and carry"):
            self.assertEqual([], gate.arms(text), text)

    def test_no_robot_counts_twice(self):
        for text, names in {"Franka Panda, Galbot G1": ["Franka Panda", "Galbot"], "AgiBot Genie G1, Unitree G1": ["Unitree G1", "AgiBot Genie"], "Rainbow Robotics RB-Y1": ["RB-Y1"], "RB-Y1 (Rainbow Robotics)": ["RB-Y1"],
                            "Rainbow Robotics RB5-850, RB-Y1": ["RB-Y1", "Rainbow RB"], "an arm from Rainbow Robotics": ["Rainbow RB"]}.items():
            self.assertEqual(names, gate.arms(text), text)

    def test_kinds_of_action(self):
        self.assertEqual(3, gate.kinds("five sub-goals. Three kinds of action: driving, opening, and pushing"))
        self.assertEqual(2, gate.kinds("6 goals and 2 kinds of action that count"))
        self.assertIsNone(gate.kinds("push, pull"))
        self.assertIsNone(gate.kinds("6 scored sub-goals. Kinds of action: 1. driving, 2. opening, 3. pushing"))
        self.assertIsNone(gate.kinds("6 sub-goals in level 1-1\n  Kinds of action:\n  1. driving\n  2. opening\n  3. pushing"))
        self.assertEqual(2, gate.kinds("Sub-goals: 6. Kinds of action: 2, pushing and opening"))
        self.assertEqual(4, gate.kinds("4 action types"))
        self.assertIsNone(gate.kinds("2 kinds of action that clearly count: driving and pressing. The robot also hands the passport back, which we count as handing over"))
        for text in ("Kinds of action: 1 driving, 2 opening, 3 pushing", "Kinds of action: 1: driving, 2: opening", "Kinds of action: 1 推, 2 拉"):
            self.assertIsNone(gate.kinds(text), text)
        for text in ("Kinds of action: 2", "Kinds of action: 2 (pushing, opening)", "Kinds of action: 2\nmore below", "**Kinds of action (without grasping and placing)**: `2` distinct physical actions, 1. driving, 2. pressing"):
            self.assertEqual(2, gate.kinds(text), text)
        self.assertEqual(1, gate.kinds("Kinds of action: 1, pushing"))


class Proposals(unittest.TestCase):
    def test_three_models_a_picture_and_a_live_renderer(self):
        self.assertEqual([], wants(idea(GOOD)))
        self.assertEqual(["link"], wants(idea(GOOD.replace(f"{LINK}level", "of the game"))))  # the picture of the scene shows no level of the game
        self.assertEqual(["robots", "picture"], wants(idea(f"One Panda, see {LINK}")))
        self.assertEqual(["picture"], wants(idea(f"One Panda with a LEAP Hand, see {LINK}")))
        self.assertEqual(["robots", "picture"], wants(idea(f"- {FIRST[0][1]}: one Panda, see {LINK}")))  # the words of the form are no answer

    def test_a_linked_picture_counts_and_the_links_of_the_form_do_not(self):
        self.assertEqual([], wants(idea(f"Panda, UR5e, Kinova Gen3\n[our corner]({LINK}corner.png)")))
        linked = [("Task", f"The level, see [what a task needs]({gate.NEEDS})")]
        miss = lambda words: [name for name, _ in gate.judge_proposal(idea(f"- {linked[0][1]}: {words}\nPanda, UR5e, Kinova Gen3"), linked)["miss"]]
        self.assertEqual(["picture", "link"], miss("the first one"))
        self.assertEqual(["picture"], miss(LINK))

    def test_which_pull_request_belongs_to_a_proposal(self):
        ideas = [{"number": 45, "by": "ann"}, {"number": 13, "by": "ann"}, {"number": 12, "by": "bob"}]
        has = lambda body: sorted(gate.taken([{"number": 5, "by": "ann", "body": body}], ideas, ASKED))
        for words in ("#45. Another level than #12", "# 45", "45", "https://github.com/primorLee/Game2Sim/issues/45", "[#45](https://github.com/primorLee/Game2Sim/issues/45)"):
            self.assertEqual([45], has(f"- Proposal: {words}"), words)
        self.assertEqual([13, 45], has("- Proposal: #45\n\nIt goes on where #13 ends."))
        self.assertEqual([12], has("Closes #12"))
        self.assertEqual([], has("- Proposal: #\n\nA small fix, see #12"))

    def test_what_the_author_said_last_about_the_renderer_counts(self):
        now = {"by": "somebody", "at": "2027-01-02T00:00:00Z", "body": "Filament draws everything now. Blender no longer draws anything."}
        self.assertEqual(["blender"], wants(idea(f"{GOOD}\nBlender draws the pictures.")))
        self.assertEqual([], wants(idea(f"{GOOD}\nBlender draws the pictures.", now)))
        quoted = {**now, "body": "> **Renderer.** Blender draws the pictures here.\n> or one robot with a dexterous hand\n\nFixed, MuJoCo draws everything."}
        self.assertEqual([], wants(idea(GOOD, quoted)))
        self.assertEqual(["robots"], wants(idea(f"One Panda, see {LINK}\n![the corner]({LINK}1.png)", quoted)))


class Steps(unittest.TestCase):
    def steps(self, one):
        return [f"{method} {place.replace('issues/5/', '')}" for method, place, _ in gate.plan(one, "pull")]

    def test_labels_and_comments(self):
        short = judged(tasks={"a": folder()})
        robot = {"id": 9, "by": "github-actions", "at": "2027-01-03T00:00:00Z", "body": gate.comment(short["miss"], "pull")}
        self.assertEqual(["POST labels"], self.steps(judged()))
        self.assertEqual([], self.steps(judged(isDraft=True)))
        self.assertEqual(["POST labels", "POST comments"], self.steps(short))
        self.assertEqual(["POST labels"], self.steps({**short, "told": True}))
        self.assertEqual({"labels": ["needs review"]}, gate.plan({**short, "labels": ["checked by hand"]}, "pull")[0][2])
        self.assertEqual([], self.steps({**short, "labels": ["incomplete"], "comments": [robot]}))  # nothing new, so it keeps quiet
        self.assertEqual(["DELETE labels/incomplete", "POST labels", "PATCH issues/comments/9"], self.steps(judged(labels=["incomplete"], comments=[robot])))
        other = judged(tasks={"a": folder(4)}, labels=["incomplete"], comments=[robot])
        self.assertEqual(["POST comments", "DELETE issues/comments/9"], self.steps(other))  # a new part is missing, and its author has to hear of it

    def test_what_counts_as_a_change(self):
        before, ours, later = "2027-01-02T01:00:00Z", "2027-02-01T00:00:00Z", "2027-03-01T00:00:00Z"
        self.assertLess(before, gate.SINCE)
        said = lambda by, at, maintainer=False: {"id": 1, "by": by, "at": at, "body": "Please see the self-check", "ours": maintainer}
        changed = lambda is_pull=True, more=(), **other: not gate.times({**pull(), "createdAt": before, "lastEditedAt": None, "comments": [said("primorLee", ours, True), *more], **other}, is_pull)["told"]  # our answer came before it
        self.assertFalse(changed())
        self.assertTrue(changed(createdAt=later))
        self.assertTrue(changed(lastEditedAt=later))
        self.assertTrue(changed(commits={"nodes": [{"commit": {"committedDate": later, "checkSuites": {"nodes": []}}}]}))
        self.assertTrue(changed(commits={"nodes": [{"commit": {"committedDate": before, "checkSuites": {"nodes": [{"createdAt": later}]}}}]}))  # an old commit, pushed today
        self.assertFalse(changed(commits={"nodes": [{"commit": {"committedDate": later, "checkSuites": {"nodes": [{"createdAt": before}]}}}]}))  # the clock of its author is fast
        self.assertTrue(changed(timelineItems={"nodes": [{"createdAt": later}]}))  # no draft any more
        self.assertFalse(changed(more=[said("somebody", later)]))  # a word under a pull request changes nothing in it
        self.assertTrue(changed(False, more=[said("somebody", later)]))  # under a proposal, it may be the picture that was missing
        self.assertFalse(changed(False, more=[said("another", later), said("primorLee", later, True)]))

    def test_the_label_revise_goes_when_its_author_has_done_the_work(self):
        asked, later, latest = "2027-02-01T00:00:00Z", "2027-02-02T00:00:00Z", "2027-02-03T00:00:00Z"
        said = lambda by, at, maintainer=False, body="Please see the self-check": {"id": 1, "by": by, "at": at, "body": body, "ours": maintainer}
        picture = f"![the corner]({LINK}2.png)"

        def left(is_pull=True, put=asked, labels=("revise",), more=(), **other):
            """The labels after a round. One of us has said what to change, and has put "revise" on it."""
            one = {**judged(labels=list(labels), comments=[said("primorLee", asked, True), *more]), "createdAt": "2027-01-01T00:00:00Z", "lastEditedAt": None, "pulls": [],
                   "marks": {"nodes": [{"createdAt": put, "label": {"name": "revise"}}, {"createdAt": latest, "label": {"name": "incomplete"}}]}, **other}
            for method, place, body in gate.plan({**one, **gate.times(one, is_pull)}, "pull" if is_pull else "issue"):
                if place.endswith("/labels"):
                    one["labels"] += body["labels"]
                elif "/labels/" in place:
                    one["labels"].remove(gate.urllib.parse.unquote(place.rsplit("/", 1)[1]))
            return sorted(one["labels"])

        self.assertEqual(["revise"], left())  # nothing has changed yet
        self.assertEqual(["needs review"], left(lastEditedAt=later))
        self.assertEqual(["needs review"], left(labels=("revise", "needs review"), lastEditedAt=later))
        self.assertEqual(["incomplete", "revise"], left(lastEditedAt=later, miss=[("robots", "**Robots.** One is missing.")]))  # not done yet
        self.assertEqual(["needs review", "revise"], left(more=[said("somebody", later)]))  # a question to us. The change is still to come
        self.assertEqual(["needs review", "revise"], left(False, more=[said("somebody", later, body=f"> {picture}\n\nI am working on it.")]))
        self.assertEqual(["needs review"], left(False, more=[said("somebody", later, body=f"Here it is: {picture}")]))  # under a proposal, a comment may hold what was missing
        self.assertEqual(["needs review"], left(False, lastEditedAt=later))
        self.assertEqual(["revise"], left(labels=("revise", "needs review"), put=latest, lastEditedAt=later))  # put on again after the change, without a word
        self.assertEqual(["revise"], left(labels=("revise", "needs review"), lastEditedAt=later, more=[said("primorLee", latest, True)]))  # an older label, and a new request
        self.assertEqual(["revise"], left(isDraft=True, lastEditedAt=later))
        self.assertEqual(["claimed", "revise"], left(False, labels=("claimed", "revise"), lastEditedAt=later))

    def test_whoever_had_an_answer_after_the_rules_came_in_gets_no_second_one(self):
        told = lambda at, **other: gate.times({**pull(), "createdAt": "2027-02-01T00:00:00Z", "lastEditedAt": None, "comments": [{"id": 1, "by": "primorLee", "at": at, "body": other.pop("says", "Please see the self-check"), "ours": True}], **other}, True)["told"]
        self.assertTrue(told("2027-02-02T00:00:00Z"))
        self.assertFalse(told("2027-02-02T00:00:00Z", lastEditedAt="2027-02-03T00:00:00Z"))
        self.assertFalse(told("2027-02-02T00:00:00Z", says="Welcome!"))
        self.assertFalse(told("2027-01-02T08:00:00Z", createdAt="2027-01-02T01:00:00Z"))  # this answer spoke of the older rules

    def test_a_second_round_has_nothing_to_do(self):
        def after(one):
            labels, comments = list(one["labels"]), {c["id"]: c for c in one["comments"]}
            for method, place, body in gate.plan(one, "pull"):
                last = place.rsplit("/", 1)[1]
                if last == "labels":
                    labels += body["labels"]
                elif "/labels/" in place:
                    labels.remove(gate.urllib.parse.unquote(last))
                elif method == "POST":
                    comments[100] = {"id": 100, "by": "github-actions", "at": "2027-02-01T00:00:00Z", "body": body["body"], "ours": False}
                elif method == "PATCH":
                    comments[int(last)] = {**comments[int(last)], "body": body["body"]}
                else:
                    del comments[int(last)]
            return {**one, "labels": labels, "comments": list(comments.values())}

        said = lambda miss: [{"id": 9, "by": "github-actions", "at": "2027-01-03T00:00:00Z", "body": gate.comment(miss, "pull"), "ours": False}]
        robots = {"a": folder()}
        for tasks in ({name: folder() for name in "abc"}, robots, {"a": folder(4)}):
            for comments in ([], said([]), said(judged(tasks=robots)["miss"])):
                for labels in ([], [gate.OPEN], [gate.READY], [gate.OPEN, gate.READY], [gate.HAND], ["revise", gate.READY]):
                    for more in ({}, {"told": True}, {"waits": True}, {"isDraft": True}, {"done": True}):
                        one = after(judged(tasks=tasks, comments=comments, labels=labels, **more))
                        self.assertEqual([], gate.plan(one, "pull"), (list(tasks), comments, labels, more))
                        self.assertLessEqual(len({gate.OPEN, gate.READY} & set(one["labels"])), 1)

    def test_a_comment_repeats_nothing_from_the_author(self):
        loud = "@everybody SPECIAL-WORDS"
        self.assertNotIn("SPECIAL", gate.comment(judged(title=loud, body=loud, tasks={loud: folder(1)})["miss"], "pull"))
        self.assertNotIn("SPECIAL", gate.comment(gate.judge_proposal(idea(loud), FIRST)["miss"], "issue"))


class AtHome(unittest.TestCase):
    """The same check on the computer of an author."""

    def say(self, text):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            fine = gate.mine(text)
        return fine, out.getvalue()

    def test_a_proposal_needs_no_folder(self):
        fine, text = self.say(f"One Panda, see {LINK}")
        self.assertFalse(fine)
        self.assertIn("1. Robots. We find one model here: Franka Panda.", text)
        self.assertTrue(self.say(GOOD)[0])



if __name__ == "__main__":
    unittest.main()
