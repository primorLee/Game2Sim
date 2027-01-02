from env.layout import HOVER,PAD_TOP
from env.mechanisms import hood_handle_xyz,retainer_handle_xyz,HOOD_MAX,SLIDE_TRAVEL,HOOD_BREAKAWAY

def real_grip(a,tag):
    # Genuine current native contact, not a synthetic attachment.
    from env.workshop import FINGERS
    raw=a.call("getContactPoints",bodyA=a.tool,bodyB=a.mech.ids[tag])
    normals={}
    for c in raw:
        if c[3] in FINGERS and c[4]==0 and c[9]>.05:
            normals.setdefault(c[3],[]).append(c[7])
    return a.opposed(normals) if hasattr(a,"opposed") else set(normals)==set(FINGERS)

def engage(a,tag,position):
    a.grip(False)
    x,y,z=position
    a.move(x,y,min(.475,max(.32,z+.048)))
    a.move(x,y,z)
    a.grip(True)
    a.wait(.12)
    return real_grip(a,tag)

def bonnet(a,opening):
    if not opening:
        press(a,"prop_release")
        # Native V8 contact audit found a stationary hand link blocking the
        # actual moving panel at x≈.199m. Physically retreat laterally to
        # a clearance pose outside the entire panel sweep, then wait.
        a.move(.43,-.08,.42)
        for _ in range(4):
            if a.hood_closed_after_service and a.mech.closed_enough():return
            a.wait(3.)
        if a.hood_closed_after_service and a.mech.closed_enough():return
        raise RuntimeError("physical support-release pin or settled bonnet closure not achieved")
    # Move from live hinge measurements, not an open-loop assumed angle.
    # Stop at a safe interior goal as soon as actual event conditions hold.
    reached=lambda q:q>=1.85 if opening else q<HOOD_BREAKAWAY-.025
    goal=1.88 if opening else HOOD_BREAKAWAY-.055
    for attempt in range(3):
        q=a.mech.q("hood")
        engage(a,"hood",hood_handle_xyz(a.xy,q))
        stall=0;last_q=q
        for _ in range(42):
            q=a.mech.q("hood")
            if reached(q):
                a.wait(.12)
                if reached(a.mech.q("hood")) and (a.hood_opened if opening else a.mech.closure_initiated):break
            if reached(q):
                # Actual reached angle but contact event absent: hold or
                # reacquire at the measured handle, without an extra arc.
                a.move(*hood_handle_xyz(a.xy,q));a.grip(True);a.wait(.16)
                if (a.hood_opened if opening else a.mech.closure_initiated):break
            progress=(q-last_q)*(1 if opening else -1)
            if not real_grip(a,"hood") and progress<.010:
                stall+=1
                if stall>=3:break
                if stall==2:engage(a,"hood",hood_handle_xyz(a.xy,q))
            else:stall=0
            last_q=q
            new=q+max(-.09,min(.09,goal-q))
            a.move(*hood_handle_xyz(a.xy,new))
        if reached(a.mech.q("hood")):
            # Contact event uses native actual state and consecutive samples.
            a.wait(.16)
            a.grip(False)
            x,y,z=hood_handle_xyz(a.xy,a.mech.q("hood")) if opening else a.ee()
            a.move(x,y,min(.475,z+.065))
            if not opening:
                # Gravity-compensated over-centre detent physically settles.
                a.wait(4.)
                if a.hood_closed_after_service and a.mech.closed_enough():return
            elif reached(a.mech.q("hood")) and a.hood_opened:return
        else:
            a.grip(False)
    raise RuntimeError("native bonnet grip/angle not achieved")

