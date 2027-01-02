"""The kitchen in boxes: counter, grill with its dial, cold drawer, ticket printer, plate, bell, and the food.

Everything the rules can make appear is built at the start and parked on a shelf out of view, because
adding bodies to a running simulation breaks it. The rules move them in and out, see `Kitchen.apply`.

x points forward, y to the left, z up. The base of the arm stands on the counter top at z = 0. All sizes
are our own choice unless RULES.md says otherwise, and every station stands within the measured reach.

The skills at the end move the arm. They read the true state of the scene, as our plans may. A policy of
your own sends joint targets instead, see README.md.
"""

import functools

import mujoco
import numpy as np

from env.arm import CLOSED, CONTROL_HZ, HAND_BODIES, MAX_OPENING, OPEN, READY, TIP_RADIUS, Arm, down, hand_pose, load

BOX, CYL, ELLIPSOID, PLANE = (mujoco.mjtGeom.mjGEOM_BOX, mujoco.mjtGeom.mjGEOM_CYLINDER,
                              mujoco.mjtGeom.mjGEOM_ELLIPSOID, mujoco.mjtGeom.mjGEOM_PLANE)
STEP_S = 0.002
TICK_S = 1 / CONTROL_HZ
SUBSTEPS = round(TICK_S / STEP_S)

# the round finger tips reach 12 mm below the tcp. A tip that drags on the support cannot close, and a tip that
# is too high slides over the bacon, so the tips stay 1.5 mm above the support. Own choice, the best of 1 to 3 mm
# over 16 seeds (NOTES.md)
CLEAR = TIP_RADIUS + 0.0015

PICK_SQUEEZE = 0.006  # own choice: the fingers aim this far inside the food they pinch, and press with that
GRILL_TOP = 0.02              # the griddle plate is 2 cm high
CABINET = (0.12, 0.44, 0.36, 0.60, 0.10)  # the cold drawer's cabinet: x from, x to, y from, y to, top. 8 cm wider than for the Franka Hand (RULES.md)
GRILL = (0.50, -0.04)         # its middle. It is 28 by 36 cm, clear of the open drawer
PLATE_TOP = 0.012
DRAWER_FLOOR = 0.015          # inner floor of the drawer, above the counter
DRAWER_TRAVEL = 0.19          # how far it can be pulled out, toward -y
DRAWER_OPEN = 0.17            # how far the plan pulls it
TICKET_TRAVEL = 0.06
BELL_HIDDEN, BELL_UP = -0.10, 0.0
PARK = np.array([-2.0, 0.0, 0.0])  # the shelf out of view

FOOD = {  # name: geom type, half sizes, mass in kg, friction, colour
    "bacon": (BOX, [0.015, 0.06, 0.0075], 0.020, 1.0, [0.85, 0.35, 0.3, 1]),
    "egg": (ELLIPSOID, [0.022, 0.022, 0.0285], 0.058, 1.0, [0.95, 0.9, 0.8, 1]),
    "fried": (BOX, [0.03, 0.035, 0.0075], 0.045, 1.0, [1.0, 0.95, 0.6, 1]),
}


NAMES = {"bacon": "the bacon", "egg": "the egg", "fried": "the fried egg"}


def skill(label):
    """Writes what the robot is doing into `doing`, for the recording and the video."""
    def wrap(moves):
        @functools.wraps(moves)
        def run(self, *args, **more):
            self.doing = label(*args) if callable(label) else label
            yield from moves(self, *args, **more)
        return run
    return wrap


def look_at(eye, target):
    """The x and y axes of a camera at eye that looks at target, upright."""
    forward = np.subtract(target, eye) / np.linalg.norm(np.subtract(target, eye))
    x = np.cross(forward, [0, 0, 1])
    x /= np.linalg.norm(x)
    return [*x, *np.cross(x, forward)]


