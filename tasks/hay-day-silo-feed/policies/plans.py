"""Reference plans have the printed crop labels. Only one priority is changed."""


def route(tools, labels, corn_first=True, cheat=False):
    available = list(labels)
    first = "C" if tools.display()[0] else "W"
    order = first + "WW" + ("CW" if corn_first else "WC")
    for step, crop in enumerate(order):
        i = available.index(crop)
        available[i] = "-"
        tools.take(i)
        tools.place(release=not (cheat and step == 4))
        for _ in range(4):
            w, c, _ = tools.display()
            if w < 2 or c < 1:
                break
            tools.press(hold=0.7 if cheat else 0.22)


def win(tools, labels):
    route(tools, labels)


def lose(tools, labels):
    route(tools, labels, corn_first=False)


def shortcut(tools, labels):
    route(tools, labels, cheat=True)


def nothing(tools):
    tools.wait(60)
