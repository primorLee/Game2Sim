"""Offscreen OpenGL 3.3 rendering. Mesa llvmpipe provides a CPU-only path."""

import os
import sys
from functools import lru_cache
from pathlib import Path

import moderngl as gl
import numpy as np
from PIL import Image

from .geometry import Z, scans, unit

HERE = Path(__file__).parent


@lru_cache(maxsize=1)
def context():
    if sys.platform == "win32" and os.getenv("GAME2SIM_MESA"):
        import ctypes

        path = Path(os.environ["GAME2SIM_MESA"]).resolve()
        os.environ["GALLIUM_DRIVER"] = "llvmpipe"
        ctypes.WinDLL(str(path / "opengl32.dll"))
    if sys.platform.startswith("linux"):
        os.environ.setdefault("LIBGL_ALWAYS_SOFTWARE", "1")
        return gl.create_standalone_context(backend="egl")
    return gl.create_standalone_context()


def look(eye, target, up=Z):
    back = unit(np.subtract(eye, target))
    right = unit(np.cross(up, back))
    view = np.eye(4)
    view[:3, :3] = [right, np.cross(back, right), back]
    view[:3, 3] = -view[:3, :3] @ eye
    return view


def lens(fov, ratio, near, far):
    t = 1 / np.tan(np.deg2rad(fov) * 0.5)
    return np.array(
        [
            [t / ratio, 0, 0, 0],
            [0, t, 0, 0],
            [0, 0, (far + near) / (near - far), 2 * far * near / (near - far)],
            [0, 0, -1, 0],
        ]
    )


def uniform(p, key, mat):
    p[key].write(np.ascontiguousarray(mat.T, np.float32))


class Camera:
    def __init__(self, scene, center, span, sun, bulb, tint, gain=1.35):
        self.scene, self.span = scene, span
        self.gl = ctx = context()
        self.owned = []
        self.targets = {}
        direction = unit(np.array(sun))
        view = look(np.array(center) + direction * span * 2, center)
        self.light = np.diag([1 / span, 1 / span, -1 / (span * 2), 1]) @ view
        self.light[2, 3] -= 1
        self.shadow = self.track(
            ctx.program(
                vertex_shader="""#version 330
            uniform mat4 mat;
            in vec3 pos;
            void main() { gl_Position=mat*vec4(pos,1.); }""",
                fragment_shader="#version 330\nvoid main() {}",
            )
        )
        self.lit = p = self.track(
            ctx.program(
                vertex_shader=(HERE / "lit.vert").read_text(),
                fragment_shader=(HERE / "lit.frag").read_text(),
            )
        )
        self.post = self.track(
            ctx.program(
                vertex_shader="""#version 330
            out vec2 screen;
            void main(){
                screen=vec2((gl_VertexID<<1)&2, gl_VertexID&2);
                gl_Position=vec4(screen*2.-1.,0.,1.);
            }""",
                fragment_shader=(HERE / "finish.frag").read_text(),
            )
        )
        self.quad = self.track(ctx.vertex_array(self.post, []))
        self.draw = []
        for key, rows in scene.parts.items():
            if not rows:
                continue
            buf = self.track(ctx.buffer(np.concatenate(rows)))
            a = self.track(ctx.vertex_array(self.shadow, [(buf, "3f 48x", "pos")]))
            b = self.track(
                ctx.vertex_array(
                    p, [(buf, "3f 3f 3f 4f 2f", "pos", "normal", "albedo", "attr", "coord")]
                )
            )
            self.draw.append((key, a, b))
        scene.parts.clear()
        self.depth = self.track(ctx.depth_texture((2048, 2048)))
        self.depth.compare_func = ""
        self.depth.repeat_x = self.depth.repeat_y = False
        self.light_pass = self.track(ctx.framebuffer(depth_attachment=self.depth))
        self.labels = self.track(ctx.texture(scene.cards.size, 3, scene.cards.tobytes(), alignment=1))
        self.labels.build_mipmaps()
        data = []
        for name in scene.materials:
            for surface in ("Diffuse", "Rough", "nor_gl"):
                with Image.open(scans() / f"{name}_{surface}.jpg") as tile:
                    data.append(tile.convert("RGB").tobytes())
        self.atlas = self.track(ctx.texture_array((1024, 1024, len(data)), 3, b"".join(data)))
        self.atlas.build_mipmaps()
        self.atlas.anisotropy = min(ctx.max_anisotropy, 8.0)
        uniform(p, "light_matrix", self.light)
        p["span"].value, p["sun"].value = span, tuple(direction)
        p["bulb"].value, p["tint"].value, p["gain"].value = bulb, tint, gain
        p["shadow_map"].value, p["labels"].value, p["scans"].value = 0, 1, 2
        self.post["picture"].value, self.post["zbuf"].value = 3, 4
        self.post["size_m"].value = span

    def track(self, item):
        self.owned.append(item)
        return item

    def close(self):
        for item in reversed(self.owned):
            item.release()
        self.owned.clear()

    def render(self, eye, target, fov, width, height, up=Z):
        ctx = self.gl
        size = (width, height)
        if size not in self.targets:
            raw = self.track(ctx.texture(size, 4, dtype="f2"))
            z = self.track(ctx.depth_texture(size))
            z.compare_func = ""
            raw.repeat_x = raw.repeat_y = z.repeat_x = z.repeat_y = False
            z.filter = (gl.NEAREST, gl.NEAREST)
            fb = self.track(ctx.framebuffer([raw], z))
            out = self.track(ctx.framebuffer([self.track(ctx.texture(size, 4))]))
            self.targets[size] = (fb, raw, z, out)
        fb, raw, z, out = self.targets[size]
        cam = lens(fov, width / height, self.span * 0.0035, self.span * 16) @ look(eye, target, up)
        frame = self.scene.frame
        ctx.enable_only(gl.DEPTH_TEST)
        self.light_pass.use()
        self.light_pass.clear(depth=1)
        for key, vao, _ in self.draw:
            if frame[key] is not None:
                uniform(self.shadow, "mat", self.light @ frame[key])
                vao.render()
        fb.use()
        fb.clear(0.67, 0.78, 0.96, 1, depth=1)
        self.depth.use(0)
        self.labels.use(1)
        self.atlas.use(2)
        uniform(self.lit, "projection", cam)
        self.lit["eye"].value = tuple(eye)
        for key, _, vao in self.draw:
            if frame[key] is not None:
                uniform(self.lit, "object", frame[key])
                vao.render()
        ctx.disable(gl.DEPTH_TEST)
        out.use()
        raw.use(3)
        z.use(4)
        uniform(self.post, "inverse_camera", np.linalg.inv(cam))
        self.quad.render(vertices=3)
        return np.frombuffer(out.read(components=4), np.uint8).reshape(height, width, 4)[::-1].copy()
