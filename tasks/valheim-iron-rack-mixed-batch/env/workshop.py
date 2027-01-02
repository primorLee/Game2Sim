"""An iron hearth at the lower end of a timber longhouse."""

import numpy as np

from . import ironwork, longhouse, provisions
from .layout import DRAWER, PORTIONS, PRESS, X
from .pipeline.hardware import DECK
from .pipeline.joinery import Interior
from .rules import RECIPES
from .skin import Skin


class Workshop(Interior):
    def __init__(self, sim):
        super().__init__()
        self.rng = np.random.default_rng(275)
        self.patterns = {}
        self.finish("flesh", "d0614d", 0.0, 0.39)
        self.finish("timber", "f8dcb4", 0.01, 0.98, "bark_brown_02", 0.115)
        self.finish("griddle", "4c4240", 0.48, 0.75, "rusty_metal_03", 0.12, tint_only=True)
        self.finish("grain", "835024", 0.02, 0.86, "rough_wood", 0.17, tint_only=True)
        self.finish("maple", "ffeac7", 0.0, 0.89, "rough_wood", 0.31)
        self.finish("alder", "f2c492", 0.0, 0.87, "rough_wood", 0.34)
        self.finish("heartwood", "fff3c7", 0.0, 0.86, "rough_wood", 0.235, tint_only=True)
        self.finish("burl", "904216", 0.01, 0.88)
        self.finish("glaze", "0f4542", 0.055, 0.80, "dark_rock", 0.43, tint_only=True)
        self.finish("gilt", "edb85e", 0.26, 0.57)
        self.finish("brickred", "8b2013", 0.09, 0.81, "brown_leather", 0.12, tint_only=True)
        self.finish("hyde", "6d2f14", 0.0, 0.91, "brown_leather", 0.086, tint_only=True)
        self.finish("feed", "573929", 0.42, 0.90, "rusty_metal_03", 0.18)
        self.desk(sim.key, dark=True)
        self.tray(DRAWER)
        ironwork.bellows(self, *PRESS)
        ironwork.tables(self)
        ironwork.wood(self)
        self.fire = ironwork.stand(self)
        self.skins = [Skin(self, n) for n in PORTIONS]
        self.room()
        self.lighting()
        self.lit = None

    def room(self):
        longhouse.finishes(self)
        longhouse.shell(self)
        longhouse.chimney(self)
        longhouse.outside(self)
        provisions.food(self)
        for i in (-1, 1):
            self.barrel(i * 0.906, -0.54, 0, 0.65)
            self.lantern(i * 0.906, -0.54, 0.667)
            self.lantern(i * 0.579, -0.744, DECK)

    def lighting(self):
        self.light(
            "window",
            (-0.83, 0.54, 2.06),
            "ffe7d0",
            31700,
            None,
            aim=(0.12, -0.68, 0.71),
            shadow=True,
            bulb=0.043,
            resolution=3072,
        )
        self.light(
            "task",
            (0.683, -0.008, 1.61),
            "fff1e3",
            159000,
            3.5,
            aim=(0.081, -0.524, 0.74),
            cutoff=42,
            shadow=True,
            bulb=0.064,
            resolution=2048,
        )
        self.light("sky", (0.65, -0.92, 1.68), "89caff", 78000, 3.9)
        self.light("fill", (1.1, 0.22, 1.28), "ffe4cb", 39600, 3.1)
        self.light("rim", (-0.857, -0.451, 1.469), "85c6ff", 38300, 2.58, bulb=0.18)
        for i in (-1, 1):
            self.light(str(i), (i * 0.88, -0.405, 0.898), "ff9037", 6780, 1.06)
            self.light("sconce" + str(i), (i * 0.588, -0.703, 0.819), "ff922d", 1480, 0.344)
        for i in (-1, 0, 1):
            self.light(
                "fire" + str(i),
                (X[2] + i * 0.18, -0.631, 0.766),
                "ff6912",
                120,
                0.261,
                bulb=0.049,
            )

    def animate(self, camera, sim, hud):
        ironwork.accordion(camera, sim)
        for skin in self.skins:
            n = skin.name
            stage = hud["state"][n]
            if stage == "raw" and hud["heat"][n] * 100 >= 0.5 * RECIPES[n[0]][0]:
                stage = "turning"
            skin.animate(camera, sim.flanks[n], stage)
        lit = hud["fire"]
        if self.lit != lit:
            for obj, name, mat in camera.dynamic:
                if name == "@bed" and mat in {"ember", "orange"}:
                    obj.set_material(camera.materials[mat if lit else "soot"])
            self.lit = lit
        power = self.fire.animate(camera, hud["clock"], float(lit))
        for i in (-1, 0, 1):
            camera.lights["fire" + str(i)].set_intensity(202 * power if lit else 0)
