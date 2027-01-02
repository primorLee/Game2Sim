"""One retained MuJoCo Filament scene for live observations and evidence."""

import math

import mujoco as mj
import numpy as np
from mujoco import mjrf as rf
from mujoco.rendering.filament import model_scene, renderer
from PIL import Image

from .hardware import ROOT
from .mesh import unit


def rgb(value):
    return [v / 255 for v in bytes.fromhex(value)]


def perspective(pos, forward, up, fovy):
    near = 0.008
    top = near * math.tan(math.radians(fovy / 2))
    return rf.Camera(
        pos=pos,
        forward=unit(forward),
        up=unit(up),
        frustum_near=near,
        frustum_far=24,
        frustum_bottom=-top,
        frustum_top=top,
    )


def look(pos, at, fovy):
    forward = unit(np.subtract(at, pos))
    up = np.array([0.0, 0.0, 1.0]) - forward * forward[2]
    return perspective(pos, forward, up, fovy)


def sensor(sim, name):
    cam = sim.d.cam(sim.views[name])
    R = cam.xmat.reshape(3, 3)
    # The factory head RGB camera is mounted in portrait orientation.
    up = R[:, 0] if name == "overview" and sim.key == "stretch" else R[:, 1]
    return perspective(cam.xpos, -R[:, 2], up, sim.m.cam_fovy[cam.id])


