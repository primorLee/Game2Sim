"""Reads a pull request or a proposal, and says what is still missing before a person looks at it.

    python .github/gate.py PROPOSAL.md    your own proposal, on your computer, before you post it
    python .github/gate.py                everything that is open on GitHub, with a GITHUB_TOKEN. It changes nothing there
    python .github/gate.py --go           the same, and it writes the comments and sets the labels, see workflows/gate.yml

For your own pull request there is the self-check of the Skill, a list of seven items for your AI. This script looks whether its table is filled in, and does not repeat it.

On GitHub, a person looks at what has the label "needs review", and at the answers of authors who say that the script is wrong. The label "incomplete" means that parts are missing. Once its author has added
them, the next round changes the label by itself. One of us puts "revise" on what has to change, again with every new request, and the script takes it off
when nothing is missing and the author has changed something since. Drafts are left alone. So are proposals that we have claimed, proposals with an open pull
request, because then the pull request counts, and everything that came in before the newest rules, until its author changes it. If the script
is wrong about one of them, put the label "checked by hand" on it.

There it reads texts, sizes of files, and task.json. It never runs anything that came with a pull request, and its comments repeat nothing from it.
Needs Python 3.9 or later and nothing else.
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HOME = os.environ.get("GITHUB_REPOSITORY") or "primorLee/Game2Sim"
OWNER, NAME = HOME.split("/")
ROOT = Path(__file__).resolve().parent.parent
PAGE = f"https://github.com/{HOME}/blob/main/"
NEEDS, FORM = PAGE + "CONTRIBUTING.md#what-a-task-needs", PAGE + ".github/pull_request_template.md"
ROBOTS, LOOK, RENDERER, QUESTIONS, LEVEL, CHECK = (PAGE + "skills/game2sim/references/" + place for place in (
    "robot.md#three-robots", "scene.md#the-look", "scene.md#the-renderer", "review.md#the-ten-questions", "review.md#list-the-level", "self-check.md"))
LEAST = {"robots": 3, "seeds": 16, "pictures": 4, "kinds": 3, "close": 40}
SINCE = "2027-01-02T13:26:00Z"  # when the newest rules came in. An answer of ours from before that spoke of older ones
READY, OPEN, HAND, REVISE = "needs review", "incomplete", "checked by hand", "revise"
LABELS = {
    READY: ("0E8A16", "Nothing on the list is missing. It waits for a person"),
    OPEN: ("E99695", "Parts are missing, see the automatic comment"),
    HAND: ("C5DEF5", "A maintainer has overruled the automatic check"),
}
MOST = 300  # steps in one round. More than that looks like a mistake, so the round stops before it writes anything

# ---------- what a text says

WORDS = "no one two three four five six seven eight nine ten".split()


def word(n):
    return WORDS[n] if 0 <= n < len(WORDS) else str(n)


def many(n, one):
    return f"{word(n)} {one if n == 1 else one + 's'}"


def plain(text):
    """Small letters and digits only, so that bold type or another dash does not hide a question."""
    return re.sub(r"[^a-z0-9]", "", text.lower())


def tidy(text):
    return re.sub(r"<!--.*?-->", "", text or "", flags=re.S).replace("\r", "")


def links(text):
    """Addresses, without the comma or the dot of the sentence around them."""
    return [u.rstrip(".,;:!?*_") for u in re.findall(r"""https?://(?:(?![,;]https?://)[^\s)>\]"'`|，。、；：！？（）])+""", text or "")]


def shown(text):
    """Pictures in a text. A path on the computer of the author shows nothing there."""
    return [a or b for a, b in re.findall(r"""!\[[^\]]*\]\(\s*<?([^)\s>]+)|<img\b[^>]*?src="([^"]+)""", tidy(text)) if re.match("https?://|/", a or b)]


def dropped(text):
    """Files that somebody dropped into a text. They stand alone on their lines."""
    return re.findall(r"(?m)^\s*(https://github\.com/user-attachments/assets/[\w-]+)\s*$", tidy(text))


def questions(form):
    """(section, question) for each line that asks for something, without the boxes and the part for reviewers."""
    found, section = [], ""
    for line in re.split(r"\r?\n", form):
        if line.startswith("## "):
            section = line[3:].strip()
        elif line.startswith("- ") and not line.startswith("- [") and section != "For reviewers":
            found.append((section, re.sub(r":$", "", line[2:].rstrip(" #"))))
    return found


def behind(line, question):
    """What stands in the line behind the question."""
    left = len(plain(question))
    for at, letter in enumerate(line):
        if left <= 0:
            return line[at:]
        left -= len(plain(letter))
    return ""


SMALL = {"a", "an", "and", "are", "each", "for", "in", "of", "the", "their", "to", "with"}


def first(words):
    """The first two words that say something."""
    return [w.rstrip("s") for w in re.findall(r"[a-z0-9]+", words.lower()) if w not in SMALL][:2]


