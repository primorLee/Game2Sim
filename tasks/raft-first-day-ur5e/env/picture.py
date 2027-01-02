"""Takes pictures of a trial with the Filament renderer of MuJoCo. Playing a trial does not need it.

The raft, the things on it, and the robot come from the model. The sea, the sky, the light of the day, the shark,
and the water in the cup are not in the model: they are worked out here for each picture, see env/sea.py.
"""

import math

import mujoco
import numpy as np
from mujoco import mjrf
from mujoco.rendering.filament.model_scene import ModelScene
from mujoco.rendering.filament.renderer import Renderer, View

from env import things
from env.look import painted
from env.scene import BARREL_R, BASIN_Z, CUP_H, CUP_R, SEA, TILE, TILES, at, turned
from env.sea import NEAR, PATCH, Sky, Waves, around, middle, upright
from env.surfaces import noise, ramp

SUN, AIR = 105000, 31000  # how strong the sun and the sky are
SPOT = 1024  # pixels, the picture of the water around the raft
WATER = np.array([0.008, 0.098, 0.128], np.float32)  # the color of the sea from above
DRIFT = {"plank": (3.9, 2.0, 0.4), "leaf": (-3.3, 4.5, 1.9), "bottle": (2.9, -2.6, 0.9), "crate": (-4.6, -1.0, 2.6), "plank two": (5.2, 7.5, 1.3), "leaf two": (4.4, -6.0, 0.2)}  # where each thing starts in the drawing, and how it is turned
CURRENT = 0.06  # m/s


SENT = []  # what the renderer has been given for the next picture. It keeps all of it until somebody frees it, which is about 20 MB for each picture


class Net:
    """Triangles that get new places for every picture."""

    def __init__(self, context, scene, uv, faces, material, shadow=(False, True), order=0):
        use, kind = mjrf.VertexAttributeUsage, mjrf.VertexAttributeType
        parts = [mjrf.VertexAttribute(use.VERTEX_ATTRIBUTE_USAGE_POSITION, kind.VERTEX_ATTRIBUTE_TYPE_FLOAT3), mjrf.VertexAttribute(use.VERTEX_ATTRIBUTE_USAGE_TANGENTS, kind.VERTEX_ATTRIBUTE_TYPE_FLOAT4),
                 mjrf.VertexAttribute(use.VERTEX_ATTRIBUTE_USAGE_UV, kind.VERTEX_ATTRIBUTE_TYPE_FLOAT2)]
        faces = np.asarray(faces)
        self.config = mjrf.MeshConfig(len(uv), faces.size, parts, True, mjrf.IndexType.INDEX_TYPE_U32)
        self.faces, self.size, self.mesh = faces.astype(np.uint32).tobytes(), faces.size, context.create_mesh(self.config)
        self.body = context.create_renderable(mjrf.RenderableParams(cast_shadow=shadow[0], receive_shadow=shadow[1], blend_order=order))
        self.body.set_material(material)
        self.points = np.zeros((len(uv), 9), np.float32)
        self.points[:, 7:] = uv
        self.scene, self.shown = scene, False

    def put(self, points, directions):
        self.points[:, :3], self.points[:, 3:7] = points, upright(np.asarray(directions, np.float32))
        low, high = self.points[:, :3].min(0), self.points[:, :3].max(0)
        self.data = mjrf.MeshData(False, low - 0.01, high + 0.01)
        self.data.set_vertices(self.config, self.points.tobytes())
        self.data.set_indices(self.config, self.faces)
        self.mesh.upload(self.data)
        SENT.append(self.data)
        self.body.set_mesh(self.mesh, 0, self.size)
        self.show(True)

    def show(self, seen):
        if seen != self.shown:
            (self.scene.add_renderable if seen else self.scene.remove_renderable)(self.body)
            self.shown = seen


def fill(made, pixels):
    data = mjrf.TextureData()
    data.set_image(pixels if isinstance(pixels, bytes) else pixels.tobytes())
    made.upload(data)
    SENT.append(data)
    return made


