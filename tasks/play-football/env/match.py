import numpy as np
import mujoco as mj
from .rules import X,Y,R,BAR,POST,crossing
from policies.plans import unit,norm,decide

DT=.02
def ball_model():
    frame=''
    for side in (-1,1):
        x=side*(X+.035)
        for y in (-POST-.035,POST+.035):
            frame+=f'<geom type="capsule" size=".035" fromto="{x} {y} 0 {x} {y} {BAR}"/>'
        frame+=f'<geom type="capsule" size=".035" fromto="{x} -1.185 1.185 {x} 1.185 1.185"/>'
    xml=f'''<mujoco><option timestep=".004"/><worldbody>
    <geom type="plane" size="6 4 .1" friction=".8 .003 .001"/>
    {frame}<body name="ball" pos="0 0 .11"><freejoint/>
    <geom type="sphere" size=".11" mass=".43" friction=".8 .003 .001" solref=".008 .65"/>
    </body></worldbody></mujoco>'''
    return mj.MjModel.from_xml_string(xml)

def play(plans,seed=0,seconds=60,record=False):
    rng=np.random.default_rng(seed)
    m=ball_model()
    d=mj.MjData(m)
    score=[0,0]
    events=[]
    frames=[]
    p=np.zeros((4,2))
    yaw=np.zeros(4)
    swing=np.zeros(4)
    ready=np.zeros(4)
    phase=np.zeros(4)
    def restart(team,kind,spot):
        nonlocal owner,wing,locked,receiver,last,wait,indirect
        wing=rng.choice([-1,1])
        owner=team
        receiver=None
        locked=None
        indirect=kind=='kick_in'
        wait=.6
        ready[:]=0
        last=team
        d.qpos[:]=[*spot,R,1,0,0,0]
        d.qvel[:]=0
        s=1-2*team
        i=2*team
        p[i]=spot+np.array([-.32*s,0])
        p[i+1]=[-rng.uniform(.35,1.1)*s,rng.uniform(1.2,2.1)*wing]
        p[i^2]=[rng.uniform(1.1,1.8)*s,rng.uniform(-.65,.65)]
        p[(i^2)+1]=[3.65*s,rng.uniform(-.38,.38)]
        yaw[:]=[0,0,np.pi,np.pi]
        swing[:]=0
        if kind!='kickoff':
            p[i]=spot-.30*unit(np.array([4.5*s,0])-spot)
            p[i+1]=[np.clip(spot[0]+1.5*s,-3.5,3.5),-np.sign(spot[1])*1.3]
            for j in (i^2,(i^2)+1):
                if norm(p[j]-spot)<1:p[j]*=.55
    owner=wing=locked=receiver=last=wait=indirect=None
    restart(seed%2,'kickoff',np.zeros(2))
    for k in range(round(seconds/DT)):
        t=k*DT
        b=d.qpos[:2].copy()
        if record and k%2==0:
            frames.append((t,p.copy(),yaw.copy(),phase.copy(),swing.copy(),d.qpos.copy(),score.copy()))
        swing[:]=np.maximum(0,swing-DT)
        if wait>0:
            wait-=DT
            continue
        prev=p.copy()
        targets=p.copy()
        for team,plan in enumerate(plans):
            s=1-2*team
            i=2*team
            lead=i+int(norm(p[i+1]-b)<norm(p[i]-b))
            if receiver in (i,i+1) and norm(p[receiver]-b)<3:lead=receiver
            if plan=="nothing":continue
            if plan=="solo":lead=i
            if owner==team:lead=i
            support,aim,action=decide(plan,p,b,team,lead,wing,rng)
            if owner is not None and team!=owner:
                continue
            if team!=last and plan!='chase':
                targets[i+1]=[-3.7*s,np.clip(.65*b[1],-.85,.85)]
                lead=i
            else:
                targets[lead^1]=support
            if plan=="solo":targets[i+1]=p[i+1]
            if indirect and owner==team:
                aim=p[lead^1].copy()
                action='pass'
            direction=unit(aim-b)
            targets[lead]=b-.27*direction
            if norm(p[lead]-b)<.34 and t>=ready[lead] and max(swing)<.18 and locked!=lead and (owner is None or owner==team):
                speed=min(5.7,2.4+.68*norm(aim-b)) if action=='pass' else 5.1
                # A bounded kick impulse, followed by free rolling and post contacts.
                if action=="shoot":
                    error=rng.normal(0,.045*norm(aim-b))
                    direction=unit(aim-b+np.array([0,error]))
                velocity=speed*direction
                d.qvel[:]=[*velocity,.18,-velocity[1]/R,velocity[0]/R,0]
                swing[lead]=.32
                ready[lead]=t+1.25
                yaw[lead]=np.arctan2(*direction[::-1])
                events.append(dict(t=round(t,2),event=action,player=int(lead),team=team))
                receiver=lead^1 if action=='pass' else None
                indirect=indirect and owner is not None
                owner=None
                locked=lead
                last=team
                break
        for j in range(4):
            v=targets[j]-p[j]
            if swing[j]>.15:continue
            if norm(v)>.04:
                p[j]+=unit(v)*min(norm(v),DT*1.65)
                yaw[j]=np.arctan2(v[1],v[0])
            else:
                yaw[j]=np.arctan2(*(b-p[j])[::-1])
        for j in range(4):
            for h in range(j):
                v=p[j]-p[h]
                if norm(v)<.5:
                    shift=(.5-norm(v))*unit(v)/2
                    p[j]+=shift
                    p[h]-=shift
        phase+=np.linalg.norm(p-prev,axis=1)*7
        if owner is not None and plans[owner]=="nothing":
            owner=1-owner
        if locked is not None and norm(p[locked]-b)>.65:
            locked=None
        for sub in range(5):
            old=d.qpos[:3].copy()
            d.xfrc_applied[1,:2]=-.43*.38*d.qvel[:2]
            mj.mj_step(m,d)
            result=crossing(old,d.qpos,last)
            if result:
                kind,team=result
                if kind=='goal' and indirect:
                    kind,team=('goal_kick',1-team) if team==last else ('corner',team)
                events.append(dict(t=round(t+sub*.004,3),event=kind,team=team))
                if kind=='goal':
                    score[team]+=1
                    restart(1-team,'kickoff',np.zeros(2))
                else:
                    spot=np.clip(d.qpos[:2],[-X,-Y],[X,Y])
                    if kind=='corner':spot=np.sign(spot)*[X,Y]
                    if kind=='goal_kick':spot=np.array([(2*team-1)*3.6,0.])
                    restart(team,kind,spot)
                break
    return score,events,frames