def answers(asked, text):
    """The answer to each question. It stands behind the question or on the lines below it. Somebody may have cut the question short, such as "Game and level:". If two questions begin alike, they come in the order of the form. A line with a space in front belongs to the answer above it."""
    every, got, now = [q for _, q in asked], {}, None
    for line in tidy(text).split("\n"):
        said = plain(line)
        full = max((q for q in every if said.startswith(plain(q))), key=len, default=None)
        head, sign, rest = re.match(r"([^:：]*)([:：]?)(.*)", line).groups()
        begin = first(head) if sign and not full and not line[:1].isspace() else []
        fits = [q for q in every if begin and first(q)[: len(begin)] == begin]
        short = fits[0] if len(fits) == 1 else next((q for q in fits if q not in got), None) if len(begin) > 1 else None
        if full or short:
            now = full or short
            got[now] = got.get(now, "") + (behind(line, full) if full else rest)
        elif re.match(r"\s*(#{1,6}\s|- \[[ xX]\])", line):
            now = None
        elif now:
            got[now] += "\n" + line
    return got


def unanswered(asked, text):
    """The questions without an answer. One with an "if" in it may stay open."""
    got = answers(asked, text)
    return [(part, q) for part, q in asked if not re.search(r"\bif\b", q) and not re.search(r"[^\W_]", re.sub(r"\b(TODO|TBD)\b", "", got.get(q, ""), flags=re.A))]


YES = re.compile(r"[✅✔️\s]*(?:yes\b|passed\b|是|已?通过|过(?!不))|[✅✔]", re.I | re.A)


def items(text):
    """The table of the self-check in a form: {number: (name, whether it says yes, result)}. Other tables may have numbers in front too, such as one of the seeds."""
    found = {}
    for line in re.split(r"(?mi)^#+\s*self-check\b.*$", tidy(text), maxsplit=1)[-1].split("\n"):
        row = [cell.strip(" *`") for cell in line.strip().strip("|").split("|", 3)]
        if re.match(r"\s*\|\s*\d\s*\|", line, re.A) and len(row) > 2:
            found.setdefault(int(row[0]), (row[1], bool(YES.match(row[2])), row[3] if len(row) > 3 else ""))
    return found


def share(words):
    """The percentage that says how close the task is to its game, or None."""
    percent = r"(?<![\d.,])(\d+(?:[.,]\d+)?)\s*(?:%|％|per ?cent\b)"
    found = re.findall(percent + r"\s*(?:close|similar)", words, re.I | re.A) or re.findall(percent, words, re.I | re.A)
    return max((float(n.replace(",", ".")) for n in found), default=None)


def alike(words):
    """What is wrong with the result of item 6, such as "level 4 of 5, pictures 4 of 5, 63% close to the game. No yes yet: 3 and 7". The text is empty if nothing is."""
    close = share(words)
    if close is None and len(re.findall(r"\d\s*(?:of|/|out of)\s*\d", words, re.A)) < 2:
        return f"Its result needs numbers, like this: level 4 of 5, pictures 4 of 5, 63% close to the game. No yes yet: 3 and 7. The [ten questions]({QUESTIONS}) lead to them."
    if close is not None and close < LEAST["close"]:
        return f"The task is {close:g}% close to the game, and it needs at least {LEAST['close']}%, see [how to count]({LEVEL})."
    if "2" in re.findall(r"\d+", "".join(re.findall(r"(?i)(?:no yes|not) yet:?([\d, and]*)", words)), re.A):
        return f"Question 2 has to be a yes, because a task is a [complete level]({LEVEL})."
    return ""


def by_person(words):
    """Whether the result of item 7 says who looked at the task and what this person has found, and not only that it was done."""
    return bool(re.search(r"\w[^:：]*[:：]\W*\w", words)) or len(re.findall(r"[a-z]{2,}|[^\W\d_a-z]", words.lower())) > 5


