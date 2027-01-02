"""Draws models and solid shapes on a USD stage."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from pathlib import Path

import numpy as np
from pxr import Gf, PhysxSchema, Sdf, Usd, UsdGeom, UsdLux, UsdPhysics, UsdShade, Vt

from haul.house import BUTTON_DEEP
from haul.paint import Paint
from haul.shapes import Box, Mesh, Model
from haul.stuff import Photographs, drawn, photographs, sky, tint, wide_of
from haul.turns import quat_of, turn_z

# Friction by what a surface is made of: how much, and how it combines with the other surface.
FRICTION = {
    "plain": (0.6, "average"),
    # Finger pads. At 1.0 the radio, 3 kg on a thin handle, slips a few mm whenever the robot turns.
    "rubber": (2.0, "max"),
    "castor": (0.02, "min"),  # a wheel that rolls and swivels freely
    "felt": (0.25, "min"),  # pads under the feet of heavy furniture
}
Solid = Box | Mesh  # a mesh stands for its convex hull
SHINE = 900.0  # nits of a paint that glows once


class Stage:
    def __init__(self, stage):
        self.stage = stage
        self._paints: dict[tuple, UsdShade.Material] = {}
        self._shapes: dict[tuple, tuple] = {}
        self._even: dict[str, float] = {}
        self._strong: dict[str, float] = {}  # what the torches can give
        self._frictions = {name: self._friction(name, *rule) for name, rule in FRICTION.items()}

    def prim(self, path: str):
        return self.stage.GetPrimAtPath(path)

    # --- frames

    def frame(self, path: str, at=(0, 0, 0), quat=(1, 0, 0, 0)) -> None:
        self._pose(UsdGeom.Xform.Define(self.stage, path), at, quat)

    def place(self, path: str, at, quat=(1, 0, 0, 0)) -> None:
        self._pose(UsdGeom.Xformable(self.prim(path)), at, quat)

    # --- what is only seen

    def model(self, path: str, model: Model, at=(0, 0, 0), quat=(1, 0, 0, 0)) -> None:
        self.frame(path, at, quat)
        for i, (mesh, paint) in enumerate(model):
            shape = self._seen(f"{path}/part_{i}", mesh, paint)
            UsdShade.MaterialBindingAPI.Apply(shape.GetPrim()).Bind(self._paint(paint, mesh))

    def show(self, path: str, visible: bool) -> None:
        seen = UsdGeom.Imageable(self.prim(path)).GetVisibilityAttr()
        seen.Set(UsdGeom.Tokens.inherited if visible else UsdGeom.Tokens.invisible)

    def repaint(self, path: str, paints: Mapping[str, Paint]) -> None:
        """Other paints for a model that came with paints of its own, by the names of those. It has no places in photographs, so they
        are laid on it from its three sides."""
        for prim in list(Usd.PrimRange(self.prim(path))):  # what many share cannot be changed
            if prim.IsInstanceable():
                prim.SetInstanceable(False)
        for prim in Usd.PrimRange(self.prim(path)):
            if not (prim.IsA(UsdGeom.Mesh) or prim.IsA(UsdGeom.Subset)):
                continue
            has, _ = UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial()
            paint = paints.get(has.GetPrim().GetName()) if has else None
            if paint:
                UsdShade.MaterialBindingAPI.Apply(prim).Bind(self._paint(paint, None), UsdShade.Tokens.strongerThanDescendants)

    # --- what is only felt

    def solid(self, path: str, shape: Solid, surface: str = "plain") -> None:
        if isinstance(shape, Box):
            drawn = UsdGeom.Cube.Define(self.stage, path)
            drawn.CreateSizeAttr(2.0)
            drawn.CreateExtentAttr([(-1, -1, -1), (1, 1, 1)])
            self._pose(drawn, shape.center, quat_of(turn_z(shape.yaw)), shape.half)
        else:
            drawn = self._mesh(path, shape)
            hull = UsdPhysics.MeshCollisionAPI.Apply(drawn.GetPrim())
            hull.CreateApproximationAttr(UsdPhysics.Tokens.convexHull)
        self._make_solid(drawn, surface)

    def ball(self, path: str, radius: float, at, surface: str = "plain") -> None:
        drawn = UsdGeom.Sphere.Define(self.stage, path)
        drawn.CreateRadiusAttr(radius)
        drawn.CreateExtentAttr([(-radius,) * 3, (radius,) * 3])
        self._pose(drawn, at, (1, 0, 0, 0))
        self._make_solid(drawn, surface)

    def body(
        self, path: str, mass: float, solids: Iterable[Solid] = (), gravity=True, drag=0.05, fixed="", surface="plain"
    ) -> None:
        """A thing that physics moves. More solid parts can be added below it. `drag` is the
        share of its speed that it loses in a second. `fixed` is explained with haul.house.Loose."""
        self.frame(path)
        prim = self.prim(path)
        UsdPhysics.RigidBodyAPI.Apply(prim)
        UsdPhysics.MassAPI.Apply(prim).CreateMassAttr(mass)
        more = PhysxSchema.PhysxRigidBodyAPI.Apply(prim)
        more.CreateSolverPositionIterationCountAttr(16)
        more.CreateSolverVelocityIterationCountAttr(1)
        more.CreateMaxDepenetrationVelocityAttr(1.0)
        more.CreateDisableGravityAttr(not gravity)
        more.CreateLinearDampingAttr(float(drag))
        more.CreateAngularDampingAttr(float(drag))
        if fixed:
            bits = {"x": 1, "y": 2, "z": 4}
            more.CreateLockedPosAxisAttr(sum(bits[a] for a in fixed.split() if len(a) == 1))
            more.CreateLockedRotAxisAttr(sum(bits[a[1]] for a in fixed.split() if len(a) == 2))
            more.CreateSleepThresholdAttr(0.0)
        for i, shape in enumerate(solids):
            self.solid(f"{path}/solid_{i}", shape, surface)

    def button(self, path: str, cap: str, at, quat) -> None:
        """Let a body slide a little way down from where it is, against a spring."""
        joint = UsdPhysics.PrismaticJoint.Define(self.stage, path)
        joint.CreateAxisAttr("Z")
        joint.CreateBody1Rel().SetTargets([cap])
        joint.CreateLocalPos0Attr(Gf.Vec3f(*map(float, at)))
        joint.CreateLocalRot0Attr(Gf.Quatf(*map(float, quat)))
        joint.CreateLocalPos1Attr(Gf.Vec3f(0, 0, 0))
        joint.CreateLocalRot1Attr(Gf.Quatf(1, 0, 0, 0))
        joint.CreateLowerLimitAttr(-BUTTON_DEEP)
        joint.CreateUpperLimitAttr(0.0)
        spring = UsdPhysics.DriveAPI.Apply(joint.GetPrim(), "linear")
        spring.CreateStiffnessAttr(600.0)
        spring.CreateDampingAttr(25.0)
        spring.CreateMaxForceAttr(200.0)

    def surface(self, path: str, surface: str) -> None:
        """Give everything solid below a prim the friction of a surface."""
        self._bind_friction(self.prim(path), surface)

    # --- light

    def dome(self, path: str, colour, intensity: float, photo: str = "") -> None:
        """Light from everywhere above. With a photographed sky it is as bright as without."""
        light = UsdLux.DomeLight.Define(self.stage, path)
        found = sky(photo) if photo else None
        if found:
            light.CreateTextureFileAttr(str(found[0]))
            light.CreateTextureFormatAttr(UsdLux.Tokens.latlong)
            self._even[path] = found[1]
        else:  # a camera above the walls does not see it: beyond the house all is black
            light.GetPrim().CreateAttribute("visibleInPrimaryRay", Sdf.ValueTypeNames.Bool).Set(False)
        light.CreateIntensityAttr(float(intensity) * self._even.get(path, 1.0))
        light.CreateColorAttr(Gf.Vec3f(*map(float, colour)))

    def brightness(self, path: str, intensity: float) -> None:
        UsdLux.LightAPI(self.prim(path)).GetIntensityAttr().Set(float(intensity) * self._even.get(path, 1.0))

    def lamp(self, path: str, at, radius: float, colour, intensity: float) -> None:
        """The light alone. A camera does not see where it comes from, that is for a model to show."""
        light = UsdLux.SphereLight.Define(self.stage, path)
        light.CreateRadiusAttr(float(radius))
        light.CreateIntensityAttr(float(intensity))
        light.CreateColorAttr(Gf.Vec3f(*map(float, colour)))
        light.GetPrim().CreateAttribute("visibleInPrimaryRay", Sdf.ValueTypeNames.Bool).Set(False)
        self._pose(light, at, (1, 0, 0, 0))

    def torch(self, path: str, at, quat, colour, intensity: float, half_angle: float, soft: float = 0.4, sketched: float = 0.0) -> None:
        """A lamp that shines along its negative z axis, in a cone. The softer its edge, the weaker it is as a whole."""
        light = UsdLux.DiskLight.Define(self.stage, path)
        light.CreateRadiusAttr(0.03)
        light.CreateIntensityAttr(float(intensity))
        light.CreateColorAttr(Gf.Vec3f(*map(float, colour)))
        cone = UsdLux.ShapingAPI.Apply(light.GetPrim())
        cone.CreateShapingConeAngleAttr(float(half_angle))
        cone.CreateShapingConeSoftnessAttr(float(soft))
        self._pose(light, at, quat)
        self._strong[path] = float(intensity)

    def dim(self, path: str, share: float) -> None:
        """This share of what a torch can give."""
        UsdLux.LightAPI(self.prim(path)).GetIntensityAttr().Set(self._strong[path] * share)

    # --- cameras

    def camera(self, path: str, at, matrix: np.ndarray, vertical_view: float, shape: float) -> None:
        """`matrix` has the camera's right, up and backwards as columns."""
        camera = UsdGeom.Camera.Define(self.stage, path)
        height = 2 * 24.0 * math.tan(math.radians(vertical_view) / 2)
        camera.CreateFocalLengthAttr(24.0)
        camera.CreateVerticalApertureAttr(height)
        camera.CreateHorizontalApertureAttr(height * shape)
        camera.CreateClippingRangeAttr(Gf.Vec2f(0.01, 100.0))
        self._pose(camera, at, quat_of(matrix))

    # ---

    def _seen(self, path: str, mesh: Mesh, paint: Paint) -> UsdGeom.Mesh:
        """A shape as a camera sees it: with its edges rounded off, and with its place in photographs."""
        key = id(mesh), paint.stuff, paint.lay, paint.wide, paint.bump if paint.lay == "rock" else 1.0
        if key not in self._shapes:  # many things share a shape
            seen = drawn(mesh, paint)
            self._shapes[key] = (
                mesh,  # kept, so that its id stays taken
                *_arrays(seen.points, seen.faces),
                Vt.Vec3fArray.FromNumpy(np.ascontiguousarray(seen.normals, dtype=np.float32)),
                None if seen.uv is None else Vt.Vec2fArray.FromNumpy(np.ascontiguousarray(seen.uv, dtype=np.float32)),
            )
        _, points, counts, corners, extent, normals, uv = self._shapes[key]
        shape = self._define(path, points, counts, corners, extent)
        shape.CreateNormalsAttr(normals)
        shape.SetNormalsInterpolation(UsdGeom.Tokens.vertex)
        if uv is not None:
            place = UsdGeom.PrimvarsAPI(shape).CreatePrimvar("st", Sdf.ValueTypeNames.TexCoord2fArray, UsdGeom.Tokens.vertex)
            place.Set(uv)
        return shape

    def _mesh(self, path: str, mesh: Mesh) -> UsdGeom.Mesh:
        return self._define(path, *_arrays(*(np.asarray(part) for part in mesh)))

    def _define(self, path: str, points, counts, corners, extent) -> UsdGeom.Mesh:
        shape = UsdGeom.Mesh.Define(self.stage, path)
        shape.CreatePointsAttr(points)
        shape.CreateFaceVertexCountsAttr(counts)
        shape.CreateFaceVertexIndicesAttr(corners)
        shape.CreateSubdivisionSchemeAttr(UsdGeom.Tokens.none)
        shape.CreateExtentAttr(extent)
        return shape

    def _pose(self, shape, at, quat, scale=(1, 1, 1)) -> None:
        shape.ClearXformOpOrder()
        double = UsdGeom.XformOp.PrecisionDouble
        shape.AddTranslateOp(double).Set(Gf.Vec3d(*map(float, at)))
        shape.AddOrientOp(double).Set(Gf.Quatd(*map(float, quat)))
        shape.AddScaleOp(double).Set(Gf.Vec3d(*map(float, scale)))

    def _make_solid(self, shape, surface: str) -> None:
        shape.CreatePurposeAttr(UsdGeom.Tokens.guide)
        prim = shape.GetPrim()
        UsdPhysics.CollisionAPI.Apply(prim)
        margin = PhysxSchema.PhysxCollisionAPI.Apply(prim)
        margin.CreateContactOffsetAttr(0.003)
        margin.CreateRestOffsetAttr(0.0)
        self._bind_friction(prim, surface)

    def _bind_friction(self, prim, surface: str) -> None:
        UsdShade.MaterialBindingAPI.Apply(prim).Bind(
            self._frictions[surface], UsdShade.Tokens.strongerThanDescendants, "physics"
        )

    def _friction(self, name: str, amount: float, combine: str) -> UsdShade.Material:
        material = UsdShade.Material.Define(self.stage, f"/World/Materials/{name}")
        rule = UsdPhysics.MaterialAPI.Apply(material.GetPrim())
        rule.CreateStaticFrictionAttr(amount)
        rule.CreateDynamicFrictionAttr(amount)
        rule.CreateRestitutionAttr(0.0)
        physx = PhysxSchema.PhysxMaterialAPI.Apply(material.GetPrim())
        physx.CreateFrictionCombineModeAttr(combine)
        return material

    def _paint(self, paint: Paint, mesh: Mesh | None) -> UsdShade.Material:
        """Without a mesh, for a shape that does not know its places in a photograph."""
        photos = photographs(paint.stuff) if paint.stuff else None
        glass = photos.glass if photos else paint.clear > 0.25 and not paint.glow
        thin = glass and _is_thin(mesh)
        key = paint, thin, mesh is None
        if key not in self._paints:
            path = f"/World/Materials/paint_{len(self._paints)}"
            material = UsdShade.Material.Define(self.stage, path)
            if glass:
                self._glass(material, path, paint, thin)
            elif photos:
                self._photographed(material, path, paint, photos, mesh is None)
            else:
                self._plain(material, path, paint)
            self._paints[key] = material
        return self._paints[key]

    def _plain(self, material: UsdShade.Material, path: str, paint: Paint) -> None:
        shader = UsdShade.Shader.Define(self.stage, f"{path}/shader")
        shader.CreateIdAttr("UsdPreviewSurface")
        linear = Gf.Vec3f(*_linear(paint))
        colour, number = Sdf.ValueTypeNames.Color3f, Sdf.ValueTypeNames.Float
        shader.CreateInput("diffuseColor", colour).Set(linear)
        if paint.glow:  # what is clear shines the less for it, as in the sketches
            shine = paint.glow * (1.0 - 0.85 * paint.clear)
            shader.CreateInput("emissiveColor", colour).Set(linear * shine)
        shader.CreateInput("roughness", number).Set(paint.rough)
        shader.CreateInput("metallic", number).Set(paint.metal)
        if paint.coat:
            shader.CreateInput("clearcoat", number).Set(paint.coat)
            shader.CreateInput("clearcoatRoughness", number).Set(_varnish(paint))
        if paint.clear:
            shader.CreateInput("opacity", number).Set(1.0 - paint.clear)
            if paint.glow:  # a shine in the air bends no light, glass does
                shader.CreateInput("ior", number).Set(1.0)
        material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")

    def _glass(self, material: UsdShade.Material, path: str, paint: Paint, thin: bool) -> None:
        give = self._ready_made(material, path, "OmniGlass")
        clear = paint.clear or 0.9
        give("glass_color", Gf.Vec3f(*(c + (1 - c) * max(2 * clear - 1, 0) for c in _linear(paint))))
        give("frosting_roughness", max(paint.rough - 0.12, 0.0) if paint.clear else 0.0)
        give("glass_ior", 1.5)
        give("thin_walled", thin)

    def _photographed(self, material: UsdShade.Material, path: str, paint: Paint, photos: Photographs, from_sides: bool = False) -> None:
        give = self._ready_made(material, path, "OmniPBR_ClearCoat" if paint.coat else "OmniPBR")
        if from_sides:
            give("project_uvw", True)
            give("world_or_object", False)
            give("texture_scale", Gf.Vec2f(*map(float, 0.01 / wide_of(paint))))  # it counts in centimetres
        colour, grey = tint(paint, photos)
        if photos.shine and photos.shine == photos.colour:  # it shows a light place, on which the lamps here do not fall
            colour = 0.1 * colour
        if photos.colour:
            give("diffuse_texture", photos.colour)
            give("diffuse_tint", Gf.Vec3f(*map(float, colour)))
            give("albedo_desaturation", grey)
        else:
            give("diffuse_color_constant", Gf.Vec3f(*_linear(paint)))
        if photos.arm:
            give("enable_ORM_texture", True)
            give("ORM_texture", photos.arm, raw=True)
            give("ao_to_diffuse", 0.35)
        for name, wanted, have in (("reflection_roughness", paint.rough, photos.rough), ("metallic", paint.metal, photos.metal)):
            share = 0.0 if not photos.arm else 1.0 if abs(wanted - have) < 0.02 else 0.55
            give(f"{name}_constant", min(max((wanted - share * have) / (1 - share), 0.0), 1.0) if share < 1 else wanted)
            give(f"{name}_texture_influence", share)
        if photos.normal:
            give("normalmap_texture", photos.normal, raw=True)
            give("bump_factor", paint.bump)
            give("flip_tangent_v", False)  # these are made for OpenGL
        if photos.cut:
            give("enable_opacity", True)
            give("enable_opacity_texture", True)
            give("opacity_texture", photos.cut, raw=True)
            give("opacity_threshold", 0.0 if photos.soft else 0.4)
        if photos.shine:
            give("enable_emission", True)
            give("emissive_color_texture", photos.shine)
            give("emissive_intensity", SHINE * (paint.glow or min(photos.strength, 8.0)))
        elif paint.glow:  # in the paint's colour, brighter and darker as the photograph is
            give("enable_emission", True)
            give("emissive_color", Gf.Vec3f(*_linear(paint)))
            if photos.colour:
                give("emissive_mask_texture", photos.colour)
            give("emissive_intensity", SHINE * paint.glow / (max(sum(c**2.2 for c in photos.average) / 3, 0.05) if photos.colour else 1.0))
        if paint.coat:
            give("enable_clearcoat", True)
            give("clearcoat_weight", paint.coat)
            give("clearcoat_reflection_roughness", _varnish(paint))
            give("clearcoat_ior", 1.5)

    def _ready_made(self, material: UsdShade.Material, path: str, name: str):
        """Use a material that comes with the renderer. Returns what sets its values."""
        shader = UsdShade.Shader.Define(self.stage, f"{path}/shader")
        shader.CreateImplementationSourceAttr(UsdShade.Tokens.sourceAsset)
        shader.SetSourceAsset(Sdf.AssetPath(f"{name}.mdl"), "mdl")
        shader.SetSourceAssetSubIdentifier(name, "mdl")
        out = shader.CreateOutput("out", Sdf.ValueTypeNames.Token)
        for made in (material.CreateSurfaceOutput("mdl"), material.CreateDisplacementOutput("mdl"), material.CreateVolumeOutput("mdl")):
            made.ConnectToSource(out)
        types = Sdf.ValueTypeNames

        def give(what: str, value, raw: bool = False) -> None:
            kinds = (bool, types.Bool), (Gf.Vec3f, types.Color3f), (Gf.Vec2f, types.Float2), (Path, types.Asset)
            kind = next((kind for python, kind in kinds if isinstance(value, python)), types.Float)
            made = shader.CreateInput(what, kind)
            made.Set(Sdf.AssetPath(str(value)) if kind == types.Asset else float(value) if kind == types.Float else value)
            if kind == types.Asset:
                made.GetAttr().SetColorSpace("raw" if raw else "sRGB")

        return give


