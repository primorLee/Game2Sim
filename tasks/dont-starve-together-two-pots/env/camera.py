"""RGB from recorded or live rigid transforms. No policy or planned outcome enters this module."""

import math
from pathlib import Path

import moderngl as gl
import numpy as np
from PIL import Image

from env import shaders
from env.mesh import World, panda
from env.sets import decorate
from env.views import camera_pose, poses


def unit(a):
    return np.asarray(a) / np.linalg.norm(a)


def view_matrix(eye, target, up):
    f = unit(np.subtract(target, eye))
    r = unit(np.cross(f, up))
    v = np.eye(4)
    v[:3, :3] = [r, np.cross(r, f), -f]
    v[:3, 3] = -v[:3, :3] @ eye
    return v


def projection(angle, aspect, near=0.006, far=12.0):
    d = 1 / math.tan(math.radians(angle) / 2)
    return np.array(
        [
            [d / aspect, 0, 0, 0],
            [0, d, 0, 0],
            [0, 0, (near + far) / (near - far), 2 * near * far / (near - far)],
            [0, 0, -1.0, 0],
        ]
    )


class Camera:
    def __init__(self, setup, quality=1):
        self.ctx = ctx = gl.create_standalone_context(require=330, backend="egl")
        self.quality = quality
        world = World()
        panda(world)
        decorate(world, setup)
        v, f = world.data()
        self.vbo, self.ibo = ctx.buffer(v.tobytes()), ctx.buffer(f.tobytes())
        self.shadow = ctx.program(vertex_shader=shaders.VERT, fragment_shader=shaders.DEPTH)
        self.shader = ctx.program(vertex_shader=shaders.VERT, fragment_shader=shaders.LIGHT)
        self.post = ctx.program(vertex_shader=shaders.QUAD, fragment_shader=shaders.FINISH)
        self.scene = ctx.vertex_array(
            self.shader,
            [
                (
                    self.vbo,
                    "3f 3f 2f 3f 4f 1f",
                    "vertex",
                    "norm",
                    "texcoord",
                    "tint",
                    "surface",
                    "switch_id",
                )
            ],
            self.ibo,
        )
        self.silhouette = ctx.vertex_array(
            self.shadow, [(self.vbo, "3f 32x 4f 1f", "vertex", "surface", "switch_id")], self.ibo
        )
        self.pass2 = ctx.vertex_array(self.post, [])
        self.maps = []
        for slot, name in enumerate(["Diffuse", "arm", "nor_gl"]):
            data = []
            for mat in ("wood_table_001", "brown_planks_03", "rough_linen", "painted_plaster_wall"):
                path = Path(__file__).parent / "surface" / (mat + "_" + name + ".jpg")
                with Image.open(path) as im:
                    data.append(im.convert("RGB").resize((1024, 1024)).tobytes())
            tex = ctx.texture_array((1024, 1024, 4), 3, b"".join(data))
            tex.build_mipmaps()
            tex.anisotropy = min(8.0, ctx.max_anisotropy)
            self.maps.append(tex)
        label = ctx.texture(world.paper.size, 3, world.paper.tobytes())
        label.build_mipmaps()
        label.anisotropy = min(8.0, ctx.max_anisotropy)
        self.maps.append(label)
        res = 4096 if quality > 1 else 2048
        self.lightmap = ctx.depth_texture((res, res))
        self.lightmap.repeat_x = self.lightmap.repeat_y = False
        self.lightmap.compare_func = "<="
        self.fbo_light = ctx.framebuffer(depth_attachment=self.lightmap)
        self.maps.append(self.lightmap)
        for i, key in enumerate(("difftex", "armtex", "normaltex", "labels", "sunmap")):
            self.shader[key].value = i
        for i, key in enumerate(("colors", "positions", "normals")):
            self.post[key].value = i + 5
        self.targets = {}
        direction = unit([0.53, -0.97, 1.35])
        center = [0.30, 0.0, 0.14]
        vp = np.diag([0.895, 0.895, -0.25, 1]) @ view_matrix(center + direction * 4, center, [0, 0, 1])
        vp[2, 3] -= 1.0
        self.shader["light"].value = tuple(direction)
        self.shader["warmth"].value = 0.2
        self.shader["sunvp"].write(vp.T.astype("f4").tobytes())
        self.shadow["vp"].write(vp.T.astype("f4").tobytes())
        self.last = None

    def buffers(self, size):
        if size not in self.targets:
            ctx = self.ctx
            maps = [ctx.texture(size, 4, dtype="f2") for _ in range(3)]
            for m in maps:
                m.repeat_x = m.repeat_y = False
                m.filter = (gl.NEAREST, gl.NEAREST)
            light = ctx.framebuffer(color_attachments=maps, depth_attachment=ctx.depth_renderbuffer(size))
            final = ctx.simple_framebuffer(size, components=4)
            self.targets[size] = maps, light, final
        return self.targets[size]

    def draw(self, positions, quaternions, events, seconds, camera="robot", size=(960, 540)):
        """Return uint8 RGB H×W×3. The wrist camera follows the actual hand."""
        m = poses(positions, quaternions)
        states = [0.0, 0.0, 0.0, 0.0]
        batches, cooked = {}, np.zeros(32, dtype="i4")
        for e in events:
            if e["t"] > seconds + 1e-5:
                break
            if e["event"] == "cooking":
                states[e["pot"]] = 1.0
                batches[e["pot"]] = e["units"]
            if e["event"] == "ready":
                states[e["pot"]] = 0.0
                states[2 + e["pot"]] = {
                    "Meatballs": 1.0,
                    "Monster Lasagna": 2.0,
                    "Fist Full of Jam": 3.0,
                }[e["dish"]]
                for item in batches[e["pot"]]:
                    cooked[14 + item] = int(states[2 + e["pot"]])
        w, h = size
        actual = (w * self.quality, h * self.quality)
        maps, light, final = self.buffers(actual)
        eye, target, up, angle, lens = camera_pose(camera, m)
        vp = projection(angle, w / h) @ view_matrix(eye, target, up)
        data = m.transpose(0, 2, 1).tobytes()
        self.ctx.enable_only(gl.DEPTH_TEST)
        for p in (self.shadow, self.shader):
            p["model"].write(data)
            p["states"].value = tuple(states)
            p["cooked"].write(cooked.tobytes())
        if self.last != (data, states):
            self.fbo_light.use()
            self.fbo_light.clear(depth=1.0)
            self.silhouette.render()
            self.last = (data, states)
        light.use()
        light.clear(0, 0, 0, 0, depth=1.0)
        for i, tex in enumerate(self.maps):
            tex.use(i)
        self.shader["eye"].value = tuple(eye)
        self.shader["vp"].write(vp.T.astype("f4").tobytes())
        self.scene.render()
        final.use()
        self.ctx.disable(gl.DEPTH_TEST)
        for i, tex in enumerate(maps):
            tex.use(i + 5)
        self.post["eye"].value = tuple(eye)
        self.post["pixel"].value = (1 / actual[0], 1 / actual[1])
        self.post["scale"].value = 0.5 * actual[1] / math.tan(math.radians(angle) / 2)
        self.post["exposure"].value = 0.81
        self.post["focus"].value = float(np.linalg.norm(np.subtract(eye, target)))
        self.post["lens"].value = lens * self.quality
        self.post["samples"].value = 32 if self.quality > 1 else 16
        self.pass2.render(vertices=3)
        image = Image.frombytes("RGB", actual, final.read(components=3)).transpose(
            Image.Transpose.FLIP_TOP_BOTTOM
        )
        if actual != size:
            image = image.resize(size, Image.Resampling.LANCZOS)
        return np.asarray(image)

    def close(self):
        self.ctx.release()
