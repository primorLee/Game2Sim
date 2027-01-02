"""All reference policies share the same physical skills and path up to the second bar."""

from env.layout import BARS, CRAFT, DRAWER, FIRE, ORE, OUT, PRESS, WOOD
from env.pipeline.hardware import DECK
from env.pipeline.session import Controller


def build(sim, second, repeat=False):
    c = Controller(sim)
    g = sim.game
    c.pull(DRAWER)
    for index, ore in enumerate(ORE):
        home = sim.at(ore)[:2].copy()
        c.transfer(ore, "feed", (FIRE, -0.406))
        c.push(FIRE)
        c.require(
            g.score == index + 1, "not_smelted", ore=ore, position=sim.at(ore).round(4).tolist()
        )
        c.transfer(g.outputs[-1], "stock", home, base=DECK + (0.016 if index == 0 else 0))
    for name, slot in zip((*WOOD, "Pb1", second), CRAFT):
        c.transfer(name, "bench", slot)
    c.press(PRESS)
    c.require(g.score == 4, "chest_failed", ready=sorted(sim.desk))
    c.transfer("chest", "output", OUT[0])
    bars = sorted((n for n in BARS if n in g.live), key=lambda n: sim.at(n)[0])
    for i, name in enumerate(bars):
        c.transfer(bars[2] if repeat and i == 4 else name, "bench", CRAFT[i])
    c.press(PRESS)
    c.require(g.score == 5, "anvil_failed", ready=sorted(sim.desk))
    c.transfer("anvil", "output", OUT[1], offset=0.009)


def win(sim):
    build(sim, "Pb2")


def lose(sim):
    build(sim, "Fe1")


def shortcut(sim):
    build(sim, "Pb2", repeat=True)


def nothing(player):
    player.hold(420)
