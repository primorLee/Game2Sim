BASE_SIM_LIMIT=520
TIME_FACTOR=1.4
SIM_LIMIT=int(round(BASE_SIM_LIMIT*TIME_FACTOR))
RULES={"requested_finish","stain0_contact_required"}
class Game:
    def __init__(self,request="sage",off=()):
        if set(off)-RULES:raise ValueError("unknown rule")
        self.off=set(off);self.request=request;self.t=0.;self.events=[];self.trash=set();self.stains=set();self.paint={};self.dust_cleaned=False;self.completed=False;self.timed_out=False;self.ended=False
    def emit(self,name,**kw):
        self.events.append({"t":round(self.t,4),"event":name,**kw})
    def tick(self,t):
        self.t=t
        if t>=SIM_LIMIT and not self.ended:
            self.ended=self.timed_out=True;self.emit("timeout",clock="added_simulation_limit",time_factor=TIME_FACTOR,limit_s=SIM_LIMIT)
    def discard(self,i):
        if i not in self.trash:self.trash.add(i);self.emit("trash_collected",index=i)
    def clear(self,i):
        if i not in self.stains:self.stains.add(i);self.emit("stain_removed",index=i)
    def finish(self,i,color):
        if self.paint.get(i)!=color:self.paint[i]=color;self.emit("patch_painted",index=i,color=color)
    def clear_dust(self):
        if not self.dust_cleaned:self.dust_cleaned=True;self.emit("dust_zone_vacuumed",particles=4)
    @property
    def goals(self):
        return len(self.trash)+len(self.stains)+int(self.dust_cleaned)+sum(c==self.request or "requested_finish" in self.off for c in self.paint.values())
    @property
    def score(self):return round(self.goals*(100./11),6)
    def submit(self):
        if self.ended:return
        self.ended=True
        if len(self.trash)!=3 or len(self.stains)!=3 or len(self.paint)!=4 or not self.dust_cleaned:self.emit("incomplete_submission");return
        if "requested_finish" not in self.off and any(c!=self.request for c in self.paint.values()):self.emit("wrong_finish_submission");return
        self.completed=True;self.emit("work_order_completed")
