"""Paired policies share all physical motion, differing only in room choice."""
from env.scene import STAGING_Y,ROOM_X,ROOM_Y,JOURNAL_X,JOURNAL_Y,JOURNAL_Z
from env.physics import GRIP_Z, SAFE_Z, STOW
from env.rules import SIGNATURE,KINDS
def at(m,p,z,act):
 if not m.rule.over:m.arm_to(p[0]-m.ctrl[0],p[1]-m.ctrl[1],z,act)
def stow(m):m.arm_to(*STOW,"lift")
def station(m,p):
 stow(m);m.drive(-.79 if p[0]<0 else .79,p[1])
def pickup(m,p):
 station(m,p);pre=(p[0]+(.16 if p[0]<0 else -.16),p[1]);at(m,pre,SAFE_Z,"reach");at(m,pre,GRIP_Z,"reach");at(m,p,GRIP_Z,"reach");m.grip(True);at(m,p,SAFE_Z,"lift");stow(m)
def place(m,p):
 station(m,p)
 sign=-1 if p[0]<0 else 1
 target=(p[0]-.022*sign,p[1])
 pre=(target[0]-.16*sign,target[1])
 at(m,target,SAFE_Z,"reach");at(m,target,GRIP_Z,"place");m.grip(False);m.wait(.35)
 at(m,pre,GRIP_Z,"reach");at(m,pre,SAFE_Z,"lift");stow(m)
def hint(m,i):return (-1.4,STAGING_Y[m.manifest.index(i)])
def survey(m,room):
 p=(ROOM_X[room],ROOM_Y[0]);station(m,p);at(m,p,SAFE_Z,"reach");at(m,p,.97,"scan")
 at(m,p,.97,"scan");at(m,p,SAFE_Z,"lift");stow(m)
def journal_press(m,choice):
 y=JOURNAL_Y[KINDS.index(choice)]
 station(m,(JOURNAL_X,y));m.grip(True)
 at(m,(1.24,y),JOURNAL_Z,'reach')
 for x in (1.276,1.280,1.282):
  at(m,(x,y),JOURNAL_Z,'press')
  if m.journal()['selected']==choice:break
 at(m,(1.24,y),JOURNAL_Z,'reach');stow(m);m.grip(False)
def workflow(m,prefer_cold):
 pickup(m,hint(m,0))
 for room in ("A","B"):survey(m,room)
 reads=m.journal()["survey_c"]
 room=(min if prefer_cold else max)(reads,key=reads.get)
 place(m,(ROOM_X[room],ROOM_Y[0]))
 for i in (1,2):
  pickup(m,hint(m,i));place(m,(ROOM_X[room],ROOM_Y[i]))
 m.drive(0,.65);m.wait(3.0)
 ev=m.journal()["evidence"]
 predicted=next((k for k,v in SIGNATURE.items() if tuple(ev.get(n) for n in ("thermometer","emf","book"))==v),"Shade")
 journal_press(m,predicted)
 m.rule.submit(predicted)
def colder_room(m):workflow(m,True)
def warmer_room(m):workflow(m,False)
def guess(m):m.rule.submit("Shade")
def nothing(m):
 while not m.rule.over:m.wait(6.)
