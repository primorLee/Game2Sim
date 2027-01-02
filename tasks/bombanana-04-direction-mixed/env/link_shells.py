"""Fit convex contact pieces to the visual meshes of rigid robot links."""

import json
from functools import lru_cache
from xml.etree import ElementTree as ET


@lru_cache
def _parts(folder):
    return json.loads((folder / "shells.json").read_text())


def install(robot, folder, role):
    """Replace coarse contacts in the loader, keeping the source visuals and inertias.

    Coordinates are in metres relative to each assembly's rigid parent.
    Some assemblies include several welded parts. Contact pieces inherit
    their parent's motion and add no mass or new degrees of freedom.
    """
    prefix = role + "_"
    bit = {"A": "2", "B": "4", "C": "8"}[role]
    asset = robot.find("asset")
    bodies = {b.get("name"): b for b in robot.iter("body")}
    geoms = {g.get("name"): (b, g) for b in bodies.values() for g in b.findall("geom")}
    for link, spec in _parts(folder).items():
        body = bodies[prefix + link]
        if "tread" in spec:
            # A continuous cylindrical tread keeps rolling contact smooth.
            # The separately meshed sidewall leaves the spoke recess open.
            _, tread = geoms[prefix + spec["tread"]]
            tread.set("size", ".0508 .00575")
            tread.set("pos", "0 0 " + spec["z"])
        for name in spec["visual"]:
            _, geom = geoms[prefix + name]
            geom.set("contype", "0")
            geom.set("conaffinity", "0")
        for name in spec["replace"]:
            owner, geom = geoms[prefix + name]
            owner.remove(geom)
        for i, vertices in enumerate(spec["pieces"]):
            key = f"{prefix}{link}_shell_{i}"
            if i in spec.get("rubber", ()):
                key = f"{prefix}tip_{link}_{i}"
            ET.SubElement(asset, "mesh", name=key, inertia="shell", vertex=vertices)
            piece = ET.SubElement(
                body,
                "geom",
                name=key,
                type="mesh",
                mesh=key,
                group="3",
                rgba="0 0 0 0",
                mass="0",
                contype=bit,
                conaffinity="15",
            )
            if i in spec.get("rubber", ()):
                piece.set("friction", ".85 .002 .0001")
