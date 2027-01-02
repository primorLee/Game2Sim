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
        sign=1 if k=='right' else -1
        for dx,dy in [(sign*.034,0),(0,-.034),(0,.034)]:
            m(p[0]+dx*(1 if unlock else -1),p[1]+dy*(1 if unlock else -1),p[2])
            if o()['clips_locked'][k] != unlock: break
        g(False)
        at(handle(k),.085)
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
        m(q[0],q[1],q[2]+layer+dz+.003)
        g(False)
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
