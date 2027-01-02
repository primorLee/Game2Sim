"""Radial intersections of contact tetrahedra dilated by the flex radius."""

from collections import Counter
from itertools import combinations

import numpy as np

from .cuts import RADIUS, elements
from .pipeline.mesh import unit


def shell():
    counts = Counter(tuple(sorted(face)) for tet in elements() for face in combinations(tet, 3))
    return np.array([f for f, k in counts.items() if k == 1])


def triangles(tri, dirs, r=0):
    # A sample lies inside the angular wedge of the three directed triangle edges.
    a, b, c = tri.transpose(1, 0, 2)
    n = unit(np.cross(b - a, c - a))
    inward = np.sum(a * n, axis=1) < 0
    n[inward] *= -1
    b, c = np.where(inward[:, None], c, b), np.where(inward[:, None], b, c)
    a, b, c = a + n * r, b + n * r, c + n * r
    height = np.sum(a * n, axis=1)
    planes = [np.cross(a, b), np.cross(b, c), np.cross(c, a)]
    output = []
    for j in range(0, len(dirs), 96):
        d = dirs[j : j + 96].T
        ok = (planes[0] @ d >= -1e-15) & (planes[1] @ d >= -1e-15) & (planes[2] @ d >= -1e-15)
        i, k = np.nonzero(ok)
        t = height[i] / np.maximum(1e-10, (n[i] * d.T[k]).sum(axis=1))
        result = np.zeros(d.shape[1])
        np.maximum.at(result, k, t)
        output.append(result)
    return np.concatenate(output)


def rounded(vertices, dirs):
    faces = shell()
    r = RADIUS
    flat = triangles(vertices[faces], dirs, r)
    edges = {tuple(sorted(e)) for f in faces for e in combinations(f, 2)}
    a, b = vertices[np.array(sorted(edges))].transpose(1, 0, 2)
    axis = unit(b - a)
    parallel = (a * axis).sum(axis=1)
    offset = a - parallel[:, None] * axis
    cosine = dirs @ axis.T
    aa = 1 - cosine * cosine
    bb = dirs @ offset.T
    cc = (offset * offset).sum(axis=1) - r * r
    disc = bb * bb - aa * cc
    d = (bb + np.sqrt(np.maximum(0, disc))) / np.maximum(1e-15, aa)
    k = d * cosine - parallel
    edge = np.where(
        (aa > 1e-13) & (disc >= 0) & (k >= 0) & (k <= np.linalg.norm(b - a, axis=1)), d, 0
    ).max(axis=1)
    dot = dirs @ vertices.T
    delta = dot * dot - (vertices * vertices).sum(axis=1) + r * r
    corner = np.where(delta >= 0, dot + np.sqrt(np.maximum(delta, 0)), 0).max(axis=1)
    return np.maximum(flat, np.maximum(edge, corner))