# Robots that exist. The same arm on another base or with another hand is one model, so each arm stands here once.
ARMS = [(name, re.compile(pattern, re.A)) for name, pattern in [
    ("Franka Panda", r"(?i)\bPanda\b|Franka(?! Research| ?FR3| Hand)"), ("Franka Research 3", r"(?i)\bFR3\b|Franka Research 3"), ("UR3e", r"(?i)\bUR3e?\b"), ("UR5e", r"(?i)\bUR5e?\b"),
    ("UR10e", r"(?i)\bUR10e?\b"), ("UR16e", r"(?i)\bUR16e?\b"), ("UR20", r"(?i)\bUR20\b"), ("UR30", r"(?i)\bUR30\b"), ("KUKA iiwa", r"(?i)\biiwa\b"), ("Kinova Gen3", r"(?i)\bGen ?3\b|TidyBot"), ("Kinova Jaco", r"(?i)\bJaco\b"),
    ("xArm5", r"(?i)\bx-?arm ?5\b"), ("xArm6", r"(?i)\bx-?arm ?6\b"), ("xArm7", r"(?i)\bx-?arm ?7\b"), ("Lite 6", r"(?i)\bLite ?6\b"), ("Stretch", r"(?i)\bStretch (?:[23]|SE ?3|RE ?\d)\b|Hello Robot"),
    ("TIAGo", r"(?i)\bTIAGo\b"), ("Unitree G1", r"(?<!(?i:galbot|agibot)[ -])(?<!(?i:genie)[ -])\bG1\b"), ("Unitree H1", r"\bH1(?:-2)?\b"), ("Unitree R1", r"(?i)Unitree R1"), ("Unitree Z1", r"\bZ1\b"),
    ("Unitree B2", r"(?i)Unitree B2"), ("Unitree Go2", r"(?i)Unitree Go2"), ("Marvin", r"(?i)\bMarvin\b"), ("PiPER", r"(?i)\bPiPER\b"), ("ARX", r"(?i)\bR5a?\b|ARX ?L5|ARX ?X5"), ("Sawyer", r"(?i)\bSawyer\b"),
    ("Baxter", r"(?i)\bBaxter\b"), ("ViperX", r"(?i)\bViperX|ALOHA"), ("WidowX", r"(?i)\bWidowX"), ("AgiBot Genie", r"(?i)Genie G\d|AgiBot"), ("Fourier GR", r"(?i)\bGR-?[123]\b|Fourier"),
    ("Flexiv Rizon", r"(?i)\bRizon|Flexiv"), ("Apptronik Apollo", r"(?i)Apptronik"), ("Galaxea", r"(?i)Galaxea"), ("Doosan", r"(?i)Doosan|\bM0609\b"), ("ABB", r"(?i)\bYuMi\b|\bABB\b"),
    ("FANUC", r"(?i)\bFANUC\b|\bCRX\b"), ("PR2", r"\bPR2\b"), ("Fetch", r"(?m)\b(?:[Aa]|[Tt]he|[Oo]ne) Fetch\b|\bFetch (?:Robotics|robot|mobile|(?:and|or) [A-Z])|(?:[,、，/+]|\b(?:and|or|plus)) *Fetch\b(?! \w)|\bFetch(?= *(?:$|[(,;|（，；、]))"), ("RB-Y1", r"(?i)\bRB-?Y1"),
    ("SO-101", r"(?i)\bSO-?(?:ARM)?10[01]\b"), ("Digit", r"(?i)Agility(?: Robotics)? Digit"), ("Spot", r"(?i)Boston Dynamics|\bSpot (?:arm|robot)"), ("Booster T1", r"(?i)Booster T1"),
    ("UBTECH Walker", r"(?i)UBTECH|Walker S"), ("Denso", r"(?i)\bDenso\b"), ("Rainbow RB", r"(?is)\bRB-?(?:3|5|6|10|16|20)\b|\A(?!.*\bRB-?Y1).*Rainbow Robotics"), ("Techman", r"(?i)\bTM5\b|Techman"), ("AUBO", r"(?i)\bAUBO\b"),
    ("Dobot", r"(?i)\bDobot\b"), ("JAKA", r"(?i)\bJAKA\b"), ("Elfin", r"(?i)\bElfin\b"), ("RealMan", r"(?i)RealMan|\bRM[67]5\b"),
    ("Toyota HSR", r"\bHSR\b"), ("Reachy", r"(?i)\bReachy\b"), ("OpenArm", r"(?i)\bOpenArm\b"), ("YAM", r"\bYAM\b"), ("Galbot", r"(?i)\bGalbot\b"), ("Kuavo", r"(?i)\bKuavo\b"),
    ("UFACTORY 850", r"(?i)UFACTORY ?850|\bUF ?850\b"), ("Yaskawa", r"(?i)Yaskawa|Motoman"),
]]


def arms(text):
    return [name for name, pattern in ARMS if pattern.search(text or "")]


# One robot with such a hand is enough, and "hand" alone says nothing, because the Franka Hand is a gripper.
DEXTEROUS = re.compile(r"(?i)dext(?:e|)rous|dexhand|\bAllegro\b|\bLEAP\b|\bShadow (?:Dext|Hand)|\bInspire\b|\bx-?hand\b|\bDex-?[1-9]|Linker ?Hand|Ability Hand|BrainCo|\bMANO\b|\bWuji\b|\bORCA ?Hand|(?:five|5|four|4|three|3|multi)-?\s?finger(?:ed)?\b(?! tip)|灵巧手", re.A)


def dexterous(text):
    """Whether a robot has such a hand. "No dexterous hand" says that it has none."""
    return bool(DEXTEROUS.search(re.sub(r"(?i)\b(?:no|not|nor|without)\b(?:\s+[\w-]+){0,2}?\s+(?:dext(?:e|)rous|(?:five|multi)-?\s?finger)|(?:没有?|不用|不是|无)灵巧手", "", text)))


LIVE = re.compile("Isaac|Omniverse|RTX|MuJoCo|Filament|PyBullet|TinyRenderer|SAPIEN|ManiSkill|Genesis|Gazebo|Webots|Drake|Newton|PhysX", re.I)
BLENDER = re.compile(r"[Bb]lender|\bCycles\b|\bEEVEE\b", re.A)
DRAWS = re.compile(r"\b(?:draws?|drawn|drew|renders?|rendered|re-rendered|renderer|films?|videos?|frames?|pictures?|images?|stills?)\b", re.I | re.A)
DENIES = re.compile(r"\b(?:no|not|nothing|none|cannot|zero|without|never|neither|nor|instead|rather|only used|only builds?)\b|n['’]t\b", re.I | re.A)
MODELS = re.compile(r"blender[- ](?:authored|made|built|modell?ed|models?|mesh\w*|assets?)\b|\boriginal blender\b|\b(?:authored|modell?ed|built) (?:in|with) blender"
                    r"|\b(?:mesh\w*|assets?|3d models?)\b(?:(?!render|draw)[^\n]){0,30}\bblender|\bto (?:build|model|make)\b|\bfor (?:building|making|modell?ing)\b", re.I | re.A)


