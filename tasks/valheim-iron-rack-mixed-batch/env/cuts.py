"""A free volumetric cut. The contact mesh and its fine skin share a deformation field."""

import xml.etree.ElementTree as ET
from itertools import permutations, product

import numpy as np

RADIUS = 0.00275
SIZES = {"B": (0.052, 0.062, 0.048), "L": (0.056, 0.070, 0.050)}
MASSES = {"B": 0.128, "L": 0.154}
SIGNS = np.array(list(product((-1, 1), repeat=3)))
CORNERS = tuple(9 * x + 3 * y + z for x, y, z in product((0, 2), repeat=3))


def elements():
    tets = []
    for cell in product((0, 1), repeat=3):
        origin = sum(a * b for a, b in zip(cell, (9, 3, 1)))
        for order in permutations((0, 1, 2)):
            i, j, k = order
            steps = (9, 3, 1)
            a = origin + steps[i]
            b = a + steps[j]
            if (i - j) * (j - k) * (k - i) < 0:
                a, b = b, a
            tets.append((origin, a, b, origin + 13))
    return tets


def vec(x):
    return " ".join(f"{v:.8g}" for v in np.asarray(x).ravel())


# The two longitudinal ends narrow independently. The cut face can be
# oblique. The shoulders round over at the crown, away from the fingers.
# Order: back taper, front taper, diagonal, crown, shoulder, lean.
PROFILES = {
    "B1": (0.41, 0.16, 0.083, 0.198, 0.154, -0.028),
    "B2": (0.23, 0.39, -0.126, 0.172, 0.183, 0.052),
    "L1": (0.11, 0.28, 0.155, 0.124, 0.185, -0.052),
    "L2": (0.36, 0.14, -0.151, 0.134, 0.154, 0.043),
    "L3": (0.17, 0.19, 0.052, 0.094, 0.117, -0.056),
}


def form(name):
    points = np.asarray(list(product((-1.0, 0.0, 1.0), repeat=3)))
    x, y, z = points.T
    back, front, diagonal, crown, edge, lean = PROFILES[name]
    taper = np.where(y < 0, back, front)
    top, bottom = np.maximum(z, 0), np.maximum(-z, 0)
    rest = points.copy()
    rest[:, 0] *= 1 - taper * y**2 - edge * top - 0.062 * bottom
    rest[:, 1] *= 1 - (0.091 + abs(diagonal)) * x**2 - (0.5 * edge * top + 0.05 * bottom)
    rest[:, 1] += diagonal * x * y**2
    rest[:, 2] *= 1 - (0.068 * bottom + crown * top) * (x**2 + y**2)
    rest[:, 2] += lean * top * (x + 0.65 * y)
    return rest * (np.array(SIZES[name[0]]) / 2 - RADIUS)


def flex(world, name, xyz, *, young=23000):
    f = ET.SubElement(
        world,
        "flexcomp",
        name=name,
        type="direct",
        dim="3",
        dof="trilinear",
        radius=str(RADIUS),
        pos=vec(xyz),
        mass=str(MASSES[name[0]]),
        point=vec(form(name)),
        element=vec(elements()),
    )
    ET.SubElement(f, "elasticity", young=str(young), poisson="0.29", damping=".001")
    ET.SubElement(
        f,
        "contact",
        selfcollide="none",
        condim="4",
        friction="1.35 .003 .0005",
        solref=".007 1",
        solimp=".94 .99 .002",
    )
    return f


def configure(b):
    b.xml.find("option").attrib.update(
        integrator="discrete", solver="Newton", noslip_iterations="0"
    )
    if b.key == "stretch":
        b.xml.find(".//default[@class='rubber']/geom").attrib.update(
            condim="4", friction="1.45 .003 .0005", solref=".006 1", solimp=".95 .99 .001"
        )
