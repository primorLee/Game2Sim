"""What somebody who watches the two films can see. Draws nothing: it works out where the camera sees the things of the recorded rounds of seed 113.

At every stop, and every quarter of a second from the start of the cars on, the engine and the numbers on all three cars have to be in the picture, under no box
that is painted over it, and with nothing in front of them. While the robot builds, this holds for the board, the tray, and the hand. Needs MuJoCo, the robot, and the recordings.
"""

import math
import unittest
from pathlib import Path

from env import layout as lay

try:
    import mujoco
    import numpy as np

    import film as video
    from env import arms, scene
    from env.recording import load

    HERE = Path(__file__).resolve().parent.parent
    ROUNDS = {plan: next((path for path in (HERE / "results" / "rounds" / f"{plan}-113.npz", HERE / "recordings" / f"{plan}-113.npz") if path.is_file()), None) for plan in ("win", "lose", "swap_cars")}
    READY = arms.downloaded(arms.this_robot()) and ROUNDS["win"] and ROUNDS["lose"]
except ImportError:
    READY = False

LEGIBLE = 16  # pixels, the root of the area of a number plate. A digit fills it nearly


def corners(middle, half, turned=None):
    at = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * half
    return np.add(middle, at if turned is None else at @ np.reshape(turned, (3, 3)).T)


