"""The retainer physically overlaps the failed sleeve until the release switch is pushed."""

from env.arm import FINGERS, Arm
from env.layout import HEIGHT, SIZE


class Station(Arm):
    output_key = "power"

    def control(self, name, color):
        x, y = self.scene[name]
        z = HEIGHT[name]
        self.key_tops[name] = z
        size = (0.021, 0.032, 0.012) if name == "unlatch" else (0.028, 0.028, 0.012)
        actuator = self.slide((x, y, z - 0.006), size, (0, 0, -1), color, 0.036)
        self.buttons[name] = actuator
        self.block(
            (x, y, (z - 0.024) * 0.5),
            (size[0] + 0.006, size[1] + 0.004, z - 0.024),
            (0.11, 0.15, 0.18, 1),
        )
        self.b.setJointMotorControl2(
            actuator, 0, self.b.POSITION_CONTROL, 0, force=3.4, positionGain=0.18
        )
        self.keys[name] = False

    def build(self):
        scene = self.scene
        self.control("unlatch", (0.83, 0.8, 0.73, 1))
        self.control("power", (0.15, 0.18, 0.19, 1))
        # The rim has an opening around the active case switch.
        for x in (0.235, 0.731):
            self.block((x, 0.032, 0.038), (0.012, 0.28, 0.076))
        self.block((0.483, 0.170, 0.038), (0.508, 0.012, 0.076))
        for x, length in ((0.408, 0.356), (0.686, 0.098)):
            self.block((x, -0.107, 0.038), (length, 0.039, 0.076))
        self.block((0.322, 0.023, 0.031), (0.113, 0.119, 0.062))
        self.block((0.672, 0.041, 0.026), (0.078, 0.19, 0.052))
        self.block((0.485, 0.127, 0.016), (0.183, 0.038, 0.032))
        socket = scene["socket"]
        self.payload("faulty", (*socket, 0.0355), SIZE, (0.66, 0.2, 0.12, 1), 0.065)
        for i, chip in enumerate(scene["spares"]):
            self.payload(str(i), (*chip["at"], 0.0355), SIZE, (0.12, 0.48, 0.23, 1), 0.065)
        # End guides leave the finger pads a clear approach at the middle.
        for x, y in [socket, scene["return"], *(part["at"] for part in scene["spares"])]:
            for side in (-1, 1):
                self.block((x + side * 0.075, y, 0.012), (0.008, 0.052, 0.024))
                self.block((x, y + side * 0.019, 0.004), (0.139, 0.006, 0.008))
        x, y = socket
        self.gate = self.slide(
            (x + 0.063, y, 0.077), (0.020, 0.032, 0.010), (1, 0, 0), (0.26, 0.25, 0.22, 1)
        )
        self.gate_motor(0.0)
        self.dwell = {k: 0 for k in self.parts}
        self.catch_pressed = False
        self.lifted = set()

    def gate_motor(self, stroke):
        self.b.setJointMotorControl2(
            self.gate, 0, self.b.POSITION_CONTROL, stroke, force=18, positionGain=0.19, maxVelocity=0.12
        )

    def evaluate(self, g):
        for name, contact in self.switches("press" in g.off):
            if name == "unlatch":
                if not g.returned:
                    self.catch_pressed = True
                    self.gate_motor(0.022)
            else:
                g.test(contact)
                return
        if self.catch_pressed and self.b.getJointState(self.gate, 0)[0] > 0.018:
            g.release()
        bad = self.parts["faulty"]
        if (
            not g.removed
            and self.b.getBasePositionAndOrientation(bad)[0][2] > 0.096
            and set(FINGERS) <= self.grip_contacts(bad)
        ):
            g.extract()
        if not g.removed:
            return
        for key, body in self.parts.items():
            if key != "faulty" and key not in self.lifted:
                if self.b.getBasePositionAndOrientation(body)[0][2] < 0.096 or not set(
                    FINGERS
                ) <= self.grip_contacts(body):
                    continue
                self.lifted.add(key)
                g.event("spare_lifted", module=int(key))
            goal = self.scene["return" if key == "faulty" else "socket"]
            valid = self.seated(body, goal, 0.035, 0.0045)
            self.dwell[key] = self.dwell[key] + 1 if valid else 0
        seated = next((k for k in (0, 1) if self.dwell[str(k)] >= 36), None)
        g.placement(self.dwell["faulty"] >= 36, seated)
        if seated is not None and g.returned:
            self.gate_motor(0)
            if self.b.getJointState(self.gate, 0)[0] < 0.002 and not g.latched:
                g.latched = True
                g.event("retainer_closed")
