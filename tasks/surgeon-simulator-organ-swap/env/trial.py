"""Run one seeded surgical-phantom trial and report its physical events."""
import math

from env.detect import Dwell, inside_disk, resting, upright
from env.rules import (DONORS, FAILED, HZ, ORGAN_NAMES, SEAT_Z_MAX, SEAT_Z_MIN, SEAT_RADIUS,
                       SETTLE_S, SOCKETS, SOCKET_ENTRY_RADIUS, UPRIGHT_MIN, WASTE,
                       WASTE_DEPTH_Z, WASTE_GRADE_RADIUS, Game)
from env.world import SUBSTEPS, World, layout


def describe(seed):
    """A cheap layout audit used by scan_layouts.py."""
    pos = layout(seed)
    radii = {"failed_liver": .028, "failed_kidney": .024, "donor_liver": .028, "donor_kidney": .024}
    names = list(pos)
    problems = []
    for i, a in enumerate(names):
        x, y, _ = pos[a]
        if not (0.435 <= x <= 0.672 and -0.122 <= y <= 0.150):
            problems.append(f"{a} is outside the audited workspace")
        for b in names[i + 1:]:
            bx, by, _ = pos[b]
            gap = math.hypot(x - bx, y - by) - radii[a] - radii[b]
            if gap < 0.025:
                problems.append(f"{a} and {b} are only {gap:.3f} m apart")
    return {"layout": pos, "min_clearance_m": round(min(
        math.hypot(pos[a][0] - pos[b][0], pos[a][1] - pos[b][1]) - radii[a] - radii[b]
        for i, a in enumerate(names) for b in names[i + 1:]), 4), "problems": problems}


class Episode:
    def __init__(self, seed, rules_off=()):
        self.seed = int(seed)
        self.world = World(seed)
        from env.arm import Arm
        self.arm = Arm(self.world)
        self.game = Game(seed, rules_off)
        self.dwells = {name: Dwell(SETTLE_S, HZ) for name in ORGAN_NAMES}
        self.entry_speed = {name: 0.0 for name in ORGAN_NAMES}
        self.trace_states = []

    def _observe_organs(self):
        world, game = self.world, self.game
        d = world.data
        for name in FAILED:
            if name in game.extracted or game.dead:
                continue
            body = world.bodies[name]
            contacts = world.robot_contacts(name)
            p = world.organ_pos(name)
            start = world.start[name]
            displaced = math.dist(p[:2], start[:2]) > 0.042 or p[2] > start[2] + 0.040
            if contacts >= 2 and displaced:
                game.extract(name)
        for name in FAILED:
            if name not in game.extracted or name in game.disposed or game.dead:
                continue
            p = world.organ_pos(name)
            free = world.robot_contacts(name) == 0
            lin, ang = world.organ_speed()[name]
            good = inside_disk(p[:2], WASTE, WASTE_GRADE_RADIUS) and free and p[2] < WASTE_DEPTH_Z
            if self.dwells[name].update(good) and good:
                game.dispose(name)
        for name, anatomy in DONORS.items():
            if name in game.seated or game.dead:
                continue
            body = world.bodies[name]
            p = world.organ_pos(name)
            target = SOCKETS[anatomy]
            free = world.robot_contacts(name) == 0
            lin, ang = world.organ_speed()[name]
            zaxis = d.xmat[body].reshape(3, 3)[:, 2]
            in_socket_draw = inside_disk(p[:2], target, SOCKET_ENTRY_RADIUS)
            # Record the fastest free downward motion inside the insertion collar.
            vz = float(d.qvel[world.dadr[name] + 2])
            if in_socket_draw and free and -vz > self.entry_speed[name]:
                self.entry_speed[name] = -vz
            good = (inside_disk(p[:2], target, SEAT_RADIUS) and SEAT_Z_MIN < p[2] < SEAT_Z_MAX and
                    free and upright(zaxis, UPRIGHT_MIN) and resting((lin, 0, 0), (0, 0, ang)))
            if self.dwells[name].update(good) and good and name not in game.seated:
                game.seat(name, p[:2], self.entry_speed[name])
        if game.dead or game.timed_out:
            return

    def step(self):
        for _ in range(SUBSTEPS):
            __import__("mujoco").mj_step(self.world.model, self.world.data)
        self.game.tick += 1
        if not self.game.retractor_locked:
            if self.game.lock_retractor(self.world.retractor_extension()):
                self.world.engage_ratchet()
        self._observe_organs()
        self.game.finish_step()

    def result(self):
        g = self.game
        return {"completed": g.completed, "timed_out": g.timed_out, "seconds": g.seconds,
                "source_score": g.source_score,
                "start": {**self.world.start, "reserve": round(g.start_reserve, 3)},
                "events": g.events,
                "notes": f"blood reserve {g.reserve:.1f}/{g.start_reserve:.1f}; seated {len(g.seated)}/2; disposed {len(g.disposed)}/2"}

    def close(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *error):
        self.close()


def run(plan, seed, rules_off=(), observer=None):
    """Play one trial. `plan` is a callable(episode) generator or a name in policies.plans."""
    with Episode(seed, rules_off) as ep:
        if callable(plan):
            moves = plan(ep)
        else:
            from policies import plans
            moves = getattr(plans, plan)(ep)
        while not ep.game.over:
            next(moves, None)
            ep.step()
            if observer:
                observer(ep)
        return ep.result()
