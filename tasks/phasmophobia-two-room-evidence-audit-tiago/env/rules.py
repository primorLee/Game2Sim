"""Finite fictional evidence model for the scoped investigation."""
from dataclasses import dataclass,field
import random
KINDS=("Shade","Myling","Revenant")
INSTRUMENTS=("thermometer","emf","book")
SIGNATURE={"Shade":(-5.2,5,True),"Myling":(1.4,5,True),"Revenant":(-5.2,2,True)}
TIME_LIMIT=165.
def case(seed):
 r=random.Random(seed+6523)
 return r.choice(("A","B")),r.choice(KINDS)
@dataclass
class Investigation:
 seed:int
 rules_off:tuple=()
 time_scale:float=1.0
 seconds:float=0.
 complete:bool=False
 timed_out:bool=False
 over:bool=False
 survey:dict=field(default_factory=dict)
 deployed:dict=field(default_factory=dict)
 evidence:dict=field(default_factory=dict)
 events:list=field(default_factory=list)
 guess_value:str=""
 journal_selected:str=""
 dwell:float=0.
 def __post_init__(self):
  self.active,self.ghost=case(self.seed)
 def record(self,event,**kw):
  self.events.append({"t":round(self.seconds,3),"event":event,**kw})
 def sample(self,room):
  if self.over or room in self.survey:return
  r=random.Random(self.seed*101+ord(room))
  temp=round((6 if room==self.active else 17)+r.uniform(-.45,.45),2)
  self.survey[room]=temp
  self.record("survey_sample",room=room,celsius=temp,scored_subgoal=True)
 def place(self,i,room):
  if not self.over and self.deployed.get(i)!=room:
   self.deployed[i]=room;self.evidence.pop(INSTRUMENTS[i],None);self.dwell=0.
   self.record("instrument_deployed",instrument=INSTRUMENTS[i],room=room,scored_subgoal=True)
 def clear(self,i):
  if i in self.deployed:
   del self.deployed[i];self.evidence.pop(INSTRUMENTS[i],None);self.dwell=0.
   self.record("instrument_removed",instrument=INSTRUMENTS[i])
 def tick(self,t):
  if self.over:return
  self.seconds=t
  if t>=TIME_LIMIT*self.time_scale:
   self.timed_out=self.over=True;self.record("investigation_timeout")
 def collect(self,elapsed,base_x):
  if self.over:return
  if len(self.deployed)!=3 or len(set(self.deployed.values()))!=1 or abs(base_x)>.4:
   self.dwell=0.;return
  room=next(iter(self.deployed.values()))
  if room!=self.active and "local_evidence" not in self.rules_off:
   self.dwell=0.;return
  self.dwell+=elapsed
  for i,(name,value) in enumerate(zip(INSTRUMENTS,SIGNATURE[self.ghost])):
   if self.dwell>=(.7+.7*i)*self.time_scale and name not in self.evidence:
    self.evidence[name]=value;self.record("evidence_observed",instrument=name,reading=value,room=room,scored_subgoal=True)
 def mark_journal(self,choice):
  if self.over or choice not in KINDS:return
  if self.journal_selected!=choice:
   self.journal_selected=choice;self.record("journal_selected",choice=choice)
 def submit(self,guess):
  if self.over:return
  self.guess_value=guess;checked=set(self.survey)=={"A","B"} and len(self.evidence)==3
  selected=self.journal_selected==guess or "journal_press" in self.rules_off
  if guess==self.ghost and selected and (checked or "require_evidence" in self.rules_off):
   if not checked:self.record("uncorroborated_credit")
   if self.journal_selected!=guess:self.record("unpressed_credit")
   self.complete=True
  self.over=True;self.record("identified" if self.complete else "unsolved",guess=guess,corroborated=checked,journal_confirmed=self.journal_selected==guess)
 def stop(self):
  if not self.over:self.over=True;self.record("stopped")