def by_blender(text):
    """Whether Blender draws the pictures or the videos. Meshes that were made in Blender are fine."""
    parts = re.split(r"(?<=[.;!?])\s|[\n,;()，；（）]|\s(?:and|but|while)\s", re.sub(r",? see \[[^\]]*\]\([^)]*\)", "", tidy(text)))
    return any(BLENDER.search(s) and DRAWS.search(s) and not DENIES.search(s) and not MODELS.search(s) for s in parts)


N = r"\d+|one|two|three|four|five|six|seven|eight"
KINDS = re.compile(rf"\b({N})[ \t]+(?:(?!(?:{N})\b)[\w/-]+[ \t]+){{0,4}}?(?:kinds?|types?)\b(?=[^.;\n]{{0,40}}action)"
                   rf"|\b({N})[ \t]+(?:(?!(?:{N})\b)[\w/-]+[ \t]+){{0,3}}?action[ \t]+(?:kinds?|types?)\b"
                   r"|kinds of (?:physical )?action[^:\n]{0,60}:[ \t]*((?!1\b)\d+\b(?![.)、:])|1(?=[ \t]*(?:[,;(，；（\n]|$)))", re.I | re.A)


def kinds(text):
    """How many kinds of action the author counts, or None. It is None too if the author counts one more with a doubt, such as "which we count as handing over", because a person decides about this one."""
    if re.search(r"(?i)\bwe (?:also )?count (?:it |this |that )?as\b", text or ""):
        return None
    found = KINDS.search(re.sub(r"[*`_]", "", text or ""))
    said = found and (found[1] or found[2] or found[3])
    return None if not said else int(said) if said.isdigit() else WORDS.index(said.lower())


# ---------- what is still missing: (short name, words for the author)

ONE = f"One [renderer that draws live]({RENDERER}) has to draw everything: Isaac Sim, which we recommend, or MuJoCo."
THREE = f"[three robots of different models, or one robot with a dexterous hand]({ROBOTS})"
RUN = "> Use the Game2Sim Skill in skills/game2sim, and go through its references/self-check.md for the task folders of this pull request, one item after the other. Repair what does not pass, and write the results into pull.md."