def reseat_by_native_push(a,tag):
    # Closing a spring-detent retainer is naturally a push from its
    # positive-Y exposed side. Earlier iiwa close attempts wedged a
    # pinched grasp and dragged the clip back open on withdrawal.
    # Here both actual closed fingertip surfaces push the real face,
    # then unload the fingertips before leaving at the original approach height.
    previous_withdrawal_unseated=False
    for attempt in range(3):
        q=a.mech.q(tag);x,y,z=retainer_handle_xyz(a.xy,tag,q)
        a.grip(False);a.move(x,y+.042,HOVER);a.grip(True)
        a.move(x,y+.042,z)
        target=(x,y+.042,z)
        for step in range(16):
            q=a.mech.q(tag);x,y,z=retainer_handle_xyz(a.xy,tag,q)
            if q<=.0065 and a.game.locked[tag]:
                a.wait(.16);break
            # Positional target, not the loaded TCP: its actual FK position
            # can deflect upwards and sideways while the handle pushes back.
            target=(x,y+max(.006,.022-.003*step),z)
            a.move(*target);a.wait(.12)
        # Opening across the handle face while the last arm-servo target
        # is held releases the two physical fingertip contacts without
        # pulling the slider. Using the loaded FK height as the next
        # commanded path caused upward interference with the handle cap.
        a.grip(False);a.wait(.16)
        x,y,z=target
        a.move(x,y+.035,z);a.wait(.12)
        # A real arm link can obstruct straight withdrawal against the
        # open bonnet. Only recover laterally if an attempted pull-away
        # really unseated this clip AND the next measured XY tracking error
        # and native fingertip load still diagnose a blocked withdrawal.
        # Routine contact therefore uses the fast straight departure.
        from env.workshop import FINGERS
        def touching():
            return any(c[3] in FINGERS and c[4]==0 and c[9]>.5
                       for c in a.call("getContactPoints",bodyA=a.tool,bodyB=a.mech.ids[tag]))
        clear_x,clear_y=x,y+.035
        settled_before_lift=a.mech.q(tag)<=.0065 and a.game.locked[tag]
        physically_blocked=touching() and clear_y-a.ee()[1]>.020
        if previous_withdrawal_unseated and physically_blocked:
            outward=-1 if x<a.xy["box"][0] else 1
            side_y=min(y+.034,max(y+.004,a.ee()[1]))
            for offset in (.032,.056,.076):
                clear_x=x+outward*offset;clear_y=side_y
                a.move(clear_x,clear_y,z);a.wait(.12)
                if not touching():break
            if touching():
                clear_y=side_y+.024
                a.move(clear_x,clear_y,z);a.wait(.12)
        a.move(clear_x,clear_y,HOVER)
        if a.mech.q(tag)<=.0065 and a.game.locked[tag]:return
        previous_withdrawal_unseated |= settled_before_lift and physically_blocked
    raise RuntimeError("native direct physical retainer reseat failed: "+tag)

def retainer(a,tag,pull):
    if not pull:return reseat_by_native_push(a,tag)
    # Read true guided travel, stop early within hard travel limits, and
    # confirm actual state after release/retraction. Detent equilibrium
    # remains physical, not a task command setting q.
    reached=lambda q:q>=.0305 if pull else q<=.0065
    goal=.0315 if pull else .0055
    for attempt in range(3):
        q=a.mech.q(tag)
        engage(a,tag,retainer_handle_xyz(a.xy,tag,q))
        stall=0
        for _ in range(24):
            q=a.mech.q(tag)
            if reached(q):
                a.wait(.12)
                if reached(a.mech.q(tag)) and a.game.locked[tag] is (not pull):break
            if not real_grip(a,tag):
                stall+=1
                if stall>=2:break
                engage(a,tag,retainer_handle_xyz(a.xy,tag,q))
            else:stall=0
            new=q+max(-.003,min(.003,goal-q))
            a.move(*retainer_handle_xyz(a.xy,tag,new))
        if reached(a.mech.q(tag)):
            a.wait(.16)
            if not pull:
                # Same native Franka two-finger tool, different real arm.
                # The actual iiwa raw trace showed same-face closing
                # pressure must back away along contact normal before
                # opening; true opposition must release before retreat.
                from env.workshop import FINGERS
                contacts=[c for c in a.call("getContactPoints",bodyA=a.tool,bodyB=a.mech.ids[tag]) if c[3] in FINGERS and c[4]==0 and c[9]>.05]
                total=sum(c[9] for c in contacts)
                n=[sum(c[9]*c[7][i] for c in contacts)/max(total,1e-9) for i in range(3)]
                x,y,z=a.ee()
                if n[1]>.55:a.move(x,y+.040,z+.004)
                elif n[1]<-.55:a.move(x,y-.040,z+.004)
                a.wait(.15)
            a.grip(False);a.wait(.30)
            x,y,z=a.ee();a.move(x,y,min(HOVER,z+.035));a.wait(.15)
            x,y,z=a.ee();a.move(x,y,HOVER);a.wait(.15)
            if reached(a.mech.q(tag)) and a.game.locked[tag] is (not pull):return
        else:
            a.grip(False)
    raise RuntimeError("native clip grip/travel not achieved: "+tag)

def press(a,tag):
    if tag not in ("submit","prop_release"):raise ValueError("side retainers now require native pull/reseat")
    x,y=a.xy[tag]
    a.move(x,y,HOVER);a.grip(True)
    # Read actual captive spring travel after each small descent. Stop once
    # physically actuated; do not force the cap against its lower stop.
    for depth in (.088,.085,.083,.081):
        a.move(x,y,depth);a.wait(.2)
        if a.call("getJointState",a.buttons[tag],0)[0]<=-.009:break
    a.move(x,y,.116);a.grip(False);a.move(x,y,HOVER)
