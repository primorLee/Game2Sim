"""Dimensions shared by the contact models, render meshes and action primitives."""

from math import cos, pi, sin

BAGS = tuple(f"bag_{i}" for i in range(1, 6))
TABLE_Z = 0.65
DECK_Z = 0.60
LENGTH, WIDTH, HEIGHT = 0.38, 0.248, 0.160
GRIP_Z, GRIP_WIDTH = 0.210, 0.054
PIVOT_Z, LEVER_R = 0.692, 0.161
LEVER_START = -pi / 4
LEVER_STOP = 50.0
PIN_X = 0.103


def handle(pivot, angle=LEVER_START):
    x, y, z = pivot
    return x - PIN_X, y - LEVER_R * sin(angle), z + LEVER_R * cos(angle)