def judge_pull(pull, asked):
    """`pull` needs its text, `body`, and its `tasks`: {folder: {"card": what task.json holds, or None, "table" and "evidence": whether results/trials.csv and results/self-check.md hold something}}."""
    miss, text = [], pull["body"] or ""
    say = lambda kind, words: miss.append((kind, words))
    got = answers(asked, text)
    at = lambda begin: got.get(next((q for _, q in asked if q.startswith(begin)), None), "")
    tasks = list(pull["tasks"].values())
    cards = [t["card"] for t in tasks if isinstance(t["card"], dict)]
    robots = [card["robot"] for card in cards if card.get("robot")]
    named = arms(at("Simulator, and the robots") + " " + json.dumps(robots, ensure_ascii=False, separators=(",", ":")))
    fingers = any(dexterous(words) for words in [at("Simulator, and the robots"), *(json.dumps(robot, ensure_ascii=False) for robot in robots)])
    least = len(tasks) if fingers else LEAST["robots"]
    if len(tasks) < least:
        say("robots", f"**Robots.** This pull request has {many(len(tasks), 'task folder')}. A task needs {THREE}, each with a folder of its own, and all folders go into the same pull request.")
    folders = lambda n: "One folder has" if n == 1 else f"{word(n)} folders have".capitalize()
    few = [len(card["seeds"]) for card in cards if isinstance(card.get("seeds"), list) and len(card["seeds"]) < LEAST["seeds"]]
    if few:
        say("seeds", f"**Seeds.** {folders(len(few))} only {many(min(few), 'seed')} in `task.json`. A task needs at least {LEAST['seeds']}.")
    if len(cards) < len(tasks):
        say("card", f"**task.json.** {folders(len(tasks) - len(cards))} no `task.json` that can be read.")
    table = sum(not t["table"] for t in tasks)
    if table:
        say("table", f"**Trials.** {folders(table)} no `results/trials.csv` that can be read.")
    left = unanswered(asked, text)
    if len(left) > 8:
        say("form", f"**Form.** {len(left)} lines of the [form]({FORM}) are missing or empty. Copy the newest form into the text at the top of this page, and answer every line.")
    elif left:
        say("form", f"**Form.** {'This line' if len(left) == 1 else 'These lines'} of the [form]({FORM}) {'is' if len(left) == 1 else 'are'} missing or empty:\n" + "\n".join(f"   - {part}: {q}" for part, q in left))
    told, all_items = items(text), items((ROOT / ".github" / "pull_request_template.md").read_text(encoding="utf-8"))
    without, why = [n for n in all_items if n not in told or not told[n][1]], at("What has no yes")
    left = [n for n in without if n == 7 or not re.search(rf"(?<!\d){n}(?!\d)", why)]  # with a reason, a person decides, but somebody always has to watch the videos
    if len(without) == len(all_items):
        say("check", f"**Self-check.** The [form]({FORM}) has a table with seven items, and here it has no results yet. Get the newest rules into your branch with `git pull --no-rebase --no-edit https://github.com/{HOME}.git main`, and let your AI go through the [seven items]({CHECK}) on your computer. Any assistant can do it, and this sentence starts it:\n\n   {RUN}\n")
    elif left:
        say("check", f"**Self-check.** {'This item has' if len(left) == 1 else 'These items have'} no yes yet: {', '.join(f'{n}. {all_items[n][0]}' for n in left)}. Let your AI go through [{'it' if len(left) == 1 else 'them'}]({CHECK}) again until {'it passes' if len(left) == 1 else 'they pass'}."
            + ("" if left == [7] else " If one has to stay as it is, write its number and the reason into the line below the table, and a person decides."))
    if len(without) < len(all_items) and not any(t["evidence"] for t in tasks):
        say("evidence", f"**Evidence.** There is no `results/self-check.md` that says what was done for each item and what came out. The [self-check]({CHECK}) says what belongs into it.")
    bare = [n for n in (1, 2, 3, 4) if told.get(n, ("", False))[1] and not re.search(r"[^\W_]", told[n][2])]
    if bare:
        say("results", f"**Results.** The table says yes and nothing more for {', '.join(f'{n}. {all_items[n][0]}' for n in bare)}. Write down what came out, as in the examples of the [self-check]({CHECK}).")
    if told.get(5, ("", False))[1] and not re.search(r"\d", told[5][2]):
        say("model", f"**Item 5.** The table does not say how far the two models came with each robot. Write it like this: model A 6 of 6, 6 of 6, and 3 of 6 sub-goals, model B 2 of 6, 4 of 6, and 1 of 6.")
    if told.get(6, ("", False))[1] and alike(told[6][2]):
        say("alike", f"**Item 6.** {alike(told[6][2])}")
    if told.get(7, ("", False))[1] and not by_person(told[7][2]):
        say("person", "**Item 7.** The table does not say who has looked at the pictures and the videos, and what looked wrong. Write it like this: your name: the tap had no handle, and now it has one.")
    place = links(at("Links to the videos"))
    films = {*(u for u in links(text) if re.search(r"(?i)\.(mp4|webm|mov|m4v)(?:$|[?#])", u)), *(u for u in place if re.search(r"(?i)user-attachments|youtu|bilibili|b23\.tv|vimeo|drive\.google", u)), *dropped(text)}
    needs = max(len(tasks), least) + 1
    if len(films) < needs and not any("/tree/" in u for u in place):
        say("videos", f"**Videos.** We find {'links to ' + many(len(films), 'video') if films else 'no link to a video'} in the text. This task needs at least {word(needs)}: a win and a loss with the first robot"
            + (", and a win with each of the others" if needs > 2 else "") + ". For basic manipulation, the shortcut takes the place of the loss.")
    line = links(at("One picture each"))
    pictures = {*shown(text), *line, *(u for u in links(text) if re.search(r"(?i)\.(?:png|jpe?g|webp|gif)(?:$|[?#])", u))}
    if len(pictures) < LEAST["pictures"] and not any("/tree/" in u for u in line):
        say("pictures", f"**Pictures.** We find {many(len(pictures), 'picture')} in the text. Show at least four, each with its full address: the whole scene, a close-up, the robot at work, and what the model sees.")
    draws = at("What draws the pictures")
    if by_blender(draws):
        say("blender", f"**Renderer.** Blender draws pictures here. {ONE}")
    elif re.search(r"\w", draws, re.A) and not LIVE.search(draws):
        say("renderer", f"**Renderer.** The form does not name the renderer of a simulator. {ONE}")
    kept = at("Link to the recordings")
    if re.search(r"\w", kept, re.A) and not links(kept):
        say("recordings", "**Recordings.** The form has no link to them. Upload one full recording for every seed and robot, and link them.")
    count = kinds(at("Scored sub-goals"))
    if count is not None and count < LEAST["kinds"] and not (cards and all(card.get("ability") == "Basic manipulation" for card in cards)):
        say("actions", f"**Actions.** The form counts {many(count, 'kind')} of action without grasping and placing. A task needs at least {word(LEAST['kinds'])}, see [what a task needs]({NEEDS}). "
            "Basic manipulation may have fewer, and it earns half the points. For such a task, write `Basic manipulation` under `ability` in `task.json`.")
    return {"miss": miss, "named": named, "films": len(films), "pictures": len(pictures), "kinds": count}