class Camera:
    def __init__(self, sim):
        from env.workshop import Workshop

        self.ctx = rf.Context(rf.ContextConfig())
        self.rd = renderer.Renderer(self.ctx)
        self.scene = self.rd.scene("cell")
        self.system = model_scene.ModelScene(self.ctx, sim.m, self.scene)
        self.system.update(sim.d)
        self.scene.set_msaa(4)
        self.ctx.set_clear_color([0.116, 0.194, 0.296])
        self._robot_only(sim.m)
        self.textures = {}
        self.lights = {}
        self.dynamic = []
        self.moving = []
        self.resources = []
        self.targets = {}
        self.workshop = art = Workshop(sim)
        self.materials = {k: self._finish(mat) for k, mat in art.finishes.items()}
        self.geometry = {}
        for frame, mat, (v, n, uv, tri) in art.batches():
            surface = art.finishes[mat]
            mesh, config = self._mesh(v, n, uv / surface.repeat, tri)
            obj = self.ctx.create_renderable(
                rf.RenderableParams(cast_shadow=not surface.glow, receive_shadow=True)
            )
            obj.set_mesh(mesh, 0, tri.size)
            obj.set_material(self.materials[mat])
            obj.set_pose(np.zeros(3), np.eye(3).ravel())
            self.scene.add_renderable(obj)
            self.geometry[frame, mat] = (obj, mesh, config)
            if frame.startswith("@"):
                self.dynamic.append((obj, frame, mat))
            elif frame != "world":
                self.moving.append((obj, sim.m.body(frame).id))
        for key, pos, color, power, reach, aim, shadow, cutoff, bulb, res in art.lights:
            if aim is None:
                kind = rf.LightType.LIGHT_POINT
                direction = [0, 0, -1]
            else:
                kind = rf.LightType.LIGHT_DIRECTIONAL if not reach else rf.LightType.LIGHT_SPOT
                direction = unit(np.subtract(aim, pos))
            lamp = self.ctx.create_light(
                rf.LightParams(
                    type=kind,
                    color=rgb(color),
                    intensity=power,
                    range=reach or 20,
                    cutoff=cutoff,
                    softness=0.76,
                    cast_shadow=shadow,
                    shadow_map_size=res,
                    bulb_radius=bulb,
                )
            )
            lamp.set_pose(pos, direction)
            self.scene.add_light(lamp)
            self.lights[key] = lamp
        # The immutable batch buffers have been copied to the graphics device.
        art.chunks.clear()

    def _robot_only(self, m):
        """Keep the manufacturer's meshes. Replace only the bench and collider proxies."""
        for i in range(m.ngeom):
            part = self.system.get_renderable(mj.mjtObj.mjOBJ_GEOM, i)
            if part is None:
                continue
            robot = 0 < m.geom_bodyid[i] < m.body("drawer").id
            if not robot or m.geom_group[i] == 3:
                self.scene.remove_renderable(part)
        for i in range(m.nflex):
            part = self.system.get_renderable(mj.mjtObj.mjOBJ_FLEX, i)
            if part is not None:
                self.scene.remove_renderable(part)

    def _mesh(self, v, n, uv, tri):
        usage, typ = rf.VertexAttributeUsage, rf.VertexAttributeType
        attrs = [
            rf.VertexAttribute(
                usage.VERTEX_ATTRIBUTE_USAGE_POSITION, typ.VERTEX_ATTRIBUTE_TYPE_FLOAT3
            ),
            rf.VertexAttribute(
                usage.VERTEX_ATTRIBUTE_USAGE_NORMAL, typ.VERTEX_ATTRIBUTE_TYPE_FLOAT3
            ),
            rf.VertexAttribute(
                usage.VERTEX_ATTRIBUTE_USAGE_UV, typ.VERTEX_ATTRIBUTE_TYPE_FLOAT2
            ),
        ]
        config = rf.MeshConfig(
            max_vertices=len(v),
            max_indices=tri.size,
            attributes=attrs,
            interleaved=False,
            index_type=rf.IndexType.INDEX_TYPE_U32,
        )
        mesh = self.ctx.create_mesh(config)
        self.update_mesh(mesh, config, v, n, uv, tri)
        return mesh, config

    @staticmethod
    def update_mesh(mesh, config, v, n, uv, tri):
        data = rf.MeshData()
        data.set_vertices(
            config, b"".join(np.asarray(a, dtype=np.float32).tobytes() for a in (v, n, uv))
        )
        data.set_indices(config, np.asarray(tri, dtype=np.uint32).tobytes())
        data.compute_bounds = True
        mesh.upload(data)

    def _texture(self, source, slot):
        if (source, slot) not in self.textures:
            file = ROOT / "downloads" / source / (slot + ".jpg")
            mono = slot == "Rough"
            fmt = rf.PixelFormat.PIXEL_FORMAT_R8 if mono else rf.PixelFormat.PIXEL_FORMAT_RGB8
            space = (
                rf.ColorSpace.COLORSPACE_SRGB
                if slot == "Diffuse"
                else rf.ColorSpace.COLORSPACE_LINEAR
            )
            with Image.open(file) as src:
                im = src.convert("L" if mono else "RGB")
                cfg = rf.TextureConfig(
                    width=im.width, height=im.height, format=fmt, color_space=space
                )
                tex = self.ctx.create_texture(cfg)
                data = rf.TextureData()
                data.set_image(im.tobytes())
                tex.upload(data)
            self.textures[source, slot] = tex
        return self.textures[source, slot]

    def _finish(self, mat):
        maps = {}
        if mat.texture == "flame":
            from .flame import fire_colors

            ramp = fire_colors()
            texture = self.ctx.create_texture(
                rf.TextureConfig(
                    width=ramp.shape[1],
                    height=ramp.shape[0],
                    format=rf.PixelFormat.PIXEL_FORMAT_RGB8,
                    color_space=rf.ColorSpace.COLORSPACE_SRGB,
                )
            )
            data = rf.TextureData()
            data.set_image(ramp.tobytes())
            texture.upload(data)
            self.textures[mat.texture] = texture
            maps.update(color_texture=texture, emissive_texture=texture)
        elif mat.texture.endswith(".hdr"):
            import cv2

            image = cv2.imread(str(ROOT / "downloads" / mat.texture), cv2.IMREAD_UNCHANGED)
            if image is None:
                raise FileNotFoundError(mat.texture)
            # Filmic compression of the CC0 environment texture into a GPU sRGB map.
            image = image[:, :, ::-1]
            albedo = np.power(np.clip(image / (image + 1.95), 0, 1), 1 / 2.2)
            cfg = rf.TextureConfig(
                width=image.shape[1],
                height=image.shape[0],
                format=rf.PixelFormat.PIXEL_FORMAT_RGB8,
                color_space=rf.ColorSpace.COLORSPACE_SRGB,
            )
            tex = self.ctx.create_texture(cfg)
            data = rf.TextureData()
            data.set_image(np.uint8(255 * albedo * [0.51, 0.84, 1.0]).tobytes())
            tex.upload(data)
            self.textures[mat.texture] = tex
            maps.update(color_texture=tex, emissive_texture=tex)
        elif mat.texture:
            if not mat.tint_only:
                maps["color_texture"] = self._texture(mat.texture, "Diffuse")
            maps["roughness_texture"] = self._texture(mat.texture, "Rough")
            if mat.normal:
                maps["normal_texture"] = self._texture(mat.texture, "nor_gl")
        return rf.Material(
            color=rgb(mat.color) + [0.34 if mat.texture == "flame" else 1.0],
            metallic=mat.metal,
            roughness=mat.rough,
            emissive=mat.glow or -1.0,
            **maps,
        )

    def draw(self, sim, hud, views):
        """views maps names to (width, height, camera). Buffers last until the next call."""
        self.system.update(sim.d)
        for item, body in self.moving:
            item.set_pose(sim.d.xpos[body], sim.d.xmat[body])
        self.workshop.animate(self, sim, hud)
        # A backend can service only one color readback per render call.
        for name, (w, h, cam) in views.items():
            if name not in self.targets or self.targets[name].shape[:2] != (h, w):
                self.targets[name] = np.empty((h, w, 3), dtype=np.uint8)
                self.rd.target(name, self.targets[name])
            self.rd.render([renderer.View("cell", name, camera=cam, skybox=False, haze=False)])
        return {name: self.targets[name] for name in views}

    def capture(self, sim, name, size=(800, 450)):
        return self.draw(sim, sim.hud(), {name: (*size, sensor(sim, name))})[name].copy()

    def close(self):
        """Release objects that refer to the scene before the context itself."""
        self.lights.clear()
        self.moving.clear()
        self.dynamic.clear()
        self.geometry.clear()
        self.resources.clear()
        self.materials.clear()
        self.textures.clear()
        self.system = None
        self.scene = None
        self.rd = None
        self.ctx = None
        self.targets.clear()