def _varnish(paint: Paint) -> float:
    """How rough the clear coat of a paint is. On old wood it is not a mirror: a lamp in it is a soft patch, no white disc."""
    return 0.05 + 0.42 * paint.rough


def _linear(paint: Paint) -> tuple[float, float, float]:
    """Colours are given as they should look on a screen; renderers want them linear."""
    return tuple(float(c) ** 2.2 for c in (paint.red, paint.green, paint.blue))


def _arrays(vertices: np.ndarray, faces: np.ndarray) -> tuple:
    return (
        Vt.Vec3fArray.FromNumpy(np.ascontiguousarray(vertices, dtype=np.float32)),
        Vt.IntArray.FromNumpy(np.full(len(faces), 3, dtype=np.int32)),
        Vt.IntArray.FromNumpy(np.ascontiguousarray(faces, dtype=np.int32).ravel()),
        [tuple(map(float, vertices.min(axis=0))), tuple(map(float, vertices.max(axis=0)))],
    )


def _is_thin(mesh: Mesh) -> bool:
    """Whether a thing of glass is a pane or a shell and not solid all through, which bends light."""
    corners = np.asarray(mesh[0], dtype=float)[np.asarray(mesh[1])]
    crossed = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    area, volume = np.linalg.norm(crossed, axis=1).sum() / 2, abs((crossed * corners[:, 0]).sum()) / 6
    return bool(volume < 0.006 * area / 2)
