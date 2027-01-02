"""Blind Carmec Normal Order: camera & released telemetry only."""
from math import sin, cos, hypot

_ROBOT = 'xarm6'

def play(player):
    def obs():
        return player.observe()
    start=obs()
    def move(x,y,z,r=0.):
        player.move(x,y,z,roll_offset_rad=r)
    def wait(t=.25):
        player.wait(t)
    def grip(c, f=None):
        player.grip(c,effort_N=f)
    def part(n):
        return obs()['visible_physical_parts'][n]['center_xyz_m']
    def handle(n):
        return obs()['native_handle_xyz_m'][n]
    def button(name,accept):
        # Native visible cap center, not an inferred switch identity.
        for dx,dy,r,dz in [(0,0,0,.010),(0,0,0,0),(0,0,.27,.008),(0,0,-.27,-.006),(.008,0,0,0),(0,-.008,0,0)]:
            x,y,z=obs()['visible_control_cap_xyz_m'][name]
            a,b=x+dx,y+dy
            move(a,b,z+.14,r); grip(False)
            move(a,b,z+dz,r); grip(True,13); wait(.25)
            for drop in (.008,.015,.022):
                move(a,b,z+dz-drop,r); wait(.20)
                if accept(obs()):
                    grip(False); move(a,b,z+.14,r); return True
            grip(False); move(a,b,z+.1,r)
            if name=='submit' and obs()['normal_order']['status']=='offered' and obs()['elapsed_s']>27: return False
        return False
    def station(n,height):
        a,b,c=obs()['visible_support_surfaces'][n]['top_center_xyz_m']
        return (a,b,c+height)
    def find_grasp(get,check,force,depths):
        for dx,dy,r in [(0,0,0),(0,0,.26),(0,0,-.26),(0,.014,0),(0,-.014,0),(.014,0,.22),(-.014,0,-.22)]:
            if obs()['elapsed_s'] > 395: return None
            x,y,z=get(); a,b=x+dx,y+dy
            move(a,b,z+.08,r); grip(False)
            for h in depths:
                move(a,b,z+h,r); grip(True,force); wait(.16)
                if check(obs()):
                    return (a-x,b-y,h,r)
                grip(False)
            move(a,b,z+.08,r)
        return None
    def go_part(n,f,depths):
        return find_grasp(lambda:part(n),lambda q:q['visible_physical_parts'][n]['bilateral_finger_contact'],f,depths)
    def do_retainer(n,unlock):
        sign=1 if unlock else -1
        for dz,r in [(0,0),(.012,0),(.005,.26),(-.008,0),(.019,-.26)]:
            x,y,z=handle(n)
            move(x,y,z+.07,r); grip(False); move(x,y,z+dz,r); grip(True,12); wait()
            s=obs(); old=s['retainer_travel_m'][n]
            for axis in [(0,-sign),(0,sign),(sign if n=='right' else -sign,0),(-sign if n=='right' else sign,0)]:
                move(x+axis[0]*.038,y+axis[1]*.038,z+dz,r); wait()
                q=obs()
                if q['clips_locked'][n] != unlock:
                    grip(False); move(x,y,z+.095); return True
                if abs(q['retainer_travel_m'][n]-old)>.004:
                    move(x+axis[0]*.055,y+axis[1]*.055,z+dz,r); wait()
                    if obs()['clips_locked'][n] != unlock:
                        grip(False); move(x,y,z+.095); return True
                move(x,y,z+dz,r)
            grip(False); move(x,y,z+.095,r)
        return False
    def transfer(n,dst,depths,f=14):
        off=go_part(n,f,depths)
        if off is None: return False
        dx,dy,dz,r=off
        x,y,z=part(n)
        a,b,c=dst
        top=max(.32,z+.16)
        move(x+dx,y+dy,top,r)
        if not obs()['visible_physical_parts'][n]['bilateral_finger_contact']: return False
        # Transfer inside the workcell with the part elevated, then seat.
        move(a+dx,b+dy,top,r)
        move(a+dx,b+dy,c+dz+.021,r)
        move(a+dx,b+dy,c+dz+.007,r)
        move(a+dx,b+dy,c+dz+.002,r)
        wait(.35); grip(False); wait(.65); move(a+dx,b+dy,top,r)
        p=part(n)
        return hypot(p[0]-a,p[1]-b)<.05
    if start['normal_order']['status']=='offered':
        if not button('submit',lambda q:q['normal_order']['status']!='offered'):
            return
    grip(False)
    hx,hy,hz=handle('bonnet')
    t0=obs()['hood_angle_rad']
    # The overview puts the hinge on the front edge, opposite the knob.
    radius=.217
    pivot_y=hy-radius*cos(t0)
    pivot_z=hz-radius*sin(t0)
    # Follow the observed handle between short opening increments; open jaws
    # straddle along Y while finger closure captures the top knob.
    move(hx,hy,hz+.065); grip(False); move(hx,hy,hz+.004); grip(True,14); wait(.3)
    for j in range(3):
        for k in range(1,38):
            q=obs()
            if q['hardware']['hood_prop_engaged']: break
            x,y,z=q['native_handle_xyz_m']['bonnet']
            th=q['hood_angle_rad']; target=min(1.97,max(th+.095,t0+k*.051))
            # Use observed handle itself as origin to accommodate contact deflection.
            ty=y+radius*(cos(target)-cos(th))
            tz=z+radius*(sin(target)-sin(th))
            move(x,ty,tz+.005)
            if k%5==0: wait(.22)
        if obs()['hardware']['hood_prop_engaged']: break
        x,y,z=handle('bonnet'); grip(False); move(x,y,z+.04)
        move(x,y,z+(.013 if j==0 else -.009)); grip(True,16)
    if not obs()['hardware']['hood_prop_engaged']: return
    grip(False)
    move(.19,.04,.34)
    for n in ('left','right'):
        if obs()['clips_locked'][n] and not do_retainer(n,True): return
    lx,ly,lz=part('lid')
    ox,oy,oz=part('old')
    if not transfer('lid',station('park',.018),(.012,.002,.022,-.012),f=13): return
    # Wrist camera has oblique viewing angle; look in several poses before
    # removing the visibly used filter to register its condition.
    for x,y,z in [(ox,oy,.24),(ox-.045,oy+.015,.23),(ox+.04,oy-.045,.25),(ox,oy+.059,.19)]:
        move(x,y,z); wait(.6)
        if obs()['normal_order']['old_filter_condition_pct'] is not None: break
    if not transfer('old',station('scrap',oz-obs()['visible_support_surfaces']['box']['top_center_xyz_m'][2]),(.013,.004,.022,-.004)): return
    q=obs(); tags=q['inventory_condition_pct']
    options=[(tags.get('left_spare',0),'spare0'),(tags.get('right_spare',0),'spare1')]
    best,name=max(options)
    if best<q['minimum_pct']: return
    if not transfer(name,(ox,oy,oz),(.013,.004,.022,-.004)): return
    if not transfer('lid',(lx,ly,lz),(.012,.002,.022,-.012),f=13): return
    for n in ('left','right'):
        if not obs()['clips_locked'][n] and not do_retainer(n,False): return
    released=button('prop_release',lambda q:not q['hardware']['hood_prop_engaged'])
    if not released: return
    wait(2.)
    button('submit',lambda q:q['job_complete'])
