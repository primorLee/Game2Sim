# Adapted from Game2Sim repo-arctic-station (Apache-2.0).
"""Colours, how they shine, and the photographs that lie on things (see env.stuff)."""

from __future__ import annotations

from typing import NamedTuple


class Paint(NamedTuple):
    """A colour as it should look on a screen, each part 0 to 1, and what the surface is like.

    With `stuff` it is a photographed surface. The colour then says what the photograph shall come to
    on average, so that things have about the same colour where the photographs are missing."""

    red: float
    green: float
    blue: float
    rough: float = 0.6
    metal: float = 0.0
    glow: float = 0.0  # how much light it gives off itself
    clear: float = 0.0  # 1 is invisible
    stuff: str = ""  # which photographs, by their name in env.stuff
    wide: float = 0.0  # metres that they cover once; 0 is their true size
    lay: str = ""  # how they lie on a thing: "upright", "grain", "fit", or "own", see env.stuff.drawn
    bump: float = 1.0  # how strong the small dents and grains are
    ior: float = 1.50  # refractive index for OmniGlass
    coat: float = 0.0  # varnish or glaze over it, 0 to 1


def paint(code: str, **more: float) -> Paint:
    """From a colour code like "c8a04b"."""
    return Paint(*(int(code[i : i + 2], 16) / 255 for i in (0, 2, 4)), **more)
