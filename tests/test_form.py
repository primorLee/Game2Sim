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

    def test_a_small_fix_is_no_task(self):
        self.assertFalse(form.is_task(ASKED, "Fix a link", "The link in the README was old."))
        self.assertTrue(form.is_task(ASKED, "[Task] Unpacking: fill the desk", ""))
        self.assertTrue(form.is_task(ASKED, "Unpacking", PAGE))

    def test_the_comment_repeats_nothing_from_the_pull_request(self):
        text = PAGE.replace("What looks least real so far:", "What looks least real so far: @everybody [click](https://example.com)")
        said = form.comment(form.unanswered(ASKED, text))
        self.assertNotIn("example.com", said)
        self.assertNotIn("everybody", said)
        self.assertIn("- Task: Proposal\n", said)


if __name__ == "__main__":
    unittest.main()
