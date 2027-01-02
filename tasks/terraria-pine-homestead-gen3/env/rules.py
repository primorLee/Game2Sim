from env.parts import parts,stock
class Game:
    def __init__(self,seed,off=()):
        self.wood=57
        self.gel=1
        self.limit='wood_budget' not in off
        self.layout=stock(seed)
        self.start=dict(wood=57,gel=1,source=self.layout)
        self.terminal=''
        self.events=[]
        self.paid=set()
        self.installed=set()
        self.pushed=self.ignited=False
    @property
    def lit(self):return self.ignited and "torch" in self.installed
    def event(self,t,name,**props):self.events.append(dict(t=round(float(t),4),event=name,**props))
    def finish(self,t,result):
        if not self.terminal:
            self.terminal=result
            self.event(t,result,wood=self.wood)
    def lift(self,t,k):
        if k in self.paid or self.terminal:return
        p=parts[k]
        if k.startswith('rear') or k in ('chair','door','table'):
            if not self.pushed:self.finish(t,'need_bench');return
        if self.limit and self.wood<p.cost:
            self.event(t,'denied',item=k,available=self.wood,need=p.cost)
            self.finish(t,'out_of_wood')
            return
        self.paid.add(k)
        self.wood-=p.cost
        if k=='torch':self.gel-=1
        self.event(t,'lift',item=k,wood=self.wood,gel=self.gel)
    def place(self,t,k,ok):
        if ok and k not in self.installed:
            self.installed.add(k)
            self.event(t,'install',item=k)
        if not ok and k in self.installed:
            self.installed.discard(k)
            self.event(t,'remove',item=k)

    def missing(self):
        return sorted(set(parts)-self.installed-{'table'})+([] if self.lit else ['flame'])+([] if self.pushed else ['push'])
    def check(self,t):
        self.event(t,'inspect',missing=self.missing())
        self.finish(t,'incomplete' if self.missing() else 'built')

