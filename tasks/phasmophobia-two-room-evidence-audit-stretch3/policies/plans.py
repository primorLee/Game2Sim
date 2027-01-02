"""Geometry-aware physical Stretch3 investigation; paired choice only by readings."""
import math
from env.scene import STAGING_Y,ROOM_X,ROOM_Y,JOURNAL_X,JOURNAL_Y,JOURNAL_Z
from env.rules import KINDS,SIGNATURE
from env.physics import GRIP_Z,SAFE_Z,TIME_SCALE
EXT=.22
RAD=.422+EXT
def stow(m):m.arm_to(0.,SAFE_Z,"lift")
def station(m,p):
    stow(m)
    yaw=-math.pi/2 if p[0]<0 else math.pi/2
    c,s=math.cos(yaw),math.sin(yaw)
    bx=p[0]-(-.021*c+RAD*s);by=p[1]-(-.021*s-RAD*c)
    # Move to the free central lane and turn there before approaching.
    if abs(math.atan2(math.sin(yaw-m.ctrl[2]),math.cos(yaw-m.ctrl[2])))>.1:
        m.drive(0.,float(m.ctrl[1]));m.drive(0.,float(m.ctrl[1]),yaw)
    m.drive(bx,by,yaw)
def pickup(m,i):
    p=tuple(m.xyz(i)[:2]);station(m,p)
    m.arm_to(0.,GRIP_Z,"reach");m.arm_to(EXT,GRIP_Z,"reach")
    m.grip(True);m.arm_to(EXT,SAFE_Z,"lift");stow(m)
    return i in m.last_hold and m.xyz(i)[2]>.91
def align_tool(m,i,p):
    # Compensate measured wrist/tool settling by actual mobile base motion.
    for _ in range(2):
        d=m.np.asarray(p)-m.xyz(i)[:2]
        if m.np.linalg.norm(d)<.018:break
        target=m.base+d;m.drive(float(target[0]),float(target[1]),m.ctrl[2])
def survey(m,room):
    p=(ROOM_X[room],ROOM_Y[0]);station(m,p);m.arm_to(EXT,SAFE_Z,"reach")
    m.arm_to(EXT,.97,"scan");align_tool(m,0,p);m.arm_to(EXT,.97,"scan")
    m.arm_to(EXT,SAFE_Z,"lift");stow(m)
    return room in m.rule.survey
def place(m,i,p):
    station(m,p);m.arm_to(EXT,SAFE_Z,"reach");align_tool(m,i,p)
    # Lower while the actual rigid tool's lower face can reach the support.
    m.arm_to(EXT,GRIP_Z,"place");m.grip(False);m.wait(.5)
    m.arm_to(0.,GRIP_Z,"reach");stow(m)
    return m.rule.deployed.get(i)==("A" if p[0]<0 else "B")
def press_journal(m,choice):
    y=JOURNAL_Y[KINDS.index(choice)]
    p=(JOURNAL_X-.08,y);station(m,p)
    m.arm_to(EXT,JOURNAL_Z,"reach");m.grip(True)
    # Physical contact and real spring travel, never setting selection.
    for ext in (.225,.230,.235,.240,.245,.250,.255,.260,.265,.270,.275,.280,.285,.288,.291,.294,.297,.300):
        m.arm_to(ext,JOURNAL_Z,"press")
        if m.rule.journal_selected==choice:break
    m.arm_to(EXT,JOURNAL_Z,"reach");m.grip(False);stow(m)
    return m.rule.journal_selected==choice
def workflow(m,prefer_cold):
    if not pickup(m,0):return
    if not all(survey(m,r) for r in ("A","B")):return
    reads=m.journal()["survey_c"];room=(min if prefer_cold else max)(reads,key=reads.get)
    if not place(m,0,(ROOM_X[room],ROOM_Y[0])):return
    for i in (1,2):
        if not pickup(m,i) or not place(m,i,(ROOM_X[room],ROOM_Y[i])):return
    m.drive(0,.65);m.wait(3.*TIME_SCALE)
    ev=m.journal()["evidence"]
    pred=next((k for k,v in SIGNATURE.items() if tuple(ev.get(n) for n in INSTRUMENTS)==v),"Shade")
    if not press_journal(m,pred):return
    m.rule.submit(pred)
def colder_room(m):workflow(m,True)
def warmer_room(m):workflow(m,False)
def guess(m):m.rule.submit("Shade")
def nothing(m):
    while not m.rule.over:m.wait(6.)
from env.rules import INSTRUMENTS
