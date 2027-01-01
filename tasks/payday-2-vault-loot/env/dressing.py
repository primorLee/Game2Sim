"""Visual stock with explicit world-space bounds. No PhysX or detector imports.

The dimensions describe the final bounding box after turning, in metres.
A placement is anchored at the centre of its bottom face. The same list is
used to draw the meshes, test both mirrors and audit recorded sight lines.
"""

from dataclasses import dataclass

from env.fixtures import DECK_Z, TABLE_Z
from env.layout import bounds

DOCK_RACK = 2.54
VAULT_RACK = 1.92


@dataclass(frozen=True)
class Prop:
    support: str
    name: str
    at: tuple
    size: tuple
    turn: float
    only: str = ""

    @property
    def box(self):
        x, y, z = self.at
        w, d, h = self.size
        return bounds(x, y, w, d, z + h, z)


def stock(layout):
    """Keep the protected routes free, even when a table or the van shifts."""
    m = layout["mirror"]
    props = []

    def put(support, name, x, y, z, size, angle=0, only=""):
        # The scan helper turns a model's front to +Y. Most stock faces the aisle, -Y.
        turn = (angle + (180 if m > 0 else 0)) % 360
        props.append(Prop(support, name, (x, m * y, z), size, turn, only))

    # The public side retains the microphones, card readers and transaction slots.
    # The ledgers and personal items sit on the staff side of the glass.
    def desk(i, name, dx, size, angle=0, only="", z=1.025, y=3.119):
        x = 7.45 + m * ((i - 1.5) * 1.39 + dx)
        put("teller", name, x, y, z, size, angle, only)

    desk(0, "potted_plant_01", -0.47, (0.324, 0.350, 0.740))
    desk(0, "binder_notebook", 0.451, (0.339, 0.201, 0.020), 5, "binder_notebook")
    desk(0, "stationery_supplies", 0.549, (0.036, 0.126, 0.012), 78, "stationery_supplies_pen_fancy", 1.045)
    desk(1, "office_notepads", -0.428, (0.223, 0.307, 0.037), 3, "office_notepads_a4_stack")
    desk(1, "stationery_supplies", 0.325, (0.093, 0.093, 0.091), 0, "stationery_supplies_pencilcup")
    desk(1, "stationery_supplies", 0.501, (0.157, 0.024, 0.011), -6, "stationery_supplies_pen_red")
    desk(
        1, "stationery_supplies", 0.501, (0.181, 0.023, 0.009), -4, "stationery_supplies_pencil_new_b", y=3.151
    )
    desk(2, "clipboard", -0.449, (0.254, 0.345, 0.042), -6)
    desk(2, "tea_set_01", 0.326, (0.150, 0.150, 0.014), 0, "tea_set_01_saucer_circular_03")
    desk(2, "tea_set_01", 0.326, (0.105, 0.128, 0.072), -4, "tea_set_01_cup_small_01", 1.031)
    desk(2, "office_notepads", 0.508, (0.086, 0.089, 0.026), 9, "office_notepads_sticky_stack")
    desk(3, "potted_plant_04", -0.43, (0.211, 0.230, 0.331))
    desk(3, "potted_plant_02", 0.458, (0.365, 0.346, 0.443))
    put("teller", "wall_clock", 7.45, 2.623, 2.293, (0.421, 0.066, 0.421))

    # High fittings either side of the portal. Their lower edges are above the
    # mast and the guard's eyes, away from the downward rays of the dome camera.
    for side in (-1, 1):
        put(
            "jamb",
            "industrial_wall_lamp",
            11.221,
            m * layout["door_y"] + side * 1.391,
            2.137,
            (0.158, 0.308, 0.485),
            -90 * m,
        )
    put("jamb", "fire_alarm", 11.278, m * layout["pivot"][1], 1.795, (0.044, 0.158, 0.228), -90 * m)

    # Rear strip of each table. The nearest prop starts over 60 mm beyond
    # the far edge of a bag. None is on the carry side or between two bags.
    x, y = layout["tables"][0]
    put(
        "table",
        "binder_notebook",
        x + 0.354,
        m * y - 0.481,
        TABLE_Z,
        (0.167, 0.207, 0.027),
        7,
        "binder_notebook_closed",
    )
    put(
        "table",
        "office_notepads",
        x + 0.352,
        m * y - 0.052,
        TABLE_Z,
        (0.181, 0.252, 0.038),
        -4,
        "office_notepads_yellow_pad",
    )
    put("table", "ammo_box", x + 0.339, m * y + 0.511, TABLE_Z, (0.110, 0.289, 0.202), 3)
    x, y = layout["tables"][1]
    put("table", "clipboard", x + 0.356, m * y + 0.026, TABLE_Z, (0.196, 0.284, 0.036))
    put("table", "ammo_box", x + 0.339, m * y + 0.522, TABLE_Z, (0.112, 0.298, 0.203), -5)

    # Stock fits between the legs, inside the footprint of each steel stand.
    for i, (x, y) in enumerate(layout["tables"]):
        put(
            "shelf",
            "plastic_crate_02" if i else "wooden_crate_01",
            x + 0.139,
            m * y + i * 0.275,
            0.185,
            (0.401, 0.517, 0.252) if i else (0.397, 0.796, 0.341),
            90,
        )

    # Numbered custody rack. Leave the entire floor and deposit drawers clear.
    for i, x in enumerate((12.61, 13.21)):
        put(
            "archive",
            "vintage_suitcase",
            x,
            3.344,
            VAULT_RACK,
            (0.55, 0.189, 0.449),
            3 - 5 * i,
            f"vintage_suitcase_0{i + 1}_",
        )
    put("archive", "wooden_crate_01", 13.914, 3.348, VAULT_RACK, (0.735, 0.375, 0.312))
    put("archive", "metal_toolbox", 14.611, 3.341, VAULT_RACK, (0.463, 0.326, 0.35), -6)
    for x in (12.103, 15.055):
        put("archive", "industrial_wall_lamp", x, 3.655, 1.827, (0.265, 0.139, 0.418))

    # Stock is either outside the west limit (the dock apron), above head
    # height behind the bay return or deep in the van, beyond all five slots.
    for x in (0.526, 3.518):
        put("dock", "security_light", x, 3.507, 2.688, (0.302, 0.391, 0.504))
    put("dock", "power_box_01", 0.657, 3.543, 1.872, (0.524, 0.412, 0.576))
    put(
        "dock",
        "flood_lights",
        1.487,
        3.228,
        DOCK_RACK,
        (0.639, 0.307, 0.374),
        6,
        "flood_lights_floor_double_a_",
    )
    put("dock", "plastic_crate_02", 2.156, 3.319, DOCK_RACK, (0.515, 0.413, 0.258))
    put("dock", "cardboard_box_01", 2.694, 3.303, DOCK_RACK, (0.402, 0.511, 0.354), 4)
    put("dock", "cardboard_box_01", 3.117, 3.289, DOCK_RACK, (0.352, 0.455, 0.311), -2)
    for i in range(3):
        put("apron", "barrel_03", -0.676 - 0.724 * i, 0.248, 0.004, (0.638, 0.638, 0.932), 47 * i)
    for i in range(2):
        put("apron", "wooden_crate_01", -0.779, 1.075, 0.004 + i * 0.395, (0.951, 0.469, 0.395), 4 * i)
        put(
            "apron",
            "industrial_pastic_container",
            -0.63,
            1.723 + 0.731 * i,
            0.004,
            (0.478, 0.646, 0.431),
            -4 + 9 * i,
        )
    for i in range(3):
        put("apron", "cardboard_box_01", -0.543, 3.117, 0.004 + i * 0.403, (0.460, 0.591, 0.403), -7 + 6 * i)

    # Loading apron in front of the glass facade, beyond the floor collider.
    put("apron", "wooden_crate_01", 3.018, -4.544, 0.002, (0.862, 0.456, 0.358), -6)
    put("apron", "cardboard_box_01", 3.013, -4.536, 0.360, (0.435, 0.348, 0.301), 87)
    put("apron", "barrel_03", 3.773, -4.386, 0.002, (0.563, 0.561, 0.834), 128)
    put("apron", "plastic_crate_03", 4.308, -4.315, 0.002, (0.454, 0.301, 0.264), 8)
    for i, x in enumerate((9.122, 9.986, 10.864)):
        put(
            "apron",
            "potted_plant_01" if i == 1 else "potted_plant_02",
            x,
            -4.356,
            0.002,
            (0.592, 0.632, 1.351) if i == 1 else (0.766, 0.721, 0.911),
            37 * i,
        )

    v = m * layout["van_y"]
    for i in range(2):
        put(
            "van",
            "plastic_crate_03",
            -0.628,
            v - 0.503,
            DECK_Z + 0.001 + i * 0.30,
            (0.311, 0.541, 0.30),
            90 * m,
        )
        put(
            "van",
            "cardboard_box_01",
            -0.875,
            v + 0.402,
            DECK_Z + 0.001 + i * 0.42,
            (0.486, 0.626, 0.42),
            -2 * i,
        )
    put("van", "industrial_pastic_container", -0.187, v + 0.376, DECK_Z + 0.001, (0.518, 0.693, 0.46))
    put("van", "metal_toolbox", -0.151, v - 0.402, DECK_Z + 0.001, (0.310, 0.445, 0.341), 90 * m)
    return props


