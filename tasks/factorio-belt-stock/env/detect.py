"""A physical feed cradle and two spring-return recipe keys."""

from env.arm import FINGERS, Arm, p
from env.layout import SIZE
from env.ore import lump
from env.products import build_bins, in_trays, supported, sync


class Station(Arm):
    output_key = "belt"

    def build(self):
        self.button("gear", (0.98, 0.55, 0.13, 1))
        self.button("belt", (0.08, 0.68, 0.56, 1))
        build_bins(self)
        self.settle = 0
        self.handled = set()
        self.dwell = {}
        for i, xy in enumerate(self.scene["ore"]):
            name = f"ore_{i}"
            vertices, faces = lump(i)
            hull = self.b.createCollisionShape(p.GEOM_MESH, vertices=vertices)
            vis = self.b.createVisualShape(
                p.GEOM_MESH,
                vertices=vertices,
                indices=[v for tri in faces for v in tri],
                rgbaColor=(0.33, 0.22, 0.18, 1),
            )
            ore = self.b.createMultiBody(0.073, hull, vis, (*xy, SIZE[2] / 2 + 0.0011))
            self.b.changeDynamics(
                ore,
                -1,
                lateralFriction=1.1,
                spinningFriction=0.004,
                restitution=0,
                collisionMargin=0.00025,
            )
            self.parts[name] = ore
            self.dwell[name] = 0
        x, y = self.scene["feed"]
        for sign in (-1, 1):
            self.block((x + sign * 0.054, y, 0.009), (0.009, 0.115, 0.018))
            self.block((x, y + sign * 0.054, 0.009), (0.1, 0.009, 0.018))

    def evaluate(self, g):
        g.advance()
        if g.outcome != "playing":
            return
        sync(self, g)
        if not in_trays(self):
            g.end("lost_stock")
            return
        if g.belts:
            self.settle = self.settle + 1 if supported(self) else 0
            if self.settle >= 36:
                g.event("belt_pair_supported", count=2)
                g.end("complete")
            return
        for name, body in list(self.parts.items()):
            xyz, _ = self.b.getBasePositionAndOrientation(body)
            if xyz[2] > 0.10 and name not in self.handled and set(FINGERS) <= self.grip_contacts(body):
                self.handled.add(name)
                g.event("lifted", ore=name)
            if name not in self.handled:
                continue
            valid = self.seated(body, self.scene["feed"], SIZE[2] / 2, 0.016)
            self.dwell[name] = self.dwell[name] + 1 if valid else 0
            if self.dwell[name] >= 36:
                # The accepted input enters the machine's stock. It is never reused.
                g.load(name)
                self.b.removeBody(self.parts.pop(name))
        for key, contact in self.switches("press" in g.off):
            g.request(key, contact)
            sync(self, g)
