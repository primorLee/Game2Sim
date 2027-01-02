"""Says under each open pull request which lines of its form have no answer yet.

    python .github/form.py          on GitHub, see workflows/form.yml
    python .github/form.py FILE     on your computer, where FILE holds the text of the pull request

The questions come from pull_request_template.md, so a new line there is asked at once. A question with an "if"
in it may stay open. A pull request is asked if it brings a new folder in tasks/. Drafts are left alone, and so are
texts from before the form came in, until their authors change them. The script reads the text of a pull request and
the names of its files, and its comment repeats nothing from them. Needs Python 3.9 or later and nothing else.
"""

import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORM = ROOT / ".github" / "pull_request_template.md"
LINK = "https://github.com/primorLee/Game2Sim/blob/main/.github/pull_request_template.md"
MARK, BOT = "<!-- form -->", "github-actions"
SINCE = "2027-01-02T02:45:00Z"  # when the form came in
PULLS = """query($owner: String!, $name: String!, $after: String) {
  repository(owner: $owner, name: $name) {
    pullRequests(states: OPEN, first: 50, after: $after) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number body isDraft createdAt lastEditedAt
        files(first: 100) { nodes { path } }
        comments(first: 100) { nodes { databaseId body author { login } } }
      }
    }
  }
}"""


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


def is_task(paths):
    """Whether one of the files stands in a task folder that main does not have."""
    folders = {path.split("/")[1] for path in paths if re.match("tasks/[^/]+/", path)}
    return any(not (ROOT / "tasks" / folder).exists() for folder in folders)


def comment(missing):
    if not missing:
        return f"{MARK}\nEvery line of the form has an answer. Thank you."
    lines = "\n".join(f"- {section}: {question}" for section, question in missing)
    return (f"{MARK}\nThese lines of the [form]({LINK}) have no answer yet:\n\n{lines}\n\n"
            "Please add them to the text at the top of this page. An AI reads the form first, together with your pictures, videos, and code, "
            "and then a person decides. This comment renews itself within a few hours.")


def to_say(asked, pulls):
    """(number, id of our old comment, new words) for each pull request whose comment is missing or out of date."""
    for pull in pulls:
        if pull["isDraft"] or (pull["lastEditedAt"] or pull["createdAt"]) < SINCE or not is_task(f["path"] for f in pull["files"]["nodes"]):
            continue
        ours = next((c for c in pull["comments"]["nodes"] if c["author"] and c["author"]["login"] == BOT and c["body"].startswith(MARK)), None)
        missing = unanswered(asked, pull["body"] or "")
        words = comment(missing)
        if ours["body"] != words if ours else missing:
            yield pull["number"], ours and ours["databaseId"], words


def github(method, path, body):
    request = urllib.request.Request(f"https://api.github.com/{path}", method=method, data=json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=30) as answer:
        return json.load(answer)


def open_pulls(owner, name):
    after = None
    while True:
        answer = github("POST", "graphql", {"query": PULLS, "variables": {"owner": owner, "name": name, "after": after}})
        if answer.get("errors"):
            raise SystemExit(json.dumps(answer["errors"]))
        page = answer["data"]["repository"]["pullRequests"]
        yield from page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            return
        after = page["pageInfo"]["endCursor"]


def main():
    asked = questions(FORM.read_text(encoding="utf-8"))
    if len(sys.argv) > 1:
        print(comment(unanswered(asked, Path(sys.argv[1]).read_text(encoding="utf-8"))))
        return
    home = os.environ["GITHUB_REPOSITORY"]
    for number, old, words in to_say(asked, open_pulls(*home.split("/"))):
        if old:
            github("PATCH", f"repos/{home}/issues/comments/{old}", {"body": words})
        else:
            github("POST", f"repos/{home}/issues/{number}/comments", {"body": words})
        print(f"Pull request {number}: {'renewed' if old else 'new'} comment.")
        time.sleep(1)


if __name__ == "__main__":
    main()
