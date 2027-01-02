import numpy as np
import mujoco as mj
import xml.etree.ElementTree as E

NX, NY = 21, 17
L, W = 1.845, 1.58
HEAD = 5.91


def blanket(w):
    f = E.SubElement(
        w,
        "flexcomp",
        name="quilt",
        type="grid",
        count=f"{NX} {NY} 1",
        spacing=f"{L / (NX - 1)} {W / (NY - 1)} .1",
        pos=f"{HEAD - L / 2} 0 .752",
        dim="2",
        mass="2.2",
        radius=".009",
        material="weave",
        texcoord=" ".join(
            f"{a / (NX - 1)} {b / (NY - 1)}" for a, b in np.ndindex(NX, NY)
        ),
    )
    E.SubElement(
        f,
        "contact",
        vertcollide="true",
        selfcollide="bvh",
        internal="false",
        friction=".15 .01 .001",
        solref=".008 1",
        condim="3",
    )
    E.SubElement(
        f,
        "elasticity",
        young="65000",
        poisson=".28",
        thickness=".005",
        elastic2d="both",
        damping=".0012",
    )


def fold(m, d):
    mj.mj_forward(m, d)

    for row in range(9):
        for col in range(NY):
            i = row * NY + col
            adr = m.body_dofadr[m.flex_vertbodyid[i]]
            q = m.jnt_qposadr[m.dof_jntid[adr]]
            d.qpos[q] += 2 * (8.5 - row) * L / (NX - 1) - 0.045
            d.qpos[q + 2] += 0.079
    mj.mj_forward(m, d)


from PIL import Image, ImageDraw


def measure(d):
    v = d.flexvert_xpos.reshape(NX, NY, 3)
    # Rasterize the union so that overlapping folds cannot earn extra credit.
    img = Image.new("L", (400, 340))
    brush = ImageDraw.Draw(img)
    xy = (v[:, :, :2] - [4.01, -0.841]) * [400 / (HEAD - 4.01), 340 / 1.682]
    for a, b in np.ndindex(NX - 1, NY - 1):
        corners = [(a, b), (a + 1, b), (a + 1, b + 1), (a, b + 1)]
        for tri in [(0, 1, 2), (0, 2, 3)]:
            if all(0.72 < v[corners[j]][2] < 0.88 for j in tri):
                brush.polygon([tuple(xy[corners[j]]) for j in tri], fill=1)
    z = v[:, :, 2]
    lap = z[1:-1, 1:-1] - 0.25 * (
        z[:-2, 1:-1] + z[2:, 1:-1] + z[1:-1, :-2] + z[1:-1, 2:]
    )
    return dict(
        coverage=float(np.asarray(img).mean()),
        wrinkle_mm=float(np.sqrt((lap**2).mean()) * 1000),
        alignment_mm=float(np.ptp(v[0, :, 0]) * 1000),
        height_mm=float(np.ptp(z) * 1000),
        corners=v[0, [0, -1], :].round(4).tolist(),
    )


class Textile:
    def __init__(self, m, d):
        fold(m, d)
        self.body = m.flex_vertbodyid
        self.dofs = m.body_dofadr[self.body]
        self.rest = d.flexvert_xpos[-NY:].copy()
        self.grasp = False
        self.gap = 0

    def forces(self, m, d, tools):
        ids = np.arange(NX * NY - NY, NX * NY)

        def bind(indices, targets, k, c, cap):
            err = targets - d.flexvert_xpos[indices]
            vel = d.qvel[self.dofs[indices, None] + np.arange(3)]
            force = k * err - c * vel
            force *= np.minimum(1, cap / (1e-9 + np.linalg.norm(force, axis=1)))[
                :, None
            ]
            d.xfrc_applied[self.body[indices], :3] = force
            return np.max(np.linalg.norm(err, axis=1))

        bind(ids, self.rest, 300, 1.9, 12)
        if self.grasp:
            self.gap = max(self.gap, bind(np.array([0, NY - 1]), tools, 560, 2.3, 19))