class Kitchen:
    doing = "nothing yet"

    def __init__(self, seed):
        rng = np.random.default_rng(seed)
        jitter = lambda cm: rng.uniform(-cm, cm) / 100  # noqa: E731
        # what a seed changes: where the plate and the ticket printer stand, where the food lies in the drawer
        self.plate = np.array([0.40 + jitter(2), -0.36 + jitter(2)])
        self.printer = np.array([0.70, -0.27 + jitter(2)])
        # the drawer is wider than for the Franka Hand, and bacon and egg lie further apart: the thumb and the
        # fingers of the Allegro Hand need about 5 cm beside each (RULES.md)
        self.bacon_in_drawer = np.array([0.23 + jitter(0.8), 0.46 + jitter(1.5)])  # with the drawer closed
        self.cup_in_drawer = np.array([0.35 + jitter(0.8), 0.47 + jitter(1.5)])
        self.seed = seed
        spec = load()
        self._build(spec)
        self.m = spec.compile()
        self.d = mujoco.MjData(self.m)
        self.arm = Arm(self.m, self.d)
        self._ids()
        self.reset()

    # building

    def _build(self, spec):
        spec.option.timestep = STEP_S
        spec.visual.global_.offwidth, spec.visual.global_.offheight = 1280, 720
        w = spec.worldbody
        w.add_geom(name="floor", type=PLANE, size=[4, 4, 0.1], pos=[0, 0, -0.9], rgba=[0.3, 0.3, 0.3, 1])
        w.add_geom(name="counter", type=BOX, size=[0.5, 0.75, 0.45], pos=[0.35, 0, -0.45], rgba=[0.75, 0.65, 0.5, 1])
        w.add_geom(name="shelf", type=BOX, size=[0.3, 0.3, 0.05], pos=PARK - [0, 0, 0.05], rgba=[0.2, 0.2, 0.2, 1])
        w.add_geom(name="grill", type=BOX, size=[0.14, 0.18, GRILL_TOP / 2], pos=[*GRILL, GRILL_TOP / 2], rgba=[0.12, 0.12, 0.12, 1])
        w.add_geom(name="plate", type=CYL, size=[0.10, PLATE_TOP / 2, 0], pos=[*self.plate, PLATE_TOP / 2], rgba=[0.97, 0.97, 0.97, 1])
        # where a player's head would be: behind the robot, to its right, looking down at the counter
        w.add_camera(name="player", pos=[-0.30, -0.55, 0.90], xyaxes=look_at([-0.30, -0.55, 0.90], [0.40, 0.02, 0.0]), fovy=50)
        # the camera `wrist` comes with the robot, see env/arm.py

        # the dial: a knob with a grip bar, turned about an upright axis. 0 is off
        dial = w.add_body(name="dial", pos=[0.28, -0.12, 0.0])  # beside the grill, out of the way of the drawer
        dial.add_joint(name="dial", type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 0, 1], range=[0, 1.75], frictionloss=0.05, damping=0.02)
        dial.add_geom(type=CYL, size=[0.025, 0.01, 0], pos=[0, 0, 0.01], rgba=[0.6, 0.1, 0.1, 1])
        dial.add_geom(name="dial grip", type=BOX, size=[0.02, 0.0075, 0.015], pos=[0, 0, 0.035], rgba=[0.8, 0.15, 0.15, 1])

        # the ticket printer: a box, and a ticket on top that slides out toward the robot, with a grip fin at its end
        w.add_geom(name="printer", type=BOX, size=[0.07, 0.06, 0.09], pos=[*self.printer, 0.09], rgba=[0.5, 0.5, 0.55, 1])
        ticket = w.add_body(name="ticket", pos=[self.printer[0] - 0.06, self.printer[1], 0.18])
        ticket.add_joint(name="ticket", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[-1, 0, 0], range=[0, TICKET_TRAVEL], frictionloss=1.0, damping=1.0)
        ticket.add_geom(type=BOX, size=[0.05, 0.035, 0.001], pos=[0.05, 0, 0.001], rgba=[1, 1, 1, 1], contype=0, conaffinity=0)
        ticket.add_geom(name="ticket tab", type=BOX, size=[0.02, 0.005, 0.015], pos=[0, 0, 0.017], rgba=[0.9, 0.9, 0.2, 1], mass=0.01)

        # the cold drawer: a cabinet on the counter and a drawer that slides out toward the robot
        x0, x1, y0, y1, top = CABINET
        cab = dict(rgba=[0.7, 0.8, 0.9, 1])
        w.add_geom(name="cabinet top", type=BOX, size=[(x1 - x0) / 2, (y1 - y0) / 2, 0.005], pos=[(x0 + x1) / 2, (y0 + y1) / 2, top - 0.005], **cab)
        w.add_geom(name="cabinet back", type=BOX, size=[(x1 - x0) / 2, 0.005, top / 2], pos=[(x0 + x1) / 2, y1 - 0.005, top / 2], **cab)
        for side, x in (("left", x0 + 0.005), ("right", x1 - 0.005)):
            w.add_geom(name=f"cabinet {side}", type=BOX, size=[0.005, (y1 - y0) / 2, top / 2], pos=[x, (y0 + y1) / 2, top / 2], **cab)
        drawer = w.add_body(name="drawer", pos=[(x0 + x1) / 2, (y0 + y1) / 2, 0])
        drawer.add_joint(name="drawer", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, -1, 0], range=[0, DRAWER_TRAVEL], damping=5.0, frictionloss=0.5)
        dx, dy = (x1 - x0) / 2 - 0.012, (y1 - y0) / 2 - 0.012
        box = dict(rgba=[0.85, 0.92, 1.0, 1], mass=0.3)
        drawer.add_geom(name="drawer floor", type=BOX, size=[dx, dy, 0.0075], pos=[0, 0, 0.0075], **box)
        drawer.add_geom(type=BOX, size=[dx, 0.004, 0.025], pos=[0, dy - 0.004, 0.04], **box)
        for sx in (-1, 1):
            drawer.add_geom(type=BOX, size=[0.004, dy, 0.025], pos=[sx * (dx - 0.004), 0, 0.04], **box)
        drawer.add_geom(name="drawer front", type=BOX, size=[dx + 0.008, 0.006, top / 2 - 0.004], pos=[0, -dy - 0.006, top / 2], rgba=[0.55, 0.7, 0.9, 1], mass=0.3)
        # a bar handle 5 cm in front of the drawer, so that a finger fits between the two
        drawer.add_geom(name="drawer handle", type=CYL, size=[0.008, 0.05, 0], pos=[0, -dy - 0.012 - 0.05, 0.06], euler=[0, np.pi / 2, 0], rgba=[0.3, 0.3, 0.3, 1], mass=0.05)
        for sx in (-0.045, 0.045):
            drawer.add_geom(type=BOX, size=[0.005, 0.025, 0.005], pos=[sx, -dy - 0.012 - 0.025, 0.06], rgba=[0.3, 0.3, 0.3, 1], mass=0.01)
        # the egg cup: eight blocks in a ring on the drawer floor, 12 mm high
        cup = np.array([*(self.cup_in_drawer - [(x0 + x1) / 2, (y0 + y1) / 2]), 0.015])
        for k in range(8):
            a = k * np.pi / 4
            drawer.add_geom(type=BOX, size=[0.003, 0.008, 0.006], pos=cup + [0.022 * np.cos(a), 0.022 * np.sin(a), 0.006], euler=[0, 0, a],
                            rgba=[0.95, 0.95, 0.85, 1], mass=0.002)

        # the bell: a lift that brings it up out of the counter, and a button on it that springs back
        bell = w.add_body(name="bell", pos=[0.22, -0.46, 0.0])
        bell.add_joint(name="bell lift", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, 0, 1], range=[BELL_HIDDEN - 0.01, 0.01], damping=50)
        bell.add_geom(name="bell base", type=CYL, size=[0.035, 0.015, 0], pos=[0, 0, 0.015], rgba=[0.85, 0.7, 0.2, 1], mass=0.2)
        button = bell.add_body(name="bell button", pos=[0, 0, 0.04])
        button.add_joint(name="bell press", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, 0, -1], range=[0, 0.012], stiffness=300, damping=3)
        button.add_geom(name="bell button", type=CYL, size=[0.02, 0.01, 0], rgba=[0.95, 0.8, 0.25, 1], mass=0.02)
        spec.add_actuator(name="bell lift", target="bell lift", trntype=mujoco.mjtTrn.mjTRN_JOINT,
                          gainprm=[3000] + [0] * 9, biasprm=[0, -3000, -200] + [0] * 7, biastype=mujoco.mjtBias.mjBIAS_AFFINE,
                          ctrlrange=[BELL_HIDDEN, BELL_UP], forcerange=[-60, 60])
        # the drawer, the ticket, and the dial run on their joints like on rails, so they do not rub on the cabinet or the counter
        for name in ("drawer", "ticket", "dial"):
            spec.add_exclude(bodyname1="world", bodyname2=name)
        spec.add_exclude(bodyname1="world", bodyname2="bell")  # it rises through the counter
        spec.add_exclude(bodyname1="world", bodyname2="bell button")

        # the food. The fried egg waits on the shelf until the egg cracks
        for k, (name, (kind, size, mass, mu, rgba)) in enumerate(FOOD.items()):
            body = w.add_body(name=name, pos=PARK + [0.1 * k - 0.1, 0, 0.05])
            body.add_freejoint(name=name)
            body.add_geom(name=name, type=kind, size=size, mass=mass, friction=[mu, 0.005, 0.0001], condim=4, rgba=rgba)

        # what the cameras see, and the light. None of it touches or weighs anything, see env/look.py
        from env import look
        look.dress(spec, self)

    def _ids(self):
        m = self.m
        self.body = {n: m.body(n).id for n in ("bacon", "egg", "fried", "drawer", "ticket", "dial", "bell", "bell button")}
        self.geom = {n: m.geom(n).id for n in ("bacon", "egg", "fried", "grill", "plate", "counter", "drawer floor", "bell button")}
        self.qadr = {n: m.jnt_qposadr[m.joint(n).id] for n in ("bacon", "egg", "fried", "drawer", "ticket", "dial", "bell lift", "bell press")}
        self.dadr = {n: m.jnt_dofadr[m.joint(n).id] for n in ("bacon", "egg", "fried")}
        self.bell_act = m.actuator("bell lift").id
        fingers = {m.body(n).id for n in HAND_BODIES}
        self.finger_geoms = {g for g in range(m.ngeom) if m.geom_bodyid[g] in fingers}

    def reset(self):
        m, d = self.m, self.d
        mujoco.mj_resetData(m, d)
        d.qpos[self.arm.qadr] = READY
        d.qpos[self.arm.hand_qadr] = hand_pose(OPEN)
        self.arm.target = READY.copy()
        self.arm.command(READY, OPEN)
        d.qpos[self.qadr["bell lift"]] = BELL_HIDDEN
        d.ctrl[self.bell_act] = BELL_HIDDEN
        self._place("bacon", [*self.bacon_in_drawer, DRAWER_FLOOR + 0.0075 + 0.0005])
        # the egg stands upright on the drawer floor. The ring of the cup, 12 mm high, keeps it from falling over
        self._place("egg", [*self.cup_in_drawer, DRAWER_FLOOR + 0.0285 + 0.0005])
        self._place("fried", PARK + [0.1, 0, 0.0076])
        mujoco.mj_forward(m, d)
        for _ in range(int(0.5 / STEP_S)):  # let everything settle before the clock starts
            mujoco.mj_step(m, d)
        self.d.time = 0.0

    def start(self):
        """The poses of everything that moves, right after the reset, rounded to 1 mm. The same seed gives the same start."""
        out = {name: [round(float(v), 3) for v in self.pos(name)] for name in ("bacon", "egg", "fried")}
        out.update({name: round(self.joint(name), 3) for name in ("drawer", "ticket", "dial")})
        out["plate"] = [round(float(v), 3) for v in self.plate]
        out["arm"] = [round(float(v), 3) for v in self.arm.q()]
        return out

    def screen(self):
        """What the screen of the game shows a player: the rows of the board that are green, and whether the bell is up."""
        game = getattr(self, "game", None)
        return {"board": list(game.done) if game else [], "bell": bool(game.bell) if game else False}

    def _place(self, name, pos, yaw=0.0):
        a = self.qadr[name]
        self.d.qpos[a:a + 3] = pos
        self.d.qpos[a + 3:a + 7] = [np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)]
        v = self.dadr[name]
        self.d.qvel[v:v + 6] = 0

    # what the rules do

    def apply(self, change):
        """A change from the rules: the egg cracks, the bell comes up or goes down, or the food is served."""
        if change["do"] == "crack":
            at = np.asarray(change["at"], float)
            self._place("egg", PARK + [0.0, 0.15, 0.0285])
            self._place("fried", [at[0], at[1], at[2] + 0.0076], yaw=0.0)
        elif change["do"] == "bell up":
            self.d.ctrl[self.bell_act] = BELL_UP
        elif change["do"] == "bell down":
            self.d.ctrl[self.bell_act] = BELL_HIDDEN
        elif change["do"] == "serve":
            self._place("bacon", PARK + [-0.1, -0.15, 0.0076])
            self._place("fried", PARK + [0.1, -0.15, 0.0076])
            self.d.ctrl[self.bell_act] = BELL_HIDDEN
        mujoco.mj_forward(self.m, self.d)

    # what the detectors read

    def pos(self, name):
        return self.d.xpos[self.body[name]].copy()

    def joint(self, name):
        return float(self.d.qpos[self.qadr[name]])

    def speed(self, name):
        v = self.dadr[name]
        return float(np.linalg.norm(self.d.qvel[v:v + 3]))

    def velocity(self, name):
        v = self.dadr[name]
        return tuple(float(x) for x in self.d.qvel[v:v + 3])

    def touching(self, name):
        """The geoms that touch the geom of this name now."""
        g, out = self.geom[name], set()
        for c in self.d.contact[:self.d.ncon]:
            if c.geom1 == g:
                out.add(c.geom2)
            elif c.geom2 == g:
                out.add(c.geom1)
        return out

    def in_hand(self, name):
        return bool(self.touching(name) & self.finger_geoms)

    def step(self):
        mujoco.mj_step(self.m, self.d)

    def play(self, moves, each_step=None):
        """Runs a skill to its end without rules: one control tick per yield, then the physics steps of that tick."""
        for _ in moves:
            for _ in range(SUBSTEPS):
                self.step()
                if each_step:
                    each_step()

    # skills. Each one is a generator that sets the arm's command and yields once per control tick

    def go(self, pos, yaw, speed=0.25):
        """A straight line of the tcp, fingers down. Where no straight line exists, such as between two stations
        far apart, the joints move together instead, see `travel`."""
        try:
            path = self.arm.line(np.asarray(pos, float), yaw, speed, q0=self.arm.target)
        except ValueError:
            yield from self.travel(pos, yaw)
            return
        for q in path:
            self.arm.command(q)
            self.arm.target = q
            yield

    def travel(self, pos, yaw, joint_speed=1.0):
        """All joints move together to where the tcp is at pos. If the tcp would dip on the way, it goes by the ready pose."""
        # the hand turns half around for some jobs, so the search also starts with the last joint turned half around
        starts = [READY] + [READY + [0, 0, 0, 0, 0, 0, s * np.pi] for s in (-1, 1)]
        goal, ep, er = min((self.arm.solve(np.asarray(pos, float), down(yaw), q0) for q0 in starts), key=lambda s: s[1] + s[2])
        if ep > 2e-3 or er > 0.02:
            raise ValueError(f"cannot reach {np.round(pos, 3).tolist()} with yaw {yaw:.2f}: off by {ep * 1000:.1f} mm")
        start = self.arm.target.copy()
        lowest = min(self.arm.pose(start)[0][2], pos[2]) - 0.02
        dips = any(self.arm.pose(start + a * (goal - start))[0][2] < lowest for a in np.linspace(0, 1, 21))
        for a, b in ([(start, READY), (READY, goal)] if dips else [(start, goal)]):
            ticks = max(5, int(np.ceil(np.max(np.abs(b - a)) / joint_speed * CONTROL_HZ)))
            for i in range(1, ticks + 1):
                q = a + (0.5 - 0.5 * np.cos(np.pi * i / ticks)) * (b - a)
                self.arm.command(q)
                self.arm.target = q
                yield

    def wait(self, seconds):
        for _ in range(max(1, round(seconds * CONTROL_HZ))):
            self.arm.command(self.arm.target)
            yield

    def grip(self, closed, opening=None, hold=None):
        """Closes or opens the fingers. `opening` in m opens them only that far, for a handle close to a wall.
        The command moves over 0.4 s, so that the tips travel along the pinch and not on the arcs of the joints.
        With `hold` in m, the fingers close to that opening and no further, and the hand waits until they are
        there: a gentle pinch for the food, whose edges the round tips would climb over if they pressed with
        all their force."""
        if hold is not None:
            value, settle = OPEN * max(0.0, hold) / MAX_OPENING, 0.6
        else:
            value, settle = CLOSED if closed else OPEN if opening is None else OPEN * min(1.0, opening / MAX_OPENING), 0.2
        start, ticks = self.arm.grip, round(0.4 * CONTROL_HZ)
        for i in range(1, ticks + 1):
            self.arm.command(self.arm.target, start + (value - start) * i / ticks)
            yield
        yield from self.wait(settle)

    def width(self, name, yaw):
        """How wide the thing is along the pinch of a hand with this yaw, in m, from its shape and pose."""
        g = self.geom[name]
        axis = self.d.geom_xmat[g].reshape(3, 3).T @ np.array([np.sin(yaw), -np.cos(yaw), 0.0])
        size = self.m.geom_size[g]
        if self.m.geom_type[g] == ELLIPSOID:
            return 2 * float(np.sqrt(np.sum((size * axis) ** 2)))
        return 2 * float(np.sum(np.abs(axis) * size))

    def tcp(self):
        return self.d.site_xpos[self.arm.tcp].copy()

    @skill(lambda name, *_: "pick up " + NAMES[name])
    def pick(self, name, support, yaw, opening=None, away=None):
        """Come down over the thing, close the fingers, lift it 15 cm. `support` is the height it lies on.
        `opening` opens the fingers only that far, for a thing close to a wall. `away`, in m along x and y,
        moves it that far once it is 1 cm up, for a thing whose end lies under the cabinet top."""
        at = self.pos(name)
        z = max(at[2], support + CLEAR)
        yield from self.grip(False, opening)
        yield from self.go(at + [0, 0, 0.12], yaw)
        yield from self.go([at[0], at[1], z], yaw, 0.1)
        yield from self.grip(True, hold=self.width(name, yaw) - PICK_SQUEEZE)
        self.held_offset = z - support
        yield from self.go([at[0], at[1], z + 0.01], yaw, 0.05)  # slowly off the support, while the pinch settles
        if away is not None:
            at = at + [away[0], away[1], 0.0]
            yield from self.go([at[0], at[1], z + 0.01], yaw, 0.05)
        yield from self.go([at[0], at[1], support + 0.15], yaw)

    @skill("put it down")
    def put(self, xy, support, yaw, above=0.004):
        """Carry what is held over xy, lower it until it is `above` over the support, let go, and go up."""
        yield from self.go([xy[0], xy[1], support + 0.15], yaw)
        yield from self.go([xy[0], xy[1], support + self.held_offset + above], yaw, 0.1)
        yield from self.grip(False)
        yield from self.go([xy[0], xy[1], support + 0.15], yaw, 0.1)

    @skill("drop it")
    def drop(self, xy, support, yaw, height=0.08):
        """Carry what is held over xy and let it fall from `height` above the support."""
        yield from self.go([xy[0], xy[1], support + 0.15], yaw)
        yield from self.go([xy[0], xy[1], support + self.held_offset + height], yaw, 0.1)
        yield from self.grip(False)
        yield from self.go([xy[0], xy[1], support + 0.15], yaw, 0.1)

    @skill("pull the ticket")
    def pull_ticket(self):
        tab = self.pos("ticket") + [0, 0, 0.025]  # the upper part of the tab, so that the round tips clear the printer
        yield from self.go(tab + [0, 0, 0.10], 0.0)
        yield from self.go(tab, 0.0, 0.1)
        yield from self.grip(True)
        yield from self.go(tab - [0.05, 0, 0], 0.0, 0.05)
        yield from self.grip(False)
        yield from self.go(tab - [0.05, 0, -0.10], 0.0, 0.1)

    @skill("turn the dial")
    def turn_dial(self, angle=np.radians(75), enough=np.radians(70), tries=3):
        """Pinch the grip of the dial and turn it. The round tips slip on the grip, so the hand lets go, turns
        back, and pinches again until the dial stands at `enough` or more."""
        for _ in range(tries):
            start = self.joint("dial")
            knob = self.pos("dial") + [0, 0, 0.041]  # the upper part of the grip, so that the round tips clear the knob
            yield from self.go(knob + [0, 0, 0.10], start)
            yield from self.go(knob, start, 0.1)
            yield from self.grip(True)
            yield from self.go(knob, min(start + angle, np.radians(100)), 0.1)
            yield from self.grip(False)
            yield from self.go(knob + [0, 0, 0.10], self.joint("dial"), 0.1)
            if self.joint("dial") >= enough:
                return

    @skill("open the drawer")
    def open_drawer(self):
        """Hook the index and middle fingers behind the handle, the thumb in front of it, and pull. The palm
        stays on the side away from the cabinet."""
        handle = self.d.geom_xpos[self.m.geom("drawer handle").id].copy()
        yield from self.grip(False, opening=0.04)
        yield from self.go(handle + [0, 0, 0.10], np.pi)
        yield from self.go(handle, np.pi, 0.1)
        yield from self.grip(True)
        # the fingers give a little, and when they let go they push the drawer front back a little, so the hand
        # pulls 2 cm further than the drawer should open, and opens them only enough to free the handle
        yield from self.go(handle - [0, DRAWER_OPEN + 0.02, 0], np.pi, 0.08)
        yield from self.grip(False, opening=0.028)
        yield from self.go(handle - [0, DRAWER_OPEN + 0.02, -0.10], np.pi, 0.1)

    @skill("step back")
    def home(self, joint_speed=1.0):
        """All joints back to the ready pose, out of the view of the counter."""
        start = self.arm.target.copy()
        ticks = max(5, int(np.ceil(np.max(np.abs(READY - start)) / joint_speed * CONTROL_HZ)))
        for i in range(1, ticks + 1):
            q = start + (0.5 - 0.5 * np.cos(np.pi * i / ticks)) * (READY - start)
            self.arm.command(q)
            self.arm.target = q
            yield

    @skill("press the bell")
    def press_bell(self, depth=0.008):
        top = self.pos("bell") + [0, 0, 0.05]
        top[2] = max(top[2], 0.05)  # where the top of the button is when the bell is up
        yield from self.grip(True)
        yield from self.go(top + [0, 0, 0.08], 0.0)
        yield from self.go(top + [0, 0, CLEAR - 0.003], 0.0, 0.05)
        yield from self.go(top + [0, 0, CLEAR - 0.003 - depth], 0.0, 0.03)
        yield from self.wait(0.3)
        yield from self.go(top + [0, 0, 0.08], 0.0, 0.1)
        yield from self.grip(False)