def judge_proposal(issue, asked):
    miss, body = [], issue["body"] or ""
    say = lambda kind, words: miss.append((kind, words))
    own = sorted([{"at": issue.get("lastEditedAt") or issue["createdAt"], "body": body}, *({**c, "body": re.sub(r"(?m)^[ \t]*>.*$", "", c["body"])} for c in issue["comments"] if c["by"] == issue["by"])], key=lambda c: c["at"])
    named, said = arms("\n".join(c["body"] for c in own)), "\n".join(c["body"] for c in own)
    for _, q in asked:
        said = said.replace(q, "")  # the form speaks of dexterous hands itself
    if len(named) < LEAST["robots"] and not (named and dexterous(said)):
        found = f"We find {many(len(named), 'model')} here: {', '.join(named)}." if named else "We find no name of a robot model in the text."
        say("robots", f"**Robots.** {found} A task needs {THREE}, and every robot has to exist. Name all of them, also those that come later.")
    pictures = len({u for c in own for u in [*shown(c["body"]), *dropped(c["body"]), *(u for u in links(c["body"]) if re.search(r"(?i)\.(?:png|jpe?g|webp|gif|mp4|webm|mov)(?:$|[?#])", u))]})
    if not pictures:
        say("picture", f"**Picture.** There is no picture of your scene yet. Finish one corner first, and post a picture of it here. [The look]({LOOK}) shows how.")
    draws = [c for c in own if BLENDER.search(tidy(c["body"]))]
    if draws and by_blender(draws[-1]["body"]):  # what the author said last counts
        say("blender", f"**Renderer.** Blender draws the pictures here. {ONE}")
    scene = {u for c in own for u in shown(c["body"])}  # a picture of the scene is no link to the level
    if not {*links(said)} - scene:
        say("link", "**Level.** Link a video or a page that shows the level.")
    return {"miss": miss, "named": named, "pictures": pictures, "open": len(unanswered(asked, body))}


TEXT = {
    "pull": ("this pull request", "Push to the same branch, or edit the text at the top. ", f"[What a task needs]({NEEDS}) has the whole list, and the [form]({FORM}) has every line."),
    "issue": ("this proposal", "Edit the text at the top, or add a comment. ", f"[What a task needs]({NEEDS}) has the whole list."),
}


def comment(miss, kind):
    what, how, more = TEXT[kind]
    mark = "<!-- form " + "".join(name + " " for name, _ in miss) + "-->\n"
    if not miss:
        return f"{mark}An automatic check has read {what}. Nothing on its list is missing, and it now waits for a person."
    parts = "\n".join(f"{at}. {words}" for at, (_, words) in enumerate(miss, 1))
    return (f"{mark}An automatic check has read {what}. {'One part is' if len(miss) == 1 else 'These parts are'} still missing:\n\n{parts}\n\n"
            f"{how}The check then runs again by itself, and when nothing is missing, {what} goes to the reviewers. {more} If the check is wrong, say so here and write `@{OWNER}`, so that a person hears of it.")


# ---------- GitHub


def github(method, path, body=None):
    request = urllib.request.Request(f"https://api.github.com/{path}", method=method, data=None if body is None else json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=60) as answer:
        text = answer.read()
    return json.loads(text) if text else None


def ask(query, **variables):
    """One question to GitHub, three times if need be."""
    for again in (1, 2, 3):
        try:
            told = github("POST", "graphql", {"query": query, "variables": {"o": OWNER, "n": NAME, **variables}})
            if told.get("errors"):
                raise OSError(json.dumps(told["errors"])[:400])
            return told["data"]["repository"]
        except (OSError, ValueError):
            if again == 3:
                raise
            time.sleep(4 * again)


WHO = "author { login }"


def wrap(fields, more=""):
    return f"query($o: String!, $n: String!{more}) {{ repository(owner: $o, name: $n) {{ {fields} }} }}"


def pages(what, fields, size):
    """Everything that is open, with the words of everybody under it."""
    found, after = [], None
    query = wrap(f"{what}(states: OPEN, first: {size}, after: $a) {{ pageInfo {{ hasNextPage endCursor }} nodes {{ number title body createdAt lastEditedAt {WHO} labels(first: 20) {{ nodes {{ name }} }} "
                 f"comments(last: 100) {{ nodes {{ databaseId body createdAt authorAssociation {WHO} }} }} "
                 f"marks: timelineItems(last: 40, itemTypes: [LABELED_EVENT]) {{ nodes {{ ... on LabeledEvent {{ createdAt label {{ name }} }} }} }} {fields} }} }}", ", $a: String")
    while True:
        page = ask(query, a=after)[what]
        found += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        after = page["pageInfo"]["endCursor"]
    who = lambda x: (x.get("author") or {}).get("login")
    return [{**x, "by": who(x), "labels": [label["name"] for label in x["labels"]["nodes"]],
             "comments": [{"id": c["databaseId"], "by": who(c), "body": c["body"], "at": c["createdAt"], "ours": c["authorAssociation"] in ("OWNER", "MEMBER", "COLLABORATOR")} for c in x["comments"]["nodes"]]} for x in found]


def batch(things, line, size):
    """Many small questions in a few requests, four of them at the same time."""
    def one(part):
        told = ask(wrap("\n".join(f"x{at}: {line(thing)}" for at, thing in enumerate(part))))
        return [told[f"x{at}"] for at in range(len(part))]

    with ThreadPoolExecutor(4) as pool:
        return [answer for part in pool.map(one, [things[at : at + size] for at in range(0, len(things), size)]) for answer in part]