@unittest.skipUnless(READY, "needs MuJoCo, the robot, and recordings of seed 113")
class Sight(unittest.TestCase):
    def setUp(self):
        self.plan = lay.layout_of(113)
        self.model = scene.build(self.plan).compile()
        self.data = mujoco.MjData(self.model)
        self.assertEqual(self.model.vis.global_.fovy, video.FIELD)
        box = lambda a, b, c, d, low, high: corners(((a + b) / 2, (c + d) / 2, (low + high) / 2), ((b - a) / 2, (d - c) / 2, (high - low) / 2))
        self.board, self.tray = box(*scene.BOARD, 0, lay.TOP + 0.02), box(*scene.TRAY, 0, lay.TOP + 0.02)
        engine = self.model.geom("engine").id
        self.engine = corners(self.model.geom_pos[engine], self.model.geom_size[engine])
        drive = arms.Drive(arms.this_robot(), self.model)
        self.hand = [g for g in range(self.model.ngeom) if self.model.geom_bodyid[g] in {drive.wrist, *drive.fingers}]

    def film(self, plan):
        film = load(ROUNDS[plan])
        cars = np.stack([film["qpos"][:, at : at + 3] for at in (self.model.joint(f"car {k}").qposadr[0] for k in range(1, lay.CARS + 1))], 1)
        return film, video.eyes_of(film, cars, lay.cell_at(0, self.plan["exit_row"])[0]), video.stops_of(film, self.plan)

    def free(self, eye, places, lines, what):
        """All of these places are in the picture, and no box covers even a part of them. Returns them in pixels."""
        seen = video.on_screen(eye, places)
        (left, top), (right, bottom) = seen.min(0), seen.max(0)
        self.assertTrue(0 < left and right < video.WIDE and 0 < top and bottom < video.HIGH, f"{what} is not all in the picture: {left:.0f}, {top:.0f} to {right:.0f}, {bottom:.0f}")
        for box in video.boxes(lines):
            self.assertFalse(left < box[2] and box[0] < right and top < box[3] and box[1] < bottom, f"a box lies over {what}: {box} and {left:.0f}, {top:.0f} to {right:.0f}, {bottom:.0f}")
        return seen

    def open(self, place, points, own, what):
        """Nothing stands between the eye and these points. `own` is the body that they belong to."""
        hit = np.zeros(1, np.int32)
        for point in points:
            way = point - place
            far = mujoco.mj_ray(self.model, self.data, place, way, None, 1, own, hit, None)
            self.assertFalse(0 <= far < 0.999, f"{self.model.geom(hit[0]).name or 'the robot'} stands before {what}")

    def look(self, film, eyes, second, lines, smallest):
        """Checks one moment."""
        row = video.row_at(film, second)
        self.data.qpos[:] = film["qpos"][row]
        mujoco.mj_kinematics(self.model, self.data)
        eye, when = eyes[row], f"{film['about']['plan']}, second {second:.2f}"
        place, _ = video.looks(eye)
        cars_run = second >= self.go - video.AHEAD_S - 1e-6
        self.free(eye, self.engine, lines, f"the engine, {when}")
        for k in range(1, lay.CARS + 1):
            body = self.data.body(f"car {k}")
            plate = body.xpos + np.array([(x, y, lay.CAR[2] + 0.0003) for x, y in ((-0.0095, -0.0095), (0.0095, -0.0095), (0.0095, 0.0095), (-0.0095, 0.0095))]) @ body.xmat.reshape(3, 3).T
            self.free(eye, corners(body.xpos, lay.CAR, body.xmat), lines, f"car {k}, {when}")
            (x0, y0), (x1, y1), (x2, y2), (x3, y3) = self.free(eye, plate, lines, f"number {k}, {when}")
            if cars_run:
                smallest.append(math.sqrt(abs((x2 - x0) * (y3 - y1) - (x3 - x1) * (y2 - y0)) / 2))
                self.assertGreater(smallest[-1], LEGIBLE, f"number {k} is too small, {when}")
                self.open(place, [plate.mean(0), *(0.9 * plate + 0.1 * plate.mean(0))], body.id, f"number {k}, {when}")
        if cars_run:
            self.open(place, [self.engine.mean(0) + (0, y, scene.ENGINE[2] + 0.001) for y in (-0.03, 0.0, 0.03)], -1, f"the engine, {when}")
        elif second < self.go - video.AHEAD_S - video.NEARER_S:  # then the eye comes nearer, and the tray does not matter any more
            self.free(eye, self.tray, lines, f"the tray, {when}")
            self.free(eye, self.board, lines, f"the board, {when}")
        for g in self.hand:
            box = self.model.geom_aabb[g]
            points = self.data.geom_xpos[g] + corners(box[:3], box[3:]) @ self.data.geom_xmat[g].reshape(3, 3).T
            self.assertLess(video.on_screen(eye, points)[:, 0].max(), video.SIDE, f"the hand is behind the boxes, {when}")  # high up, it may leave the picture above

    def test_what_decides_the_round_is_in_sight(self):
        for plan in ("win", "lose"):
            film, eyes, stops = self.film(plan)
            self.go, last, smallest = next(e["t"] for e in film["events"] if e["event"] == "dispatched"), float(film["t"][-1]), []
            for second, lines, *_ in stops:
                self.look(film, eyes, second, lines, smallest)
            for second in np.append(np.arange(0.0, last, 0.25), last):  # whatever box could stand there, with the longest text of this round
                self.look(film, eyes, float(second), stops[0][1], smallest)
            print(f"{plan}: {len(smallest) // 3} moments with running cars, the smallest number is {min(smallest):.0f} pixels wide, the smallest at the end {min(smallest[-3:]):.0f}")

    def test_the_numbers_are_in_sight_before_a_hand_touches_a_car(self):
        """The shortcut stops before the touch. Then nothing stands before the three roofs, and the tags beside them lie in the picture, on no car and under no box."""
        if not ROUNDS["swap_cars"]:
            self.skipTest("the shortcut was not recorded here")
        film, eyes, stops = self.film("swap_cars")
        self.go = math.inf
        self.assertEqual(len(stops), 3)
        for second, lines, *_ in stops[:2]:
            row = video.row_at(film, second)
            self.look(film, eyes, second, lines, [])
            place, _ = video.looks(eyes[row])
            cars = {k: self.data.body(f"car {k}") for k in range(1, lay.CARS + 1)}
            seen = {k: video.on_screen(eyes[row], corners(car.xpos, lay.CAR, car.xmat)) for k, car in cars.items()}
            for k, car in cars.items():
                roof = car.xpos + (0, 0, lay.CAR[2])
                self.open(place, [roof], car.id, f"number {k}")
                x, y = video.on_screen(eyes[row], [roof])[0] + (video.TAG[0], 0)
                tag = x - video.TAG[1], y - video.TAG[1], x + video.TAG[1], y + video.TAG[1]
                for other in [*video.boxes(lines), *((*box.min(0), *box.max(0)) for box in seen.values())]:
                    self.assertFalse(tag[0] < other[2] and other[0] < tag[2] and tag[1] < other[3] and other[1] < tag[3], f"the tag of car {k}, second {second:.1f}: {tag}, {other}")

    def test_the_eye_moves_gently(self):
        for plan in ("win", "lose"):
            film, eyes, _ = self.film(plan)
            speed = np.linalg.norm(np.diff(eyes[:, :3], axis=0), axis=1) / np.maximum(np.diff(film["t"]), 0.02)
            turning = np.abs(np.diff(eyes[:, 3:], axis=0)).max(1) / np.maximum(np.diff(film["t"]), 0.02)
            self.assertLess(speed.max(), 0.35, "m/s")
            self.assertLess(turning.max(), 12.0, "degrees/s")


if __name__ == "__main__":
    unittest.main()
