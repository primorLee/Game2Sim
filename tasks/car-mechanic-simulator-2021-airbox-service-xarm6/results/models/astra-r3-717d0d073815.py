def play(player):
    from math import sin,cos
    o=player.observe
    m=player.move
    g=player.grip
    w=player.wait
    def at(p,dz):
        m(p[0],p[1],p[2]+dz)
    def enter(p):
        at(p,.085)
        at(p,0)
    def press(k):
        p=o()['visible_control_cap_xyz_m'][k]
        enter(p)
        g(True)
        at(p,-.019)
        w(.4)
        g(False)
        at(p,.085)
    for j in range(2):
        press('submit')
        if o()['normal_order']['status']!='offered': break
    def handle(k): return o()['native_handle_xyz_m'][k]
    h=handle('bonnet')
    enter(h)
    g(True)
    for _ in range(18):
        s=o()
        if s['hardware']['hood_prop_engaged']: break
        a=s['hood_angle_rad']
        x,y,z=s['native_handle_xyz_m']['bonnet']
        m(x,y-.032*sin(a),z+.032*cos(a))
    g(False)
    at(handle('bonnet'),.07)
    def latch(k,unlock):
        if o()['clips_locked'][k] != unlock: return
        p=handle(k)
        enter(p)
        g(True)
        # Retainer slides parallel to y. Move in the required direction only.
        # Stop as soon as lock status changes, using live travel with a buffer to hard stops.
        for _ in range(9):
            so=o()
            if so['clips_locked'][k] != unlock: break
            v=so['retainer_travel_m'][k]
            h=so['native_handle_xyz_m'][k]
            desired=.0315 if unlock else .006
            dy=max(-.005,min(.005,desired-v))
            if abs(dy)<.0005: break
            m(h[0],h[1]+dy,h[2])
            w(.18)
        g(False)
        w(.6)
        h=handle(k)
        at(h,.035)
        at(h,.085)
    for k in ('left','right'): latch(k,True)
    def transfer(k,d,layer):
        p=o()['visible_physical_parts'][k]['center_xyz_m']
        q=o()['visible_support_surfaces'][d]['top_center_xyz_m']
        for dz in (.008,.018,-.004):
            at(p,.085)
            at(p,dz)
            g(True,9)
            if o()['visible_physical_parts'][k]['bilateral_finger_contact']: break
            g(False)
        else: return
        m(p[0],p[1],.25)
        m(q[0],q[1],.25)
        if k=='lid' and d=='box':
            # Center the carried lid based on the visible displacement from the TCP.
            held=o()
            pp=held['visible_physical_parts'][k]['center_xyz_m']
            t=held['end_effector_xyz_m']
            x=q[0]+t[0]-pp[0]
            y=q[1]+t[1]-pp[1]
            z=q[2]+layer+t[2]-pp[2]+.003
            m(x,y,z+.012)
            m(x,y,z)
            g(False); w(1.4)
            # Allow the fingers to fully open before retreating in small vertical increments.
            for step in (.008,.018,.035,.070,.12):
                m(x,y,z+step)
                w(.25)
                so=o(); actual=so['visible_physical_parts'][k]
                if actual['center_xyz_m'][2] > q[2]+layer+.018:
                    m(x,y,z)
                    g(False); w(2)
                    m(x,y,z+.008,roll_offset_rad=.15)
                    w(.6)
            g(False); w(.8)
            m(x,y,max(.24,z+.12))
        elif k=='lid' and d=='park':
            # Descend without squeezing a rigid part into the support.
            # Use the observed carried object height instead of a blind plunge.
            for _ in range(12):
                s=o()
                pp=s['visible_physical_parts'][k]['center_xyz_m']
                t=s['end_effector_xyz_m']
                clearance=pp[2]-(q[2]+layer)
                if clearance<=.007: break
                step=min(.025,max(.003,clearance-.007))
                m(q[0],q[1],t[2]-step)
                w(.12)
            g(False); w(1.2)
            p=o()['end_effector_xyz_m']
            m(p[0],p[1],p[2]+.018)
            w(.3)
            m(q[0],q[1],.24)
        else:
            m(q[0],q[1],q[2]+layer+dz+.003)
            g(False)
            w(.7)
            m(q[0],q[1],.24)
    transfer('lid','park',.023)
    p=o()['visible_physical_parts']['old']['center_xyz_m']
    at(p,.095)
    w(.7)
    transfer('old','scrap',.023)
    tags=o()['inventory_condition_pct']
    transfer('spare0' if tags['left_spare']>=tags['right_spare'] else 'spare1','box',.023)
    transfer('lid','box',.068)
    for k in ('right','left'): latch(k,False)
    press('prop_release')
    p=handle('bonnet')
    enter(p)
    g(True)
    for _ in range(18):
        s=o(); a=s['hood_angle_rad']
        if a<.06: break
        x,y,z=s['native_handle_xyz_m']['bonnet']
        m(x,y+.032*sin(a),z-.032*cos(a))
    g(False)
    at(handle('bonnet'),.085)
    press('submit')
