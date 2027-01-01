"""Pure event-driven scoring, independent of simulator."""
NUMBERS={
    "regions": (None,6,"regions","benchmark design"),
    "cells_per_region": (None,9,"samples","benchmark design"),
    "half_angle": (None,10,"degrees","geometric approximation"),
    "minimum_range": (None,.08,"m","benchmark design"),
    "maximum_range": (None,.65,"m","benchmark design"),
    "dwell": (None,.14,"s","benchmark design"),
    "grasp_height": (None,.285,"m","tray height plus clearance"),
}
RULES={"line_of_sight":"the nearest ray intersection must be the target, not an obstruction"}
CELLS=frozenset(f'dirt_{s}_{r}_{i}_{j}' for s in range(2) for r in range(3) for i in range(3) for j in range(3))
class Game:
    def __init__(self,off=()):
        if set(off)-RULES.keys():raise ValueError('unknown disabled rule')
        self.off=set(off);self.clean=set();self.zones=set();self.events=[]
        self.seconds=0.;self.score=0.;self.completed=False;self.over=False;self.timed_out=False
    def tick(self,dt):
        self.seconds+=dt
    def tell(self,event,**facts):
        self.events.append(dict(t=round(self.seconds,3),event=event,score=round(self.score,6),**facts))
    def happen(self,event,**facts):
        if self.over:return
        if event=='cell_clean':
            name=facts['cell']
            if name not in CELLS:raise ValueError('unknown sample')
            if not facts['held']:return
            if not facts['direct'] and 'line_of_sight' not in self.off:return
            if name in self.clean:return
            self.clean.add(name);self.score=100*len(self.clean)/len(CELLS)
            self.tell(event,**facts)
            zone='_'.join(name.split('_')[:3])
            if sum(c.startswith(zone+'_') for c in self.clean)==9:
                self.zones.add(zone);self.tell('region_clean',region=zone)
            self.completed=len(self.clean)==len(CELLS)
        else:self.tell(event,**facts)
    def finish(self,reason):
        self.over=True
        self.tell('completed' if self.completed else 'incomplete',reason=reason,regions=len(self.zones))
