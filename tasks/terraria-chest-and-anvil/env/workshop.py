"""A smith's bench in a hillside mine. All meshes are built from measurements."""

import numpy as np

from . import cavern, furnace, stock
from .layout import BARS, CRAFT, DRAWER, FIRE, ORE, OUT, PRESS, STOCK, WOOD
from .pipeline.hardware import DECK
from .pipeline.joinery import Interior


class Workshop(Interior):
    def __init__(self, sim):
        super().__init__()
        self.rng = np.random.default_rng(1783)
        self.desk(sim.key)
        self.tray(DRAWER)
        self.button(PRESS)
        self.layout()
        self.stock()
        self.smithy()
        self.lighting()

    def lighting(self):
        self.light(
            "window",
            (-0.97, 0.54, 2.02),
            "ffe4ce",
            33500,
            None,
            aim=(0.20, -0.64, 0.71),
            shadow=True,
            bulb=0.03,
            resolution=3072,
        )
        self.light(
            "task",
            (0.683, -0.018, 1.512),
            "fff0d9",
            165000,
            3.5,
            aim=(0.091, -0.524, 0.71),
            cutoff=40,
            shadow=True,
            bulb=0.059,
            resolution=2048,
        )
        self.light("sky", (0.51, -0.92, 1.61), "6bbcfe", 76500, 3.5)
        self.light("fill", (1.1, 0.22, 1.28), "fde7e0", 46500, 3.1)
        self.light("rim", (-0.887, -0.471, 1.419), "8dbff8", 28200, 2.58, bulb=0.18)
        self.light("forge", (FIRE, -0.685, 0.998), "ff681b", 12150, 0.65, bulb=0.043)
        for i in (-1, 1):
            self.light(str(i), (i * 0.82, -0.375, 0.897), "ff9037", 6780, 1.06)

    def layout(self):
        for name, color in (("blue", "152e57"), ("green", "114e59"), ("leather", "793119")):
            self.finish(name, color, 0.0, 1, "brown_leather", 0.26, tint_only=True)
        z = DECK
        for x, y, w, h, color in (
            (0.328, -0.503, 0.252, 0.329, "blue"),
            (0, -0.452, 0.374, 0.215, "leather"),
            (0, -0.615, 0.350, 0.10, "green"),
            (FIRE, -0.482, 0.110, 0.277, "iron"),
        ):
            self.box("shadow", (x, y, z - 0.0014), (w + 0.003, h + 0.003, 0.0028), 0.0012)
            self.box("gold", (x, y, z - 0.0012), (w - 0.002, h - 0.002, 0.0028), 0.0013)
            self.box(color, (x, y, z - 0.0008), (w - 0.006, h - 0.006, 0.0024), 0.001)
            for i in (-1, 1):
                for j in (-1, 1):
                    self.cyl(
                        "brass",
                        (x + i * (w / 2 - 0.008), y + j * (h / 2 - 0.008), z + 0.0005),
                        0.003,
                        0.0007,
                        n=8,
                    )
        for x, y in STOCK + CRAFT + OUT:
            for i in (-1, 1):
                for j in (-1, 1):
                    color = "brass" if y > -0.6 or x > 0.20 else "sea"
                    self.box(
                        color,
                        (x + i * 0.033, y + j * 0.044, z + 0.00046),
                        (0.024, 0.0013, 0.0002),
                    )
                    self.box(
                        color,
                        (x + i * 0.044, y + j * 0.034, z + 0.00046),
                        (0.0013, 0.020, 0.0002),
                    )
        for x in (FIRE - 0.045, FIRE + 0.045):
            self.box("edge", (x, -0.481, z + 0.0006), (0.009, 0.252, 0.0009), 0.0004)
        for y in (-0.365, -0.485, -0.509, -0.533):
            for sign in (-1, 1):
                self.beam(
                    "gold",
                    (FIRE + 0.020 * sign, y, z + 0.0006),
                    (FIRE, y - 0.011, z + 0.0006),
                    0.003,
                    0.0006,
                )

    def stock(self):
        self.finish("iron_bar", "d3d7db", 0.53, 0.88, "metal_plate", 0.17, tint_only=True)
        self.finish("lead_bar", "465fad", 0.52, 0.94, "metal_plate", 0.15, tint_only=True)
        self.finish("lazuli", "3f5491", 0.39, 0.45)
        self.finish("hematite", "513428", 0.30, 0.88, "rock_wall_02", 0.041, tint_only=True)
        self.finish("oxide", "773513", 0.20, 0.85, "rock_wall_02", 0.029, tint_only=True)
        self.finish("magnetite", "27252b", 0.43, 0.67, "dark_rock", 0.064, tint_only=True)
        self.finish("iron_flake", "9c8d84", 0.62, 0.61, "metal_plate", 0.032, tint_only=True)
        self.finish("quartz", "c09b68", 0.47, 0.61, "metal_plate", 0.018, tint_only=True)
        self.finish("grog", "dcc3af", 0.16, 0.8, "dark_rock", 0.095)
        self.finish("limonite", "ffe0be", 0.12, 0.80, "monastery_stone_floor", 0.074)
        for name in BARS:
            stock.ingot(self, name)
        for name in ORE:
            stock.charge(self, name)
        for name in WOOD:
            stock.bundle(self, name)
        stock.chest(self)
        stock.anvil(self)

    def smithy(self):
        self.box("stone", (0, 0, -0.05), (6, 6, 0.1))

        self.fire = furnace.furnace(self)
        furnace.tools(self)
        cavern.openings(self)
        cavern.hills(self)
        cavern.accessories(self)
        for i in (-1, 1):
            self.barrel(i * 0.906, -0.54, 0, h=0.65)
            self.lantern(i * 0.906, -0.54, 0.667)
            self.lantern(i * 0.548, -0.77, DECK)

    def animate(self, camera, sim, hud):
        power = self.fire.animate(camera, hud["clock"])
        camera.lights["forge"].set_intensity(10500 * power)
