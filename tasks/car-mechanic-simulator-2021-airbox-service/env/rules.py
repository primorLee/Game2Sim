"""Game-derived dependency and order-condition checks; score separate."""
MINIMUM=80
DEADLINE=420
OFFER_DEADLINE=30
GOALS={"unlock_left","unlock_right","lid_parked","old_removed","spare_installed",
       "lid_installed","lock_left","lock_right","order_complete","order_accepted","filter_examined","hood_opened","hood_closed_after_service"}

class Game:
    def __init__(self, rules_off=()):
        self.off=set(rules_off)
        self.locked={"left":True,"right":True}
        self.events=[]
        self.goals=set()
        self.t=0.
        self.completed=False
        self.timed_out=False
        self.order_accepted=False
        self.filter_examined=False
        self.credits=100
        self.labor_reward=120

    def emit(self,event,**extra):
        self.events.append({"t":round(self.t,4),"event":event,**extra})
        if event in GOALS:self.goals.add(event)

    def latch(self,slot,cover_installed):
        if self.locked[slot]:
            self.locked[slot]=False
            self.emit("unlock_"+slot)
            return True
        if not cover_installed:
            self.emit("cannot_lock_open_housing",clip=slot)
            return False
        self.locked[slot]=True
        self.emit("lock_"+slot)
        return True

    def accept(self):
        if not self.order_accepted:
            self.order_accepted=True
            self.emit("order_accepted")
    def examine(self,condition,ray_hit):
        if ray_hit and self.order_accepted and not self.filter_examined:
            self.filter_examined=True
            self.emit("filter_examined",condition=condition,physical_camera_ray_hit=ray_hit)
    def submit(self,condition,closed):
        if self.completed or self.timed_out:return
        if not(self.order_accepted and self.filter_examined):
            self.emit("incomplete_assembly_submission")
            return
        if condition is None or ((not closed or not all(self.locked.values())) and "job_assembly" not in self.off):
            self.emit("incomplete_assembly_submission")
            return
        if condition<MINIMUM and "job_minimum" not in self.off:
            self.emit("under_condition_submission",condition=condition,minimum=MINIMUM)
            return
        self.completed=True
        self.credits+=self.labor_reward
        self.emit("order_complete",condition=condition,labor_credit=self.labor_reward,credits=self.credits)

    @property
    def score(self):return 100*len(self.goals)/len(GOALS)

    def tick(self,t):
        self.t=t
        if not self.order_accepted and t>=OFFER_DEADLINE:
            self.timed_out=True
            self.emit("benchmark_timeout",seconds=OFFER_DEADLINE,clock="normal_order_offer")
        elif t>=DEADLINE and not self.completed:
            self.timed_out=True
            self.emit("benchmark_timeout",seconds=DEADLINE,clock="benchmark_service_clock")
