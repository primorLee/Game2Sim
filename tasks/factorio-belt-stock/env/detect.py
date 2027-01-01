"""A physical feed cradle and two spring-return recipe keys."""
from env.arm import Arm, FINGERS
from env.layout import SIZE


class Station(Arm):
    output_key="belt"

    def build(self):
        self.button("gear",(.98,.55,.13,1))
        self.button("belt",(.08,.68,.56,1))
        self.handled=set()
        self.dwell={}
        for i,xy in enumerate(self.scene["ore"]):
            name=f"ore_{i}"
            self.payload(name,(*xy,SIZE[2]/2+.0005),SIZE,(.44,.37,.31,1),.073)
            self.dwell[name]=0
        x,y=self.scene["feed"]
        for sign in (-1,1):
            self.block((x+sign*.054,y,.009),(.009,.115,.018))
            self.block((x,y+sign*.054,.009),(.1,.009,.018))

    def evaluate(self,g):
        g.advance()
        if g.outcome!="playing":return
        for name,body in list(self.parts.items()):
            xyz,_=self.b.getBasePositionAndOrientation(body)
            if xyz[2]>.10 and name not in self.handled and set(FINGERS)<=self.grip_contacts(body):
                self.handled.add(name)
                g.event("lifted",ore=name)
            if name not in self.handled:continue
            valid=self.seated(body,self.scene["feed"],SIZE[2]/2,.016)
            self.dwell[name]=self.dwell[name]+1 if valid else 0
            if self.dwell[name]>=36:
                # The accepted input enters the machine's stock. It is never reused.
                g.load(name)
                self.b.removeBody(self.parts.pop(name))
        for key,contact in self.switches("press" in g.off):
            g.request(key,contact)