def transfer(a,b,tag,z):
    u,v=a.xy[tag]
    clear=.460
    # Actual opposed grip at the measured loose part's native outer frame.
    # A failed lift is never treated as a carried object: re-observe/regrasp.
    for xoff,yoff,zoff in ((0.,0.,0.),(.004,0.,-.004),(-.004,0.,.004),(0.,.005,0.)):
        x,y,h=a.pos(b)
        if a.near(b,tag,.019) and abs(h-z)<.010:return
        if abs(x)>.60 or abs(y)>.53:break
        a.grip(False)
        a.move(x,y,clear)
        d=.034 if b==a.lid else 0.
        a.move(x+xoff,y+yoff,max(.035,h+d+zoff));a.grip(True);a.wait(.18)
        if b not in a.scratch()[1]:
            a.grip(False);a.move(x+xoff,y+yoff,clear);continue
        if b!=a.lid:
            from env.workshop import FINGERS
            raw=a.call("getContactPoints",bodyA=a.tool,bodyB=b)
            norms={j:[c[7] for c in raw if c[3]==j and c[9]>.05] for j in FINGERS}
            if not any(sum(u*v for u,v in zip(n,m))<-.35 for n in norms[FINGERS[0]] for m in norms[FINGERS[1]]):
                a.grip(False);a.move(x+xoff,y+yoff,clear);continue
        if b==a.lid:
            # The rigid cover verified the intermediate clearance stroke.
            a.move(x+xoff,y+yoff,min(clear,h+d+.080));a.wait(.12)
            if b not in a.scratch()[1] or a.pos(b)[2]<h+.03:
                a.grip(False);a.move(x+xoff,y+yoff,clear);continue
        # For the light compliant cartridge, a single continuous physical
        # lift follows the native bounded interpolation to clearance rather
        # than pausing at the low hood-edge interference position.
        a.move(x+xoff,y+yoff,clear)
        if b not in a.scratch()[1] or a.pos(b)[2]<h+.03:
            a.grip(False);continue
        a.move(u,v,clear)
        if b not in a.scratch()[1]:
            a.grip(False);continue
        # Physical support is below the part: a small release clearance
        # allows it to settle under gravity, without pressing into soft leaves.
        a.move(u,v,z+d+(.010 if b==a.lid else .008))
        a.grip(False);a.wait(.35);a.move(u,v,clear);a.wait(.18)
        h=a.pos(b)[2]
        if a.near(b,tag,.019) and abs(h-z)<.010:return
    raise RuntimeError("native part transfer failed: "+a.parts[b]["name"]+" to "+tag)

def repair(a,condition_ok):
    press(a,"submit") # physical offer acceptance at order terminal
    # Return to the native home approach in Cartesian motion, keeping a
    # consistent safe starting posture after the new physical terminal action.
    a.move(0.,-.16,.35)
    bonnet(a,True);retainer(a,"left",True);retainer(a,"right",True)
    transfer(a,a.lid,"park",PAD_TOP+.017)
    x,y,_=a.pos(a.old)
    a.move(x,y,.25);a.wait(.4)
    # Alternate actual camera viewpoints when the front-hinged bonnet
    # obscures the first native line of sight. No state or goal is written.
    for dx,dy,z in ((0.,.12,.23),(-.04,.12,.24),(.04,.10,.22)):
        if a.game.filter_examined:break
        a.move(x+dx,y+dy,z);a.wait(.4)
    if not a.game.filter_examined:raise RuntimeError("physical wrist inspection has no observed filter yet")
    transfer(a,a.old,"scrap",PAD_TOP+.024)
    i=next(i for i,v in enumerate(a.conditions) if (v>=80)==condition_ok)
    transfer(a,a.stock[i],"box",PAD_TOP+.024)
    transfer(a,a.lid,"box",.121)
    retainer(a,"left",False);retainer(a,"right",False);bonnet(a,False);press(a,"submit")
    return "Service sequence completed; work-order threshold checked."
def qualifying_spare(a):return repair(a,True)
def under_condition_spare(a):return repair(a,False)
def submit_untouched(a):press(a,"submit");press(a,"submit");return "Tried to submit without servicing."
def nothing(a):a.wait(60);return "Idle."

def premature_assembly(a):
    """Supplemental causal control: install good spare, omit lid and locks."""
    press(a,"submit")
    a.move(0.,-.16,.35)
    bonnet(a,True);retainer(a,"left",True);retainer(a,"right",True)
    transfer(a,a.lid,"park",PAD_TOP+.017)
    transfer(a,a.old,"scrap",PAD_TOP+.024)
    i=next(i for i,v in enumerate(a.conditions) if v>=80)
    transfer(a,a.stock[i],"box",PAD_TOP+.024)
    press(a,"submit")
    return "Supplemental probe: qualifying spare fitted, open housing submitted."
