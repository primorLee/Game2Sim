"""Report observed edges, including transient failures between two motor setpoints."""

from math import dist, hypot

from env.detect import Dwell, angle, beyond_door, escaped, in_exit, over_bed, seated
from env.fixtures import BASIN_Z, BODIES, INDEX, PLINTH_Z
from env.layout import near_rect, wall_segments
from env.robot import BASE_START, BED_START, CRATE_COLUMN
from env.robot import pads as finger_slice
from env.rules import BASINS, EXITS, GATES, GEMS, PLATES, ROBOTS


class Detectors:
    def __init__(self, layout, game):
        self.game = game
        self.s = layout["stations"]
        self.pools = layout["pools"]
        self.walls = list(wall_segments(layout))
        self.door = layout["doors"]["gate_a"]
        self.gem_times = [[Dwell(), Dwell()] for _ in GEMS]
        self.carriers = [None] * len(GEMS)
        self.delivered = set()
        self.rest = [Dwell() for _ in GEMS]
        self.crate_time, self.exit_time = Dwell(), Dwell()
        self.active = set()
        self.closed_at = {}
        self.was_open = dict(game.open)
        self.arrived = dict.fromkeys(GATES, "closed")
        self.angle = -45.0
        self.above = [False, False]
        self.entered = [False, False]

    def _hands(self, w):
        g, dt = self.game, w.dt
        threshold = g.number["finger_contact"]
        for i, (name, basin) in enumerate(zip(GEMS, BASINS)):
            pose, pads = w.poses[i], w.forces[i, :BASE_START]
            h = float(pose[2]) - PLINTH_Z
            for j, robot in enumerate(ROBOTS):
                forces = pads[finger_slice(j)]
                grip = min(forces) > threshold
                high = h >= g.number["gem_lift"] and grip
                dwell = self.gem_times[i][j].sample(high, dt)
                if high and (
                    dwell == dt
                    or dwell >= g.number["gem_hold_s"]
                    and self.carriers[i] != j
                ):
                    g.happen(
                        "lift",
                        gem=name,
                        robot=robot,
                        height=round(h, 6),
                        dwell=dwell,
                        fingers_N=[round(float(v), 3) for v in forces],
                    )
                    if g.over:
                        return
                    if dwell >= g.number["gem_hold_s"]:
                        self.carriers[i] = j
                if self.carriers[i] == j and not grip:
                    # A valid lift must continue all the way to this particular
                    # tray. A throw into it or a drop en route cannot qualify.
                    self.carriers[i] = None
                    if over_bed(pose, self.s[basin], g.number["release_gap"]):
                        self.delivered.add(name)
                        g.tell(
                            "gem_released",
                            gem=name,
                            robot=robot,
                            basin=basin,
                            gap_mm=round(1000 * (float(pose[2]) - BASIN_Z), 3),
                        )
            if name not in self.delivered:
                continue
            centre = self.s[basin]
            support = float(w.forces[i, BED_START + i])
            stable = seated(pose, w.vel[i], centre, pads, support, g.number)
            dwell = self.rest[i].sample(stable, dt)
            if dwell >= g.number["settle_s"] and name not in g.gems:
                g.happen(
                    "deposit",
                    gem=name,
                    basin=basin,
                    dwell=dwell,
                    error_mm=round(1000 * dist(pose[:2], centre), 3),
                    bed_N=round(support, 4),
                    pad_N=round(float(max(pads)), 4),
                    speed_mm_s=round(1000 * hypot(*w.vel[i, :3]), 4),
                )
            if not stable and name in g.gems:
                g.happen("displaced", gem=name, basin=basin)
            if not over_bed(pose, centre, g.number["release_gap"]):
                self.delivered.remove(name)

    def _switches(self, w):
        g = self.game
        for name in PLATES:
            i = INDEX[name]
            travel = -float(w.poses[i, 2])
            scale = name == PLATES[2]
            load = travel * g.number["scale_k" if scale else "plate_k"]
            down = load >= g.number["crate_contact" if scale else "plate_force"]
            if not scale and down == (name in g.pressed):
                continue
            crate = (
                scale
                and w.forces[i, CRATE_COLUMN] > g.number["crate_contact"]
                and (
                    dist(w.poses[INDEX["stone_crate"], :2], self.s[name])
                    < g.number["crate_offset"]
                    and hypot(*w.vel[INDEX["stone_crate"], :3])
                    < g.number["crate_speed"]
                )
            )
            dwell = (
                self.crate_time.sample(
                    down and (crate or "crate_holds_plate" in g.off), w.dt
                )
                if scale
                else 0.0
            )
            g.happen(
                "plate",
                plate=name,
                force=load,
                stroke_mm=round(travel * 1000, 3),
                dwell=dwell,
                crate=bool(crate),
                contact_N=[
                    round(float(x), 2) for x in w.forces[i, BASE_START:BED_START]
                ],
            )
        self.angle = angle(w.poses[INDEX["temple_lever"]], w.poses[INDEX["handle"]])
        g.happen("hinge", angle=round(self.angle, 5))
        w.actuate(g)
        for name in GATES:
            z = float(w.poses[INDEX[name], 2]) - 0.003
            if g.open[name] != self.was_open[name]:
                self.was_open[name] = g.open[name]
                if g.open[name]:
                    self.closed_at.pop(name, None)
                else:
                    self.closed_at[name] = g.seconds
            state = (
                "closed"
                if z <= 0.005
                else "open"
                if z >= g.number["gate_travel"] - 0.005
                else "moving"
            )
            if state != "moving" and self.arrived[name] != state and not g.over:
                self.arrived[name] = state
                g.tell("gate_" + state, gate=name, height=round(z, 5))
            if (
                name in self.closed_at
                and z > 0.018
                and g.seconds - self.closed_at[name] > g.number["gate_close_s"] + 0.15
            ):
                g.happen("gate_wedged", gate=name, height=round(z, 4))

    def step(self, w):
        g = self.game
        g.tick(w.dt)
        if g.over:
            return True
        for i in range(len(GEMS) + 1):
            if escaped(*w.poses[i, :3], self.walls):
                g.happen("through_a_wall", body=BODIES[i])
        self._hands(w)
        if g.over:
            return True
        self._switches(w)
        if g.over:
            return True
        for i, robot in enumerate(ROBOTS):
            x, y = w.robots[i].base_xy()
            if escaped(x, y, 0.0, self.walls):
                g.happen("through_a_wall", body=robot)
            for name, rect in self.pools.items():
                key = (robot, name)
                if near_rect(x, y, rect):
                    if key not in self.active:
                        self.active.add(key)
                        g.happen("pool", robot=robot, pool=name)
                else:
                    self.active.discard(key)
            if g.over:
                return True
            # Count an approach through the actual opening, never a parallel
            # crossing through the sump followed by a sideways move.
            if x < self.door[0]:
                self.above[i] = False
            elif x <= self.door[0] + 0.08 and abs(y - self.door[1]) < self.door[2] / 2:
                self.above[i] = True
            if (
                self.above[i]
                and robot not in g.crossed
                and beyond_door(x, y, self.door)
            ):
                g.happen("passed_a", robot=robot)
            inside = in_exit(x, y, self.s[EXITS[i]])
            if inside != self.entered[i]:
                self.entered[i] = inside
                g.tell("exit_entered" if inside else "exit_left", robot=robot)
        dwell = self.exit_time.sample(
            all(self.entered) and len(g.gems) == len(GEMS), w.dt
        )
        if dwell > 0:
            g.happen("both_inside", dwell=dwell)
        return g.over
