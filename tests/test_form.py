"""Tests of the script that looks at the form of a pull request. Run from the root of the repository:

    python -m unittest discover tests
"""

import importlib.util
import unittest
from pathlib import Path

GITHUB = Path(__file__).resolve().parent.parent / ".github"
spec = importlib.util.spec_from_file_location("form", GITHUB / "form.py")
form = importlib.util.module_from_spec(spec)
spec.loader.exec_module(form)

PAGE = (GITHUB / "pull_request_template.md").read_text(encoding="utf-8")
ASKED = form.questions(PAGE)


def filled(answer="an answer"):
    return "\n".join(line.rstrip("#") + answer if line.startswith("- ") and not line.startswith("- [") else line for line in PAGE.splitlines())


def pull(**other):
    return {"number": 5, "body": PAGE, "isDraft": False, "createdAt": "2027-01-03T00:00:00Z", "lastEditedAt": None,
            "files": {"nodes": [{"path": "tasks/unpacking-desk/task.json"}]}, "comments": {"nodes": []}, **other}


def said_about(*pulls):
    return list(form.to_say(ASKED, pulls))


class Form(unittest.TestCase):
    def test_the_empty_form_lacks_every_line_that_has_no_if(self):
        needed = [(section, q) for section, q in ASKED if " if " not in q]
        self.assertGreater(len(needed), 12)
        self.assertEqual(needed, form.unanswered(ASKED, PAGE))

    def test_boxes_and_reviewers_are_not_asked(self):
        self.assertEqual({"Task", "Level", "Pictures", "Simulation", "Run it"}, {section for section, _ in ASKED})
        self.assertIn(("Task", "Proposal"), ASKED)

    def test_a_filled_form_lacks_nothing(self):
        self.assertEqual([], form.unanswered(ASKED, filled()))
        self.assertEqual([], form.unanswered(ASKED, filled("没有")))

    def test_an_answer_can_stand_below_its_question(self):
        text = filled().replace("What looks least real so far:an answer", "What looks least real so far:\n\n  The window.\n  It is flat.")
        self.assertEqual([], form.unanswered(ASKED, text))

    def test_a_question_in_bold_is_found(self):
        self.assertEqual([], form.unanswered(ASKED, filled().replace("- What looks least real so far:", "- **What looks least real so far:** ")))

    def test_what_says_nothing_is_no_answer(self):
        for nothing in ("", "TODO", "TBD", " - ", "<!-- later -->"):
            text = filled().replace("What looks least real so far:an answer", "What looks least real so far:" + nothing)
            self.assertEqual([("Pictures", "What looks least real so far")], form.unanswered(ASKED, text), nothing)

    def test_the_next_heading_ends_an_answer(self):
        text = filled().replace("What looks least real so far:an answer", "What looks least real so far:\n\n## Notes\n\nMany words")
        self.assertEqual([("Pictures", "What looks least real so far")], form.unanswered(ASKED, text))

    def test_a_task_brings_a_new_folder(self):
        self.assertTrue(form.is_task(["README.md", "tasks/unpacking-desk/task.json"]))
        self.assertFalse(form.is_task(["README.md", "tasks/README.md", "tasks/repo-arctic-station/README.md"]))

    def test_the_comment_repeats_nothing_from_the_pull_request(self):
        text = PAGE.replace("What looks least real so far:", "What looks least real so far: @everybody [click](https://example.com)")
        said = form.comment(form.unanswered(ASKED, text))
        self.assertNotIn("example.com", said)
        self.assertNotIn("everybody", said)
        self.assertIn("- Task: Proposal\n", said)

    def test_a_new_or_changed_text_is_asked(self):
        before = "2027-01-01T00:00:00Z"
        for asked in (pull(), pull(createdAt=before, lastEditedAt="2027-01-03T00:00:00Z")):
            self.assertEqual([(5, None, form.comment(form.unanswered(ASKED, PAGE)))], said_about(asked))
        small = {"nodes": [{"path": "tasks/README.md"}]}
        for left_alone in (pull(createdAt=before), pull(isDraft=True), pull(files=small, body=None), pull(body=filled())):
            self.assertEqual([], said_about(left_alone))

    def test_our_comment_is_renewed_and_no_other(self):
        ours = {"databaseId": 7, "author": {"login": form.BOT}, "body": form.comment([("Task", "Proposal")])}
        others = [dict(ours, databaseId=6, author={"login": "somebody"}), dict(ours, databaseId=8, author=None)]
        self.assertEqual([(5, 7, form.comment([]))], said_about(pull(body=filled(), comments={"nodes": others + [ours]})))
        self.assertEqual([], said_about(pull(body=filled(), comments={"nodes": [dict(ours, body=form.comment([]))]})))


if __name__ == "__main__":
    unittest.main()