def tree(ref):
    return f"object(expression: {json.dumps(ref + ':tasks')}) {{ ... on Tree {{ entries {{ name type }} }} }}"


def load():
    """The open pull requests with a task, those without one, and the proposals."""
    pulls = pages("pullRequests", "isDraft commits(last: 1) { nodes { commit { oid committedDate checkSuites(first: 1) { nodes { createdAt } } } } } "
                  "timelineItems(last: 1, itemTypes: [READY_FOR_REVIEW_EVENT, REOPENED_EVENT]) { nodes { ... on ReadyForReviewEvent { createdAt } ... on ReopenedEvent { createdAt } } }", 40)
    issues = pages("issues", "", 50)
    old = {entry["name"] for entry in ask(wrap("x: " + tree("HEAD")))["x"]["entries"]}
    for pull, there in zip(pulls, batch(pulls, lambda p: tree(f"refs/pull/{p['number']}/head"), 30)):
        pull["tasks"] = {e["name"]: {"card": None, "table": False, "evidence": False} for e in (there or {"entries": []})["entries"] if e["type"] == "tree" and e["name"] not in old}
    files = [(pull, folder, name) for pull in pulls for folder in pull["tasks"] for name in ("task.json", "results/trials.csv", "results/self-check.md")]
    ref = lambda f: json.dumps(f"refs/pull/{f[0]['number']}/head:tasks/{f[1]}/{f[2]}", ensure_ascii=False)
    for (pull, folder, name), blob in zip(files, batch(files, lambda f: f"object(expression: {ref(f)}) {{ ... on Blob {{ isBinary byteSize {'text' if f[2] == 'task.json' else ''} }} }}", 60)):
        if name != "task.json":
            pull["tasks"][folder]["evidence" if "check" in name else "table"] = bool(blob) and not blob.get("isBinary") and blob.get("byteSize", 0) > 200
            continue
        try:
            pull["tasks"][folder]["card"] = json.loads(blob["text"].lstrip("\ufeff"))
        except (TypeError, KeyError, AttributeError, ValueError):
            pass
    proposals = [i for i in issues if re.match(r"(?i)\s*\[?proposal", i["title"]) or {"proposed", "claimed"} & set(i["labels"])]
    return [p for p in pulls if p["tasks"]], [p for p in pulls if not p["tasks"]], proposals


def times(x, is_pull):
    """Whether it waits for its author, whether its author has changed it since our last word, and whether we have told its author the newest rules after the last change."""
    last = lambda times: max((t for t in times if t), default="")
    commit = (((x.get("commits") or {}).get("nodes") or [{}])[0] or {}).get("commit") or {}
    suites = (commit.get("checkSuites") or {}).get("nodes") or [{}]
    moves = [move.get("createdAt") for move in (x.get("timelineItems") or {}).get("nodes") or []]
    said = [c["at"] for c in x["comments"] if c["by"] == x["by"]]
    ours = last(c["at"] for c in x["comments"] if c["ours"] and c["by"] != x["by"])
    rules = last(c["at"] for c in x["comments"] if c["ours"] and c["by"] != x["by"] and re.search(r"(?i)self-check|what-a-task-needs|CONTRIBUTING", c["body"]))  # a welcome tells nobody the rules
    pushed = suites[0].get("createdAt") or commit.get("committedDate")  # the clock of GitHub, if it knows the commit, and not that of the author's computer
    edited = last([x["createdAt"], x.get("lastEditedAt"), pushed, *moves])
    changed = edited if is_pull else last([edited, *said])
    shows = [] if is_pull else [c["at"] for c in x["comments"] if c["by"] == x["by"] and links(re.sub(r"(?m)^[ \t]*>.*$", "", tidy(c["body"])))]  # "I am working on it" is no work done yet
    asked = last([ours, *(mark["createdAt"] for mark in (x.get("marks") or {}).get("nodes") or [] if mark["label"]["name"] == REVISE)])  # the label alone is a word of ours too
    return {"waits": REVISE in x["labels"] and asked > last([changed, *said]), "done": last([edited, *shows]) > asked, "told": rules > SINCE and rules > changed}


def form(name):
    return questions((ROOT / ".github" / name).read_text(encoding="utf-8"))


def taken(pulls, proposals, asked):
    """{proposal: its pull requests}. A number that somebody only mentions counts for a proposal of their own, and for no other one."""
    by, has = {i["number"]: i["by"] for i in proposals}, {}
    for pull in pulls:
        body = tidy(pull["body"])
        named = re.search(r"(?:#\s*|/issues/|^\W*)(\d+)\b", answers(asked, body).get("Proposal", "").strip().split("\n")[0], re.A)
        closed = re.findall(r"(?i)\b(?:clos|fix|resolv)\w*:?\s+#(\d+)", body, re.A)
        spoken = [int(a or b) for a, b in re.findall(r"#(\d+)\b|/issues/(\d+)", body, re.A)]
        for n in {*([int(named[1])] if named else []), *map(int, closed), *(n for n in spoken if by.get(n) == pull["by"])}:
            has.setdefault(n, []).append(pull["number"])
    return has


