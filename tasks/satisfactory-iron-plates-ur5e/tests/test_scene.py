import unittest

from env.assets import PANDA, UR
from env.geometry import BUTTONS, PORT, layout
from env.rules import Game

try:
    import numpy as np
    from pxr import Sdf, Usd, UsdGeom, UsdPhysics

    from env.motion import HOME, measured
except ImportError:
    Usd = None


@unittest.skipUnless(
    Usd and PANDA.is_file() and UR.is_file(),
    "Requires usd-core, SciPy and the downloaded Panda asset",
)
class StageTests(unittest.TestCase):
    def test_scene(self):
        from env.stage import KEYS, LINKS, ORES, VIEWS, build

        stage = Usd.Stage.CreateInMemory()
        drives = build(stage, 1, Game(difficulty="dispatch", seed=1))
        self.assertEqual(len(drives), 8)
        self.assertEqual(len(ORES), 6)
        loader = (
            getattr(UsdPhysics, "UsdPhysicsLoadStageFromPrimRange", None)
            or UsdPhysics.LoadUsdPhysicsFromRange
        )
        parsed = loader(stage, [Sdf.Path("/")])
        for _, descs in parsed.values():
            self.assertTrue(all(item.isValid for item in descs))
        self.assertEqual(
            len(parsed[UsdPhysics.ObjectType.RigidBody][0]), len(LINKS) + 10
        )
        paths, shapes = parsed[UsdPhysics.ObjectType.MeshShape]
        fingers = [
            list(map(str, d.materials))
            for path, d in zip(paths, shapes)
            if "finger" in str(path)
        ]
        self.assertEqual(fingers, [["/World/RubberContact"]] * 2)
        poses = []
        for path in LINKS + ORES + list(KEYS.values()):
            body = stage.GetPrimAtPath(path)
            self.assertTrue(body.HasAPI(UsdPhysics.RigidBodyAPI))
            poses.append(
                [
                    *body.GetAttribute("xformOp:translate").Get(),
                    *body.GetAttribute("xformOp:orient").Get().GetImaginary(),
                ]
            )
        for i, path in enumerate(LINKS):
            poses[i].insert(
                3,
                stage.GetPrimAtPath(path)
                .GetAttribute("xformOp:orient")
                .Get()
                .GetReal(),
            )
        np.testing.assert_allclose(
            measured(poses[: len(LINKS)]), np.r_[HOME, 0.04, 0.04], atol=1e-6
        )
        for path in ORES:
            mesh = stage.GetPrimAtPath(path + "/Contact")
            self.assertEqual(
                UsdPhysics.MeshCollisionAPI(mesh).GetApproximationAttr().Get(),
                "convexHull",
            )
            points = np.array(UsdGeom.Mesh(mesh).GetPointsAttr().Get())
            width, grip, height = np.ptp(points, axis=0)
            self.assertTrue(0.04 < width <= 0.048001)
            self.assertTrue(0.04 < height <= 0.050001)
            self.assertAlmostEqual(float(grip), 0.042, places=5)
            self.assertAlmostEqual(float(points[:, 2].min()), -0.025, places=5)
            self.assertLessEqual(len(points), 124)
            self.assertLessEqual(
                len(UsdGeom.Mesh(mesh).GetFaceVertexCountsAttr().Get()), 244
            )
            from scipy.spatial import ConvexHull

            from env.ore import specimen

            hull = ConvexHull(points)
            visual = specimen(ORES.index(path))[0]
            self.assertGreater(hull.volume / ConvexHull(visual).volume, 0.995)
            distance = (
                np.einsum("ij,kj->ik", visual, hull.equations[:, :3])
                + hull.equations[:, 3]
            )
            self.assertLess(float(distance.max()), 0.00035)
            self.assertTrue(np.isfinite(points).all())
            for y in (-0.021, 0.021):
                self.assertGreater(np.count_nonzero(np.isclose(points[:, 1], y)), 2)
        for view in VIEWS:
            self.assertTrue(UsdGeom.Camera.Get(stage, "/World/" + view))
        self.assertTrue(UsdGeom.Camera.Get(stage, LINKS[-3] + "/wrist"))

    def test_finished_plates_in_frame(self):
        from env.panel import PANEL
        from env.stage import build

        stage = Usd.Stage.CreateInMemory()
        game = Game()
        game.plates = 4
        build(stage, 0, game)
        camera = UsdGeom.Camera.Get(stage, "/World/output").GetCamera(0)
        cache = UsdGeom.XformCache()
        aperture = np.array([camera.horizontalAperture, camera.verticalAperture])
        for i in range(4):
            plate = stage.GetPrimAtPath(f"{PANEL}/PLATES{i}")
            meshes = [p for p in plate.GetChildren() if p.IsA(UsdGeom.Mesh)]
            self.assertTrue(meshes)
            for mesh in meshes:
                matrix = (
                    cache.GetLocalToWorldTransform(mesh) * camera.transform.GetInverse()
                )
                xyz = np.asarray(UsdGeom.Mesh(mesh).GetPointsAttr().Get())
                points = np.c_[xyz, np.ones(len(xyz))] @ np.asarray(matrix)
                self.assertTrue((points[:, 2] < 0).all())
                uv = points[:, :2] * camera.focalLength / aperture / -points[:, 2:3]
                self.assertLess(np.abs(uv).max(), 0.45)

    def test_workspace(self):
        from env.motion import DT, SPEED, segment, tool

        q = HOME
        for xy in [*layout(0), PORT, *BUTTONS.values()]:
            for z in [0.15, 0.024, 0.15]:
                target = (*xy, z)
                motion = segment(q, target, 0.75)
                self.assertTrue(
                    np.all(
                        np.abs(np.diff(np.vstack([q, motion]), axis=0)) <= SPEED * DT
                    )
                )
                q = motion[-1]
                np.testing.assert_allclose(tool(q)[0], target, atol=0.00035)
