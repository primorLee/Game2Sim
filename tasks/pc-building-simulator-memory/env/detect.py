"""The retainer physically overlaps the failed sleeve until the release switch is pushed."""
from env.arm import Arm, FINGERS
from env.layout import SIZE


class Station(Arm):
    output_key="power"

    def build(self):
        scene=self.scene
        self.button("unlatch",(.93,.55,.14,1))
        self.button("power",(.12,.63,.53,1))
        socket=scene["socket"]
        self.payload("faulty",(*socket,.0355),SIZE,(.66,.2,.12,1),.065)
        for i,chip in enumerate(scene["spares"]):
            self.payload(str(i),(*chip["at"],.0355),SIZE,(.12,.48,.23,1),.065)
        # End guides leave the finger pads a clear approach at the middle.
        for x,y in [socket, scene["return"],*(part["at"] for part in scene["spares"])]:
            for side in (-1,1):
                self.block((x+side*.075,y,.012),(.008,.052,.024))
                self.block((x,y+side*.019,.004),(.139,.006,.008))
        x,y=socket
        self.gate=self.slide((x+.063,y,.077),(.024,.041,.011),(1,0,0),(.26,.25,.22,1))
        self.gate_motor(0.)
        self.dwell={k:0 for k in self.parts}

    def gate_motor(self,stroke):
        self.b.setJointMotorControl2(self.gate,0,self.b.POSITION_CONTROL,stroke,force=18,
                                     positionGain=.19,maxVelocity=.12)

    def evaluate(self,g):
        for name,contact in self.switches("press" in g.off):
            if name=="unlatch":self.gate_motor(.032)
            else:
                g.test(contact)
                return
        if self.b.getJointState(self.gate,0)[0]>.026:
            g.release()
        bad=self.parts["faulty"]
        if not g.removed and self.b.getBasePositionAndOrientation(bad)[0][2]>.096:
            if set(FINGERS)<=self.grip_contacts(bad):g.extract()
        if not g.removed:return
        for key,body in self.parts.items():
            goal=self.scene["return" if key=="faulty" else "socket"]
            valid=self.seated(body,goal,.035,.0045)
            self.dwell[key]=self.dwell[key]+1 if valid else 0
        seated=next((k for k in (0,1) if self.dwell[str(k)]>=36),None)
        g.placement(self.dwell["faulty"]>=36,seated)
