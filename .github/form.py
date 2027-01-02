"""Says under a pull request which lines of its form have no answer yet.

    python .github/form.py          on GitHub, see workflows/form.yml
    python .github/form.py FILE     on your computer, where FILE holds the text of the pull request

The questions come from pull_request_template.md, so a new line there is asked at once. A question with an "if"
in it may stay open. The script reads the text of the pull request and none of its files, and its comment repeats
nothing from that text. Needs Python 3.9 or later and nothing else.
"""

import json
import os
import re
import sys
import urllib.request
from pathlib import Path

FORM = Path(__file__).resolve().parent / "pull_request_template.md"
LINK = "https://github.com/primorLee/Game2Sim/blob/main/.github/pull_request_template.md"
MARK, BOT = "<!-- form -->", "github-actions[bot]"


def plain(text):
    """Small letters and digits only, so that bold type or another dash does not hide a question."""
    return re.sub(r"[^a-z0-9]", "", text.lower())


def questions(form):
    """(section, question) for each line that asks for something, without the boxes and the part for reviewers."""
    found, section = [], ""
    for line in form.splitlines():
        if line.startswith("## "):
            section = line[3:].strip()
        elif line.startswith("- ") and not line.startswith("- [") and section != "For reviewers":
            found.append((section, line[2:].rstrip(" #").rstrip(":")))
    return found


def after(line, question):
    """What stands in the line behind the question."""
    left = len(plain(question))
    for at, letter in enumerate(line):
        if left <= 0:
            return line[at:]
        left -= len(plain(letter))
    return ""


def unanswered(asked, text):
    """The questions without an answer. An answer can stand behind the question or on the lines below it."""
    answers, now = {}, None
    for line in re.sub(r"<!--.*?-->", "", text, flags=re.S).splitlines():
        here = max((q for _, q in asked if plain(line).startswith(plain(q))), key=len, default=None)
        if here:
            now = here
            answers[now] = answers.get(now, "") + after(line, here)
        elif re.match(r"\s*(#{1,6}\s|- \[)", line):
            now = None
        elif now:
            answers[now] += "\n" + line
    said = {q: re.sub(r"\b(TODO|TBD)\b", "", answer) for q, answer in answers.items()}
    return [(section, q) for section, q in asked if not re.search(r"\w", said.get(q, "")) and not re.search(r"\bif\b", q)]


def is_task(asked, title, text):
    return title.lower().lstrip().startswith("[task]") or sum(plain(q) in plain(text) for _, q in asked) >= 5


def comment(missing):
    if not missing:
        return f"{MARK}\nEvery line of the form has an answer. Thank you."
    lines = "\n".join(f"- {section}: {question}" for section, question in missing)
    return (f"{MARK}\nThese lines of the [form]({LINK}) have no answer yet:\n\n{lines}\n\n"
            "Please add them to the text at the top of this page. An AI reads the form first, together with your pictures, videos, and code, "
            "and then a person decides. If this is a small fix and not a task, delete the form. This comment renews itself.")


def github(method, path, body=None):
    request = urllib.request.Request(f"https://api.github.com/{path}", method=method, data=json.dumps(body).encode() if body else None,
                                     headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=30) as answer:
        return json.load(answer)


def main():
    asked = questions(FORM.read_text(encoding="utf-8"))
    if len(sys.argv) > 1:
        print(comment(unanswered(asked, Path(sys.argv[1]).read_text(encoding="utf-8"))))
        return
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    pull, home = event["pull_request"], f"repos/{event['repository']['full_name']}/issues"
    title, text = pull["title"], pull["body"] or ""
    if not is_task(asked, title, text):
        print("This is not a task, so nothing is asked.")
        return
    missing, page, ours = unanswered(asked, text), 1, None
    while not ours:
        comments = github("GET", f"{home}/{pull['number']}/comments?per_page=100&page={page}")
        ours = next((c for c in comments if c["user"]["login"] == BOT and c["body"].startswith(MARK)), None)
        page += 1
        if len(comments) < 100:
            break
    words = comment(missing)
    if ours and ours["body"] != words:
        github("PATCH", f"{home}/comments/{ours['id']}", {"body": words})
    elif missing and not ours:
        github("POST", f"{home}/{pull['number']}/comments", {"body": words})
    print(f"{len(missing)} of {len(asked)} lines have no answer.")


if __name__ == "__main__":
    main()
