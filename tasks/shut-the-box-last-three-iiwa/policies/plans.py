"""Only current dice and open numbers enter a decision. No seed or future rolls."""

from env.rules import legal


def choice(available, total, mode):
    if set(available) == {4, 5, 9} and total == 9:
        return {"win": (9,), "lose": (4, 5), "shortcut": (4, 5, 9)}[mode]
    return next(legal(available, total), ())


def play(obs, mode):
    return (
        ("press",)
        if obs["total"] is None
        else ("bank", *choice(obs["open"], obs["total"], mode))
    )


def win(obs):
    return play(obs, "win")


def lose(obs):
    return play(obs, "lose")


def shortcut(obs):
    return play(obs, "shortcut")


def nothing(obs):
    return ("wait",)