def judge_all():
    pulls, small, proposals = load()
    asked, asked_first = form("pull_request_template.md"), form("ISSUE_TEMPLATE/propose-task.md")
    has = taken(pulls + small, proposals, asked)
    return ([{**p, **times(p, True), **judge_pull(p, asked)} for p in pulls], small,
            [{**i, "pulls": has.get(i["number"], []), **times(i, False), **judge_proposal(i, asked_first)} for i in proposals])


def plan(x, kind):
    """What has to change under one of them. A part that was not on the list before gets a new comment, because nobody hears of an edited one."""
    left_alone = x["isDraft"] if kind == "pull" else bool(x["pulls"]) or bool({"claimed", "accepted", "deferred", "in-review"} & set(x["labels"]))
    miss, at, steps = [] if HAND in x["labels"] else x["miss"], f"issues/{x['number']}", []
    state = None if left_alone else OPEN if miss else None if x.get("waits") else READY
    off = [label for label in (OPEN, READY) if label != state] + [REVISE] * (state == READY and bool(x.get("done")))
    steps += [("DELETE", f"{at}/labels/{urllib.parse.quote(label, safe='')}", None) for label in off if label in x["labels"]]
    if state and state not in x["labels"]:
        steps.append(("POST", f"{at}/labels", {"labels": [state]}))
    if left_alone:
        return steps
    mine = [c for c in x["comments"] if (c["by"] or "").startswith("github-actions") and c["body"].startswith("<!-- form")]
    before = mine[-1]["body"][9 : mine[-1]["body"].find("-->")].split() if mine else []
    words, fresh = comment(miss, kind), any(name not in before for name, _ in miss)
    new = ("POST", f"{at}/comments", {"body": words})
    if not mine:
        return steps + ([new] if miss and not x.get("told") else [])
    if mine[-1]["body"].strip() == words.strip():
        return steps
    old = f"issues/comments/{mine[-1]['id']}"
    return steps + ([new, ("DELETE", old, None)] if fresh and not x.get("told") else [("PATCH", old, {"body": words})])


def everything(go):
    began = time.time()
    pulls, small, proposals = judge_all()
    steps = [step for p in pulls for step in plan(p, "pull")] + [step for i in proposals for step in plan(i, "issue")]
    complete = lambda x: ", ".join(name for name, _ in x["miss"]) or ("complete, waits for its author" if x["waits"] else "complete")
    for p in pulls:
        print(f"Pull request {p['number']} {p['by']} | {'draft' if p['isDraft'] else complete(p)}")
    for i in proposals:
        print(f"Proposal {i['number']} {i['by']} | {'has pull request ' + ' '.join(map(str, i['pulls'])) if i['pulls'] else complete(i)}")
    print(f"{len(pulls)} pull requests with a task, {len(small)} without, {len(proposals)} proposals, read in {time.time() - began:.0f} s")
    count = lambda method, place: sum(s[0] == method and bool(re.search(place, s[1])) for s in steps)
    print(f"{len(steps)} steps: {count('POST', 'comments$')} new comments, {count('PATCH', 'comments')} renewed, {count('DELETE', 'comments')} taken back, {count('POST', 'labels$')} labels on, {count('DELETE', 'labels')} labels off")
    if not go:
        return
    if len(steps) > MOST:
        sys.exit(f"{len(steps)} steps, more than {MOST}")
    there = {label["name"] for label in github("GET", f"repos/{HOME}/labels?per_page=100")}
    for label, (color, description) in LABELS.items():
        if label not in there:
            github("POST", f"repos/{HOME}/labels", {"name": label, "color": color, "description": description})
    for method, place, body in steps:
        try:
            github(method, f"repos/{HOME}/{place}", body)
        except urllib.error.HTTPError as error:
            if method != "DELETE" or error.code != 404:
                raise SystemExit(f"{method} {place}: {error} {error.read()[:300]}")
        print(method, place, flush=True)
        time.sleep(1)


# ---------- on your computer


def bare(words):
    """Without the marks that only GitHub shows."""
    return re.sub(r"[*`]", "", re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", words))


def mine(text):
    """Says the same about a proposal that is not posted yet. Returns whether nothing is missing."""
    miss = judge_proposal({"body": text, "by": "you", "createdAt": "", "comments": []}, form("ISSUE_TEMPLATE/propose-task.md"))["miss"]
    for at, (_, words) in enumerate(miss, 1):
        print(f"{at}. " + bare(words))
    print(("\n" if miss else "") + (f"{many(len(miss), 'part')} still missing.".capitalize() if miss else "Nothing is missing."))
    return not miss


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    words = sys.argv[1:]
    if words in ([], ["--go"]) and os.environ.get("GITHUB_TOKEN"):
        everything(bool(words))
    elif len(words) != 1 or words[0].startswith("-"):
        sys.exit(__doc__)
    else:
        sys.exit(0 if mine(Path(words[0]).read_text(encoding="utf-8-sig")) else 1)


if __name__ == "__main__":
    main()
