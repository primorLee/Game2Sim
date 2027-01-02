"""Native radial TIAGo policy with measured physical horizontal insertion."""
import math
from env.scene import ROOM_X,ROOM_Y,JOURNAL_X,JOURNAL_Y,JOURNAL_Z
from env.rules import KINDS,SIGNATURE,INSTRUMENTS
from env.physics import TIME_SCALE,RAD,SAFE_Z,GRIP_Z,STOW_RAD
EXT=.22
INSERT_DEPTH=0.0
def station(m,p):
    m.arm_to(0.,SAFE_Z,"lift")
    yaw=math.pi if p[0]<-1 else 0. if p[0]>1 else math.pi/2
    c,s=math.cos(yaw),math.sin(yaw)
    bx,by=float(p[0]-RAD*c),float(p[1]-RAD*s)
    if abs(math.atan2(math.sin(yaw-m.ctrl[2]),math.cos(yaw-m.ctrl[2])))>.1:
        m.drive(0.,float(m.ctrl[1]));m.drive(0.,float(m.ctrl[1]),yaw)
    m.drive(bx,by,yaw)
def held(m,i):return i in m.last_hold and m.xyz(i)[2]>.905
def secure(m,i):
    if held(m,i):return True
    if m.xyz(i)[2]>.905 and m.np.linalg.norm(m.xyz(i)-m.data.site_xpos[m.tcp])<.13:
        m.wait(.24)
        if held(m,i):return True
        m.grip(True)
    return held(m,i)
def pickup(m,i,depth=INSERT_DEPTH):
    p=m.xyz(i)[:2].copy()
    yaw=math.pi if p[0]<0 else 0.
    direction=m.np.array([math.cos(yaw),math.sin(yaw)])
    lateral=m.np.array([-direction[1],direction[0]])
    # Lower to working height with the finite jaws outside the object;
    # horizontal insertion is a physically measured native base maneuver.
    station(m,p-.155*direction);m.arm_to(EXT,GRIP_Z,"reach")
    def align(target,side_only=False):
        tcp=m.data.site_xpos[m.tcp,:2].copy();delta=target-tcp
        if side_only:delta=lateral*float(delta@lateral)
        goal=m.base+delta;m.drive(float(goal[0]),float(goal[1]),yaw)
    align(p-.115*direction)
    for _ in range(2):
        error=float((p-m.data.site_xpos[m.tcp,:2])@lateral)
        if abs(error)<.0012:break
        align(p,True)
    align(p+depth*direction);m.grip(True);m.wait(.20)
    m.arm_to(EXT,SAFE_Z,"lift")
    return secure(m,i)
def carry(m,i,p):
    # Keep the loaded arm at the same level native posture; move the base
    # out to the clear central lane before changing longitudinal position/yaw.
    if not secure(m,i):return False
    side=-1 if m.ctrl[0]<0 else 1;targetside=-1 if p[0]<0 else 1
    yaw=0. if targetside>0 else math.pi
    m.drive(.40*side,float(m.ctrl[1]),m.ctrl[2])
    if not secure(m,i):return False
    if side!=targetside:
        m.drive(0.,float(m.ctrl[1]),m.ctrl[2]);m.drive(0.,float(m.ctrl[1]),yaw)
        if not secure(m,i):return False
    delta=m.xyz(i)[:2]-m.base
    m.drive(.40*targetside,float(p[1]-delta[1]),yaw)
    if not secure(m,i):return False
    for _ in range(3):
        d=m.np.asarray(p)-m.xyz(i)[:2]
        if m.np.linalg.norm(d)<.012:break
        target=m.base+d
        if not(-.95<=target[0]<=.95 and -2.2<=target[1]<=1.85):return False
        m.drive(float(target[0]),float(target[1]),yaw)
        if not secure(m,i):return False
    return True
