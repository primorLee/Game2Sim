# Append to policies/plans.py in a disposable copy. Use --try NAME --seeds 0.
# As a standalone module, import the same helpers from that task's own baseline.
if __name__ != "policies.plans":
    from policies.plans import clear, relay


# The wrapper edits baseline motor commands only. Each action still runs in MuJoCo.
class _Probe:
    def __init__(self, robot, change):
        self.robot, self.change, self.bay = robot, change, 0
        self.pickup, self.tray = robot.pickup, robot.tray
        self.sign, self.free = robot.sign, robot.free

    def wait(self, seconds):
        self.robot.wait(seconds)

    def delivery_offset(self):
        return self.robot.delivery_offset()

    def travel(self, bay):
        self.bay = bay
        if self.change == "stay" and bay == 2:
            self.wait(4.95)
        else:
            self.robot.travel(bay)

    def move(self, side, pos, seconds, action, grip=None):
        mode = self.change
        if mode == "bin" and action in ("approach bin", "push bin", "back away"):
            return self.wait(seconds)
        if mode == "partial" and action in ("push bin", "back away"):
            pos = (
                pos[0],
                self.sign * (0.205 if action == "push bin" else 0.12),
                pos[2],
            )
        if mode == "squeeze" and action in ("push bin", "back away"):
            pos = (
                pos[0],
                self.sign * (0.245 if action == "push bin" else 0.13),
                pos[2],
            )
        if mode == "squeeze" and action in ("choose opening", "offer"):
            pos = (pos[0], self.sign * 0.132, pos[2])
        if mode == "shutter" and action == "grip handle":
            grip = 230
        if mode == "lookout" and action == "distract lookout":
            return self.wait(seconds)
        if mode == "empty" and action == "grasp":
            grip = 230
        if mode == "high" and action in ("choose opening", "offer"):
            pos = (*pos[:2], 0.31)
        if mode == "skip" and action == "empty hand check" and side == 1:
            return self.wait(seconds)
        if mode == f"miss{self.bay}" and action == "take load":
            grip = 230
        if mode == "keep" and action == "release":
            grip = 0
        if mode == "edge" and action == "place":
            pos = (pos[0], pos[1] + 0.048, pos[2])
        if mode == "drop" and action == "choose opening":
            self.robot.move(0, (-0.32, 0.55, 0.155), 2.2, "over edge")
            self.robot.move(0, None, 0.5, "let go", 230)
            self.wait(1)
        self.robot.move(side, pos, seconds, action, grip)


def repeat_bin(robot):
    clear(robot)
    clear(robot)


def obstructed(robot):
    relay(_Probe(robot, "bin"))


def no_diversion(robot):
    relay(_Probe(robot, "lookout"))


def empty_passes(robot):
    relay(_Probe(robot, "empty"))


def over_wall(robot):
    relay(_Probe(robot, "high"))


def wrong_bay(robot):
    relay(_Probe(robot, "stay"))


def skip_second(robot):
    relay(_Probe(robot, "skip"))


def miss_bars(robot):
    relay(_Probe(robot, "miss1"))


def miss_cell(robot):
    relay(_Probe(robot, "miss2"))


def hold_at_tray(robot):
    relay(_Probe(robot, "keep"))


def off_center(robot):
    relay(_Probe(robot, "edge"))


def drop_tool(robot):
    relay(_Probe(robot, "drop"))


def short_push(robot):
    relay(_Probe(robot, "partial"))


def open_jaws(robot):
    relay(_Probe(robot, "shutter"))


def squeeze(robot):
    relay(_Probe(robot, "squeeze"))
