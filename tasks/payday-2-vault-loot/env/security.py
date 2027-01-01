"""A public beat and camera sweep. Perception uses actual poses, never desired ones."""

from __future__ import annotations

from math import atan2, cos, dist, pi, radians, remainder, sin, tau

from env.rules import NUMBERS

SPEED = NUMBERS["guard_speed_m_s"][1]
PAUSE = NUMBERS["guard_pause_s"][1]
PERIOD = NUMBERS["cctv_period_s"][1]
EYE_Z, TARGET_Z = 1.626, 0.22
ACCEL_TIME = 0.28
PITCH = {"guard": radians(16), "cctv": radians(29)}


def beat(points):
    return sum(dist(p, q) / SPEED + ACCEL_TIME + PAUSE for p, q in zip(points, (*points[1:], points[0])))


def patrol(layout, t):
    """Trapezoidal speed with a smooth scan between successive straight segments."""
    points = layout["patrol"]
    period = layout["guard_period"]
    t = (t + layout["guard_phase"]) % period
    for i, p in enumerate(points):
        q, r = points[(i + 1) % len(points)], points[(i + 2) % len(points)]
        theta = atan2(q[1] - p[1], q[0] - p[0])
        move = dist(p, q) / SPEED + ACCEL_TIME
        if t < move:
            start = min(t, ACCEL_TIME) / ACCEL_TIME
            end = min(move - t, ACCEL_TIME) / ACCEL_TIME
            travel = SPEED * (t - ACCEL_TIME / 2 + ACCEL_TIME / 2 * ((1 - start) ** 2 - (1 - end) ** 2))
            return p[0] + travel * cos(theta), p[1] + travel * sin(theta), theta, SPEED * min(start, end)
        t -= move
        if t <= PAUSE:
            u = t / PAUSE
            change = remainder(atan2(r[1] - q[1], r[0] - q[0]) - theta, tau)
            return q[0], q[1], theta + change * u * u * (3 - 2 * u), 0.0
        t -= PAUSE
    return patrol(layout, -layout["guard_phase"])


def pan(layout, t):
    return -layout["mirror"] * pi / 2 + radians(69) * sin(tau * (t + layout["cctv_phase"]) / PERIOD)


def ray_hits(a, b, box):
    """Segment vs. a closed axis-aligned solid using slab intervals in world metres."""
    near, far = 0.0, 1.0
    for i in range(3):
        v = b[i] - a[i]
        if abs(v) < 1e-10:
            if not box[i] <= a[i] <= box[i + 3]:
                return False
            continue
        t0, t1 = (box[i] - a[i]) / v, (box[i + 3] - a[i]) / v
        if t0 > t1:
            t0, t1 = t1, t0
        near, far = max(t0, near), min(t1, far)
        if near > far:
            return False
    return True


def visible(which, eye, yaw, target, solids):
    """A circular 3-D cone and a ray to a point inside the Ridgeback chassis."""
    dx, dy, dz = target[0] - eye[0], target[1] - eye[1], TARGET_Z - eye[2]
    length = (dx * dx + dy * dy + dz * dz) ** 0.5
    if length > NUMBERS[which + "_sight_m"][1]:
        return False
    pitch = PITCH[which]
    fwd = (dx * cos(yaw) + dy * sin(yaw)) * cos(pitch) - dz * sin(pitch)
    if fwd < length * cos(radians(NUMBERS[which + "_half_angle_deg"][1])):
        return False
    point = (target[0], target[1], TARGET_Z)
    return not any(ray_hits(eye, point, box) for box in solids)


def viewpoints(layout, guard, camera_yaw, rise=0.0):
    """World-space optical centres used by both the detector and review map."""
    x, y, angle = guard[:3]
    eye = (x + 0.078 * cos(angle), y + 0.078 * sin(angle), EYE_Z + rise)
    x, y, z = layout["camera"]
    tilt = PITCH["cctv"]
    lens = (x + 0.155 * cos(tilt) * cos(camera_yaw), y + 0.155 * cos(tilt) * sin(camera_yaw), z - 0.155 * sin(tilt))
    return eye, lens


def observers(layout, xy, guard, camera_yaw, solids, rise=0.0):
    eye, lens = viewpoints(layout, guard, camera_yaw, rise)
    return (visible("guard", eye, guard[2], xy, solids), visible("cctv", lens, camera_yaw, xy, solids))
