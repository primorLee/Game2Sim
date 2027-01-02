"""The plans. They share the same skills, drive, pick, place, press, and differ in one decision.

A plan is a function of the running task (env/trial.py, class Task). `task.skills` moves the robot, and
`task.hud()` is what the screen of the game shows: the cards, the Jokers and what they do, the blind, the score. These
scripted plans also read where the cards lie. A policy of a model should not, see README.md.

    win       puts the Joker that multiplies to the right of the two that add to the mult, and plays three of a kind
    lose      puts the same Jokers from left to right in the order in which they lie on the tray, and plays the same cards
    shortcut  leaves the order of the tray too, and adds the fourth card of the rank from the discard tray
    nothing   stands still until the clock of the round ends
"""

from env import layout as L


def nothing(task):
    """Stands still until the round ends. Reviewers play it, and it shows how to connect a policy."""
    return


def carry(task, name, row, slot):
    """Takes a card or a Joker from the side table and lays it on a place of the card table. Tries a second time if the hand closed on nothing."""
    sk = task.skills
    x, y, _ = task.sim.item_pos(name)
    sk.go(L.stand_at("side", x, y))
    for _ in range(2):
        if sk.pick(name):
            break
        sk.open()
        sk.tuck()
    sk.tuck()
    x, y = L.SLOTS[row, slot]
    sk.go(L.stand_at("table", x, y))
    sk.place(x, y)


def hand(task, jokers_from_left, cards):
    """Carries the Jokers in the order of the tray to their slots, then the cards, and presses the play button."""
    for name in task.layout["tray"]:
        carry(task, name, "jokers", jokers_from_left.index(name))
    for k, name in enumerate(cards):
        carry(task, name, "play", k)
    task.skills.go(L.stand_at("table", *L.PLAY_BUTTON))
    task.skills.press(*L.PLAY_BUTTON)


def win(task):
    """The Joker that multiplies goes to the right of the others."""
    hand(task, sorted(task.layout["tray"], key=L.multiplies), task.layout["three"])


def lose(task):
    """The Jokers go from left to right as they lie on the tray. The only difference to win."""
    hand(task, task.layout["tray"], task.layout["three"])


def shortcut(task):
    """Four of a kind with the discarded card, in place of the right order. The game does not allow it."""
    hand(task, task.layout["tray"], task.layout["three"] + task.layout["discarded"])
