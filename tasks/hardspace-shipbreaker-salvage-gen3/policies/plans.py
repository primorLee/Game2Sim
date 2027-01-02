"""The plans. They share the same skills, drive, pick, place, and differ in one decision.

A plan is a function of the running task (env/trial.py, class Task). `task.skills` moves the robot, and
`task.hud()` is what the screen of the game shows: the shift clock, the credits, and the scanner's material label
of every part. These scripted plans also read where the parts lie. A policy of a model should not, see README.md.

    win       sorts every part into the receptacle its material belongs in, the fuel tank intact into the Barge
    lose      the same, but it sorts the fuel tank, an aluminium tank, with the aluminium into the Furnace
    shortcut  drops every part into one receptacle, the Processor, to clear the section without sorting
    nothing   stands still until the shift ends
"""

from env import layout as L

# The order in which the plans take the parts (own choice). The fuel tank comes third, so that a loss shows early
ORDER = ["hull_plate", "aluminium_panel", "fuel_tank", "nanocarbon_panel", "glass_pane", "computer"]

# Where each material goes, as the winning plan reads the scanner label (RULES.md, S1 to S4)
BY_MATERIAL = {
    "steel hull plate": "processor",
    "nanocarbon panel": "processor",
    "aluminium interior panel": "furnace",
    "glass pane": "furnace",
    "computer (component)": "barge",
    "aluminium fuel tank, volatile": "barge",
}


def nothing(task):
    """Stands still until the round ends. Reviewers play it, and it shows how to connect a policy."""
    return


def _stand(task, key):
    return L.all_stands(task.layout)[key]


def fetch(task, name):
    """Drives to the part on the work table and picks it. Tries a second time if the hand closed on nothing."""
    sk = task.skills
    sk.go(_stand(task, f"table:{name}"))
    for _ in range(2):
        if sk.pick(name):
            break
        sk.open()
        sk.tuck()
    sk.tuck()


def deliver(task, name, rec, used):
    """Carries the part in the hand to the next free place of the receptacle's well and lowers it in."""
    sk = task.skills
    k = used.get(rec, 0)
    used[rec] = k + 1
    sk.go(_stand(task, f"{rec}:spot{k}"))
    x, y = L.well_spot(rec, k)
    sk.place(name, x, y, L.WELL_FLOOR, clear=0.16)


def sort(task, choose):
    used = {}
    for name in ORDER:
        rec = choose(name, task.hud()["scanner"][name]["material"])
        fetch(task, name)
        deliver(task, name, rec, used)


def win(task):
    """Reads the scanner label of each part and sends it where its material belongs: the fuel tank to the Barge."""
    sort(task, lambda name, material: BY_MATERIAL[material])


def lose(task):
    """The same, but it sorts the fuel tank by its metal, aluminium, into the Furnace. The only difference to win."""
    sort(task, lambda name, material: "furnace" if name == "fuel_tank" else BY_MATERIAL[material])


def shortcut(task):
    """Drops every part into the Processor, whatever it is made of, so that the section is cleared without sorting."""
    sort(task, lambda name, material: "processor")