def meshes(prop):
    """Select one variant from a glTF collection before fitting its final bounds."""
    from env.stuff import known, scan

    parts = known()["models"][prop.name]["parts"]
    only = None
    if prop.only:
        only = (prop.only,) if prop.only in parts else tuple(k for k in parts if k.startswith(prop.only))
        if not only:
            raise KeyError(prop.only)
    return scan(prop.name, prop.size, turn=prop.turn, only=only, back=False)


def dressing(layout):
    from env.materials import BRASS, DARK, INK, LED, PAPER, SATIN, YELLOW, Parts
    from math import pi

    p = Parts()
    m = layout["mirror"]
    for left, right, y, z, label in (
        (1.08, 3.369, 3.317, DOCK_RACK, "F R E I G H T    /    0 1"),
        (12.257, 14.936, 3.346, VAULT_RACK, "S E C U R E    C U S T O D Y"),
    ):
        x, half = (left + right) * 0.5, (right - left) * 0.5
        p.box(SATIN, (x, y * m, z - 0.02), (half, 0.30, 0.02), 0.008)
        p.box(DARK, (x, (y - 0.30) * m, z - 0.033), (half, 0.014, 0.047), 0.006)
        p.label(label, (x, (y - 0.315) * m, z - 0.031), 0.043, PAPER, 0 if m == 1 else pi)
        p.box(LED, (x, (y - 0.266) * m, z - 0.046), (half - 0.065, 0.014, 0.005))
        for side in (-1, 1):
            a = x + side * (half - 0.072)
            p.box(SATIN, (a, 3.659 * m, z + 0.19), (0.034, 0.068, 0.338), 0.007)
            p.line(DARK, [(a, 3.635 * m, z + 0.446), (a, (y - 0.222) * m, z)], 0.014)
            p.box(YELLOW, (a, (y - 0.315) * m, z - 0.033), (0.065, 0.002, 0.027))
    for prop in stock(layout):
        p.put(meshes(prop), prop.at)
        if prop.only == "stationery_supplies_pencilcup":
            x, y, z = prop.at
            for i in range(5):
                p.line(
                    (BRASS, INK, DARK)[i % 3],
                    [(x, y, z + 0.02), (x + (i - 2) * 0.021, y + (i % 2) * 0.027, z + 0.166 + 0.007 * i)],
                    0.005,
                )
    return p.done()