def survey(m,r):
    p=(ROOM_X[r],ROOM_Y[0])
    if not carry(m,0,p):return False
    for _ in range(3):
        z=float(m.xyz(0)[2])
        if .89<z<1.035:break
        goal=float(m.arm_target[1]+max(-.02,min(.02,.99-z)));m.arm_to(EXT,goal,"scan")
        if not secure(m,0):return False
    m.advance(m.ctrl,.4*TIME_SCALE,"scan",(p[0],p[1]),"wrist")
    return r in m.rule.survey and secure(m,0)
def place(m,i,p):
    if not carry(m,i,p):return False
    # Release from a small physical hover instead of squeezing a held
    # lightweight tool against a hard shelf. Actual gravity and support
    # contacts settle the released tool; no pose assignment.
    for _ in range(6):
        rot=m.data.xmat[m.cartons[i]].reshape(3,3);halfz=float(m.np.abs(rot[2])@m.np.array([.047,.032,.047]))
        clearance=float(m.xyz(i)[2]-halfz-.830)
        if clearance<=.014:break
        goal=max(.765,float(m.arm_target[1]-min(.015,max(0.,clearance-.012))))
        m.arm_to(EXT,goal,"place")
    m.grip(False);m.wait(.6*TIME_SCALE)
    m.arm_to(EXT,SAFE_Z,"lift")
    m.drive(.40*(-1 if p[0]<0 else 1),float(m.ctrl[1]));m.home()
    return m.rule.deployed.get(i)==("A" if p[0]<0 else "B")
def press_journal(m,choice):
    y=JOURNAL_Y[KINDS.index(choice)];station(m,(1.245,y));m.arm_to(EXT,JOURNAL_Z,"reach");m.grip(True)
    for delta in (.010,.015,.020,.025,.030,.035,.040,.045,.050):
        m.arm_to(EXT+delta*.22/(RAD-STOW_RAD),JOURNAL_Z,"press")
        if m.rule.journal_selected==choice:break
    m.arm_to(EXT,JOURNAL_Z,"reach");m.grip(False);m.home()
    return m.rule.journal_selected==choice
def workflow(m,prefer_cold):
    from policies.physical_lookahead import choose_depth,begin_live_segment,end_live_segment
    # Before any temperature/identity deduction, test only mechanical
    # reach/retention for both physically possible temperature-survey paths.
    def survey_segment(r,depth):
        return pickup(r,0,depth) and all(survey(r,n) for n in ("A","B"))
    def finish_temperature(r,room):
        return place(r,0,(ROOM_X[room],ROOM_Y[0]))
    d=choose_depth(m,0,survey_segment,post_branches=(lambda r:finish_temperature(r,"A"),lambda r:finish_temperature(r,"B")),route=("both-surveys",ROOM_X["A"],ROOM_X["B"],ROOM_Y[0]))
    if d is None:return
    begin_live_segment(m)
    if not survey_segment(m,d):end_live_segment(m,0,False);return
    reads=m.journal()["survey_c"];room=(min if prefer_cold else max)(reads,key=reads.get)
    ok=finish_temperature(m,room);end_live_segment(m,0,ok)
    if not ok:return
    for i in (1,2):
        def segment(r,depth):return pickup(r,i,depth) and place(r,i,(ROOM_X[room],ROOM_Y[i]))
        d=choose_depth(m,i,segment,route=("physical-placement",ROOM_X[room],ROOM_Y[i]))
        if d is None:return
        begin_live_segment(m);ok=segment(m,d);end_live_segment(m,i,ok)
        if not ok:return
    m.drive(0,.65);m.wait(3.*TIME_SCALE)
    ev=m.journal()["evidence"];pred=next((k for k,v in SIGNATURE.items() if tuple(ev.get(n) for n in INSTRUMENTS)==v),"Shade")
    if not press_journal(m,pred):return
    m.rule.submit(pred)
def colder_room(m):workflow(m,True)
def warmer_room(m):workflow(m,False)
def guess(m):m.rule.submit("Shade")
def nothing(m):
    while not m.rule.over:m.wait(6.)