class Pictures:
    """`sky_s` is how many seconds of the day pass before the sky is painted again. `inset` is the width and height of a second picture, see take()."""

    def __init__(self, model, plan, width=1280, height=720, sky_s=4.0, inset=None):
        self.model, self.plan, self.sky_s = model, plan, sky_s
        self.pixels = np.zeros((height, width, 3), np.uint8)
        config = mjrf.ContextConfig()
        config.graphics_api = mjrf.GraphicsApi.GRAPHICS_API_OPENGL
        self.renderer = Renderer(mjrf.Context(config))
        self.context = self.renderer.context
        self.scene = ModelScene(self.context, model, self.renderer.scene("raft"))
        self.world = self.scene.scene
        self.world.set_msaa(4)
        self.renderer.target("picture", self.pixels)
        if inset:
            self.second = np.zeros((inset[1], inset[0], 3), np.uint8)
            self.renderer.target("inset", self.second)
        self.option = mujoco.MjvOption()
        self.option.geomgroup[:] = [1, 1, 1, 0, 0, 0]
        self.scene._renderables.set_options(self.option)
        self.view = mujoco.MjvScene(model, 20000)
        self.sky, self.waves, self.painted, self.light = Sky(plan), Waves(plan), None, None
        self.keep, self.nets = {}, {}
        body = model.body("potato")
        self.potatoes = [(geom, "cooked" in model.geom(geom).name) for geom in range(body.geomadr[0], body.geomadr[0] + body.geomnum[0]) if model.geom(geom).name.startswith("look")]
        self._sea()
        self._creatures()
        self._water()

    def _texture(self, name, pixels, linear):
        space = mjrf.ColorSpace.COLORSPACE_LINEAR if linear else mjrf.ColorSpace.COLORSPACE_SRGB
        config = mjrf.TextureConfig()
        config.width, config.height, config.format, config.color_space = pixels.shape[1], pixels.shape[0], mjrf.PixelFormat.PIXEL_FORMAT_RGB8, space
        self.keep[name] = fill(self.context.create_texture(config), pixels)
        return self.keep[name]

    def _material(self, color, rough, metal=0.0, **textures):
        made = mjrf.Material()
        made.color, made.roughness, made.metallic, made.specular = color, rough, metal, 0.5
        for role, texture in textures.items():
            setattr(made, role, texture)
        return made

    def _sea(self):
        blank = np.zeros((SPOT, SPOT, 3), np.uint8)
        near = self._material([1, 1, 1, 0.64], 0.17, color_texture=self._texture("foam", blank, False), normal_texture=self._texture("bumps", blank, True))
        far = self._material([*WATER, 1], 0.24, normal_texture=self._texture("small", np.zeros((512, 512, 3), np.uint8), True))
        far.uv_scale = [2 * NEAR / PATCH, 2 * NEAR / PATCH, 1]
        self.water = []
        for name, (x, y, faces), material, shadow in (("near", middle(), near, True), ("far", around(), far, False)):
            self.nets[name] = Net(self.context, self.world, np.column_stack([x, y]) / (2 * NEAR) + 0.5, faces, material, (False, shadow), order=3)
            self.water.append((self.nets[name], x.astype(np.float32), y.astype(np.float32)))
        s = ((np.arange(SPOT) + 0.5) / SPOT * 2 * NEAR - NEAR).astype(np.float32)
        self.spot, self.raft = np.meshgrid(s, s), None
        self.still = np.minimum(self.waves.calm(*self.spot) * 3, 1)[..., None].astype(np.float32) * 0.35 + 0.65
        self.lace = [(0.6 * noise(SPOT, SPOT, 1.15, seed) + 0.4 * noise(SPOT, SPOT, 0.7, seed + 1)).astype(np.float32) for seed in (81, 83)]
        self.wild = noise(SPOT, SPOT, 1.6, 85).astype(np.float32)

    def _creatures(self):
        color, bumps, rest = painted("hide")
        body, extra = things.shark()
        self.shark = [body, extra]
        self.nets["shark"] = Net(self.context, self.world, body[2], body[3], self._material([1, 1, 1, 1], 1, 1, color_texture=self._texture("hide", color, False), normal_texture=self._texture("hide bumps", bumps, True), orm_texture=self._texture("hide rest", rest, True)), (True, True))
        teeth = np.zeros((8, 8, 3), np.uint8)
        teeth[:, :4], teeth[:, 4:] = (222, 216, 196), (6, 6, 8)
        self.nets["teeth"] = Net(self.context, self.world, extra[2], extra[3], self._material([1, 1, 1, 1], 0.25, color_texture=self._texture("teeth", teeth, False)), (False, True))
        points, directions, uv, faces = things.island()
        u = np.arange(256) / 256  # from the beach to the top, pale from a kilometer of air
        shades = np.array([0.17, 0.27, 0.27]) + (noise(256, 256, 0.8, 91)[..., None] - 0.5) * np.array([0.08, 0.12, 0.06])
        shades[:, u < 0.085] = (0.52, 0.50, 0.42)
        land = self.nets["island"] = Net(self.context, self.world, uv, faces, self._material([1, 1, 1, 1], 0.95, color_texture=self._texture("land", (np.clip(shades, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), False)), (False, False))
        way = turned(self.plan, self.plan["bench"] * math.radians(33))
        c, s = math.cos(way - math.pi / 2), math.sin(way - math.pi / 2)
        turn = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        land.put(points @ turn.T + [1150 * math.cos(way), 1150 * math.sin(way), SEA], directions @ turn.T)

    def _water(self):
        """The surface in the cup and in the pan, and the stream. Salt water is green, and fresh water is clear."""
        fan = np.array([[0, k + 1, (k + 1) % 32 + 1] for k in range(32)])
        tube = np.array([f for k in range(11) for s in range(8) for a, b in [(k * 8 + s, k * 8 + (s + 1) % 8)] for f in ((a, b, b + 8), (a, b + 8, a + 8))])
        for kind, color in (("salt", [0.05, 0.27, 0.29, 0.80]), ("fresh", [0.50, 0.72, 0.84, 0.62])):
            for name in ("cup", "basin"):
                self.nets[f"{name} {kind}"] = Net(self.context, self.world, np.zeros((33, 2)), fan, self._material(color, 0.04), order=5)
            self.nets[f"stream {kind}"] = Net(self.context, self.world, np.zeros((96, 2)), tube, self._material([*(0.5 + 0.5 * np.array(color[:3])), 0.72], 0.05), order=6)

    # ---- for each picture ---------------------------------------------------------------------------

    def _shine(self, seconds):
        """The sky and the sun at this moment."""
        if self.painted is None or abs(seconds - self.painted) >= self.sky_s:
            self.painted, made = seconds, []
            for blob, kind in zip(self.sky.files(seconds), (mjrf.SamplerType.TEXTURE_SKYBOX, mjrf.SamplerType.TEXTURE_CUBE)):
                config = mjrf.TextureConfig()
                config.width, config.height, config.format, config.sampler_type, config.color_space = len(blob), 0, mjrf.PixelFormat.PIXEL_FORMAT_KTX, kind, mjrf.ColorSpace.COLORSPACE_LINEAR
                made.append(fill(self.context.create_texture(config), blob))
            params = mjrf.LightParams()
            params.type, params.texture, params.color, params.intensity = mjrf.LightType.LIGHT_IMAGE, made[1], [1, 1, 1], AIR * (1 + 0.7 * ramp(self.sky.sun(seconds)[0][2], 0.40, 0.05))  # eyes get used to the dusk
            old, self.light = self.light, self.context.create_light(params)
            if old:
                self.world.remove_light(old)
            self.world.add_light(self.light)
            self.world.set_skybox(made[0])
            self.keep["sky"] = made
        to, color = self.sky.sun(seconds)
        sun = self.scene.get_light(self.model.light("sun").id)
        sun.set_pose(to * 20, -to)
        sun.set_color(color)
        sun.set_intensity(SUN)

    def _sail(self, seconds, data):
        """The waves and the foam at this moment."""
        for net, x, y in self.water:
            high, sx, sy = self.waves.large(x, y, seconds)
            net.put(np.column_stack([x, y, high]), np.column_stack([-sx, -sy, np.ones_like(sx)]) / np.sqrt(1 + sx * sx + sy * sy)[:, None])
        slopes = self.waves.small(seconds)
        eight = lambda s: np.dstack([((-s / np.sqrt(1 + (s * s).sum(-1, keepdims=True))) * 127.5 + 128).astype(np.uint8), np.full(s.shape[:2], 250, np.uint8)])
        fill(self.keep["small"], eight(slopes))
        pick = (np.arange(SPOT) * slopes.shape[0] / (SPOT * PATCH / (2 * NEAR))).astype(int) % slopes.shape[0]
        fill(self.keep["bumps"], eight(slopes[pick][:, pick] * self.still))
        fill(self.keep["foam"], self._foam(seconds, data))

    def _foam(self, seconds, data):
        """The color of the water around the raft: dark beside the wood, with foam where the waves lap at it, and behind what moves."""
        here = tuple(name for name in TILES if data.body(f"tile {name}").xpos[2] > -0.10)
        x, y = self.spot
        if here != self.raft:
            self.raft, self.far = here, np.full_like(x, 9.0)
            for name in here:
                mx, my = data.body(f"tile {name}").xpos[:2]
                dx, dy = np.abs(x - mx) - TILE / 2, np.abs(y - my) - TILE / 2
                self.far = np.minimum(self.far, np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)))
            self.dark = (1 - 0.62 * np.exp(-self.far / 0.30))[..., None].astype(np.float32)
            self.lap = ((np.exp(-self.far / 0.10) + 0.30 * np.exp(-self.far / 0.50)) * ramp(self.far, 0.0, 0.02)).astype(np.float32)  # none under the deck
        first = np.roll(self.lace[0], (int(seconds * 5.0), int(seconds * 2.0)), (0, 1))
        second = np.roll(self.lace[1], (int(-seconds * 3.0), int(seconds * 4.0)), (0, 1))
        foam = self.lap * (0.80 + 0.28 * np.sin(1.9 * seconds + 9 * self.wild))

        def ring(px, py, radius, strong, long=0.07):
            """Foam around something that floats."""
            reach = radius + 5 * long
            i0, i1, j0, j1 = (int(np.clip((v + NEAR) / (2 * NEAR) * SPOT, 0, SPOT)) for v in (py - reach, py + reach, px - reach, px + reach))
            part = (slice(i0, i1), slice(j0, j1))
            r = np.hypot(x[part] - px, y[part] - py) - radius
            foam[part] += strong * np.exp(-np.maximum(r, 0) / long)

        ring(*data.body("barrel").xpos[:2], BARREL_R, 0.75)
        shark = data.body("shark")
        nose = shark.xmat.reshape(3, 3)[:, 0]
        if shark.xpos[2] > SEA - 0.5:
            for k in range(9):  # the wake of the fin
                for side in (1, -1):
                    back, aside = 0.10 + 0.16 * k, side * 0.045 * k
                    ring(shark.xpos[0] - nose[0] * back - nose[1] * aside, shark.xpos[1] - nose[1] * back + nose[0] * aside, 0.01, 0.62 * (1 - k / 11), 0.05)
        if self.biting:
            ring(shark.xpos[0] + 0.55 * nose[0], shark.xpos[1] + 0.55 * nose[1], 0.22, 1.1, 0.16)
        foam = np.clip((foam + 1.0 * first * second + 0.30 * first - 0.78) * 2.2, 0, 1)[..., None]
        light = WATER * self.dark * (0.92 + 0.22 * self.wild[..., None])
        return (np.power(light + (0.80 - light) * foam, 0.4545) * 255).astype(np.uint8)

    def _swim(self, seconds, data):
        """The shark bends from side to side. Its place comes from the model."""
        body = data.body("shark")
        turn, place = body.xmat.reshape(3, 3), body.xpos
        fast, wide = (11.0, 0.10) if self.biting else (4.2, 0.13)
        for net, (points, directions, _, _) in zip((self.nets["shark"], self.nets["teeth"]), self.shark):
            back = np.clip((0.35 - points[:, 0]) / 1.2, 0, 1) ** 1.6
            phase = 3.4 * points[:, 0] + fast * seconds
            aside = wide * back * np.sin(phase)
            lean = wide * back * 3.4 * np.cos(phase) - wide * 1.6 / 1.2 * np.clip((0.35 - points[:, 0]) / 1.2, 0, 1) ** 0.6 * np.sin(phase)
            n = np.column_stack([directions[:, 0] - lean * directions[:, 1], directions[:, 1] + lean * directions[:, 0], directions[:, 2]])
            net.put((points + np.column_stack([0 * aside, aside, 0 * aside])) @ turn.T + place, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9) @ turn.T)

    def _drift(self, seconds, data):
        """Planks, leaves, a bottle, and a crate go by with the current, and ride on the waves."""
        for name, (x, y, heading) in DRIFT.items():
            px, py = at(self.plan, x, (y - CURRENT * seconds + 11) % 22 - 11)
            high, sx, sy = (float(v[0]) for v in self.waves.large([px], [py], seconds))
            up = np.array([-sx, -sy, 1.0]) / math.sqrt(1 + sx * sx + sy * sy)
            heading += 0.12 * math.sin(0.11 * seconds + x)
            ahead = np.array([math.cos(heading), math.sin(heading), 0])
            ahead -= up * ahead.dot(up)
            ahead /= np.linalg.norm(ahead)
            turn = np.column_stack([ahead, np.cross(up, ahead), up])
            body = self.model.body(f"drift {name}")
            for geom in range(body.geomadr[0], body.geomadr[0] + body.geomnum[0]):
                data.geom_xpos[geom] = turn @ self.model.geom_pos[geom] + [px, py, high + 0.006]
                mine = np.zeros(9)
                mujoco.mju_quat2Mat(mine, self.model.geom_quat[geom])
                data.geom_xmat[geom] = (turn @ mine.reshape(3, 3)).ravel()

    def _levels(self, data, state):
        """The water in the cup and in the pan, and the stream."""
        for name in ("cup", "basin", "stream"):
            for kind in ("salt", "fresh"):
                self.nets[f"{name} {kind}"].show(False)
        a = np.arange(32) * 2 * math.pi / 32
        if state.get("cup", 0) > 0.03:  # the surface stays level while the cup tilts
            cup = data.body("cup")
            turn, place, up = cup.xmat.reshape(3, 3), cup.xpos, cup.xmat.reshape(3, 3)[:, 2]
            level = place[2] + up[2] * (0.007 + (CUP_H - 0.012) * state["cup"])
            rim = (CUP_R - 0.002) * (np.outer(np.cos(a), turn[:, 0]) + np.outer(np.sin(a), turn[:, 1]))
            along = np.clip((level - place[2] - rim[:, 2]) / max(up[2], 0.05), 0.006, CUP_H - 0.001)
            points = place + rim + along[:, None] * up
            self._surface("cup", state.get("cup_kind", "salt"), points)
        if state.get("basin", 0) > 0.03 and data.body("purifier").xpos[2] > -0.2:
            pan = data.body("purifier")
            far = 0.1385 * (np.abs(np.cos(a)) ** 11 + np.abs(np.sin(a)) ** 11) ** (-1 / 11)
            points = np.column_stack([far * np.cos(a), far * np.sin(a), np.full(32, BASIN_Z - 0.071 + 0.056 * state["basin"])])
            self._surface("basin", state.get("basin_kind", "salt"), points @ pan.xmat.reshape(3, 3).T + pan.xpos)
        if state.get("stream") and state["stream"][1][2] > state["stream"][2][2]:  # a mug on the sea bed pours nothing
            kind, start, end = state["stream"]
            start, end = np.array(start, float), np.array(end, float)
            t, b = np.linspace(0, 1, 12)[:, None], np.arange(8) * math.pi / 4
            middle = start + (end - start) * np.hstack([t, t, t**1.6])
            middle[:, :2] += 0.0016 * np.column_stack([np.sin(40 * t[:, 0] - 60 * self.now), np.cos(33 * t[:, 0] - 50 * self.now)])
            wide = (0.0062 - 0.0022 * t) * (1 + 0.18 * np.sin(25 * t - 70 * self.now))
            d = np.column_stack([np.cos(b), np.sin(b), 0 * b])
            self.nets[f"stream {kind}"].put((middle[:, None] + wide[:, None] * d).reshape(-1, 3), np.tile(d, (12, 1)))

    def _surface(self, name, kind, points):
        points = np.vstack([points.mean(0), points])
        ripple = 0.06 * np.column_stack([np.sin(9 * self.now + 140 * points[:, 0]), np.cos(8 * self.now + 150 * points[:, 1]), np.zeros(33)])
        n = ripple + [0, 0, 1]
        self.nets[f"{name} {kind}"].put(points, n / np.linalg.norm(n, axis=1, keepdims=True))

    def _eye(self, data, camera):
        if isinstance(camera, str):
            name, camera = camera, mujoco.MjvCamera()
            camera.type, camera.fixedcamid = mujoco.mjtCamera.mjCAMERA_FIXED, self.model.camera(name).id
        mujoco.mjv_updateScene(self.model, data, self.option, None, camera, mujoco.mjtCatBit.mjCAT_ALL, self.view)
        return mujoco.mjv_averageCamera(*self.view.camera)

    def take(self, data, camera, state=None, inset=None):
        """A camera of the model by its name, or a free camera. With `inset`, a second camera sees the same moment, and both pictures come back. `state` has what the model does not know, and everything in it may be left out:
        seconds (of the day), cup, cup_kind, basin, basin_kind, stream (kind, from, to), potato ("raw" or "cooked"), and biting."""
        state = state or {}
        self.now, self.biting = float(state.get("seconds", data.time)), bool(state.get("biting", False))
        self._drift(self.now, data)
        for geom, cooked in self.potatoes:  # the other one waits far below the sea
            if cooked != (state.get("potato") in ("cooked", "eaten")):
                data.geom_xpos[geom] = (0, 0, -50)
        self.scene.update(data)
        self._shine(self.now)
        for name in ("grill", "purifier"):  # the sea puts out the fire
            self.scene.get_light(self.model.light(f"{name} fire").id).set_active(bool(data.body(name).xpos[2] > -0.08))
        self._sail(self.now, data)
        self._swim(self.now, data)
        self._levels(data, state)
        self.renderer.render([View("raft", "picture", camera=self._eye(data, camera))])
        if inset:  # the renderer reads one picture at a time, and both share the same sea and sky
            self.renderer.render([View("raft", "inset", camera=self._eye(data, inset))])
        while SENT:  # the picture is done, so nobody reads it any more
            SENT.pop().free()
        return (self.pixels.copy(), self.second.copy()) if inset else self.pixels.copy()

    def close(self):
        """Gives the parts back in the right order. Python would otherwise do it in any order when it ends, and crash."""
        for net in self.nets.values():
            net.show(False)
        self.nets, self.water, self.light = {}, [], None
        self.keep.clear()
        for part in ("_renderables", "_lights", "_scene", "_resources"):
            self.scene.__dict__.pop(part, None)
        self.world = None
        self.renderer._reads.clear()
        self.renderer._scenes.clear()


def free(at, distance, elevation, azimuth):
    camera = mujoco.MjvCamera()
    camera.lookat[:], camera.distance, camera.elevation, camera.azimuth = at, distance, elevation, azimuth
    return camera
