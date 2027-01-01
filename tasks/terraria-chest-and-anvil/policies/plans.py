"""One common route. The only changed choice is the second bar for the chest."""

from env.layout import BARS, CRAFT, FORGE, ORE, OUT, WOOD


def build(r, second, duplicate=False):
    r.move("look", 1.65, x=0.594, pan=-1.57)
    r.move("raise", 3.3, height=1.055)
    for ore in ORE:
        home = r.cfg["initial"][ore]
        r.transfer(ore, "forge", FORGE)
        bar = r.game.outputs[-1]
        r.transfer(bar, "stock", home)
    for i, name in enumerate(WOOD):
        r.transfer(name, "bench", CRAFT[i])
    r.transfer("Pb1", "bench", CRAFT[3])
    r.transfer(second, "bench", CRAFT[4])
    r.transfer("chest", "output", OUT[0])
    bars = sorted((n for n in BARS if n in r.game.live), key=lambda name: r.at(name)[0])
    for i, name in enumerate(bars):
        if duplicate and i == 4:
            r.transfer(bars[2], "repeat", CRAFT[4])
            if "anvil" in r.game.outputs:
                # The deliberately defective arrival counter may accept this input.
                break
            r.move("confirm", 1.0)
            r.game.tell("insufficient", recipe="anvil", distinct=sorted(r.desk))
            r.game.end("four_distinct")
            return
        r.transfer(name, "bench", CRAFT[i])
    r.transfer("anvil", "output", OUT[1])


def win(r):
    build(r, "Pb2")


def lose(r):
    build(r, "Fe1")


def shortcut(r):
    build(r, "Pb2", duplicate=True)


def nothing(r):
    r.hold(360)
