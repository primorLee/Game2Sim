"""Author-generated market dressing. Only used in isolated visual candidate."""
import xml.etree.ElementTree as ET
from random import Random as RNG
import math

def num(a):
    return " ".join(f"{float(v):.6g}" for v in a)

def decorate(xml):
    root=ET.fromstring(xml)
    w=root.find('worldbody')
    a=root.find('asset')
    # No new task object/body, geometry contact, attachment or collider.
    # The original mechanical work and table remain unchanged.
    def geom(name,pos,size,col,typ="box",m=None):
        params=dict(name='decor_v4_'+name,type=typ,pos=num(pos),size=num(size),rgba=num(col),contype="0",conaffinity="0",group="2")
        if m is not None:params['material']=m
        return ET.SubElement(w,'geom',**params)
    for light in w.findall('light'):
        name=light.get('name','')
        if 'batten' in name:
            # Lower small bright central hotspots, add broad overhead-bounce.
            light.set('diffuse','.53 .52 .49')
            light.set('ambient','.12 .12 .115')
            light.set('cutoff','85')
            light.set('exponent','.35')
            light.set('attenuation','1 .018 .012')
        elif 'wall_strip' in name:
            light.set('ambient','.035 .035 .035')
            light.set('diffuse','.42 .43 .45')
    for k,y in enumerate((-1.75,0.12,2.03)):
        ET.SubElement(w,'light',name=f'fill_v4_{k}',pos=num((0,y,2.44)),dir="0 0 -1",
            directional="false",cutoff="89",exponent=".35",attenuation="1 .055 .045",
            diffuse=".23 .24 .26",ambient=".06 .06 .06",specular=".02 .02 .02",castshadow="false")
    # Existing physically supported high display shelves. Everything added lies
    # above z=1.46, out of the observed 1.08m manipulation work envelope.
    colors=((.82,.22,.17,1),(.24,.58,.32,1),(.15,.35,.76,1),(.92,.75,.20,1),(.72,.28,.51,1),(.86,.90,.84,1))
    metal=(.62,.66,.69,1)
    rand=RNG(930)
    rows=(-1.66,-1.08,-.50,.08,.66,1.24)
    for side,x in [('stock',1.40),('receiving',-1.40)]:
        front=-1 if x>0 else 1
        # Third shelf: outside task envelope, mixed bottle/can/carton silhouettes.
        for i,y in enumerate(rows):
            for j in range(5):
                dy=(j-2)*.082
                zz=1.879+rand.uniform(.002,.004)
                sid=f'{side}_upper_{i}_{j}'
                if side=='stock' and (i+j)%3==0:
                    r=.026+rand.uniform(-.004,.004); h=.092+rand.uniform(-.015,.012)
                    geom(sid+'_bottle',(x+.015,y+dy,zz+h),(r,h),colors[(i+j)%6],'cylinder')
                    geom(sid+'_cap',(x+.015,y+dy,zz+2*h+.009),(r*.65,.009),(.87,.87,.80,1),'cylinder')
                    geom(sid+'_band',(x+.015,y+dy,zz+h*.91),(r+.001,h*.42),(1,1,1,1),'cylinder')
                elif side=='stock' and (i+j)%3==1:
                    r=.029+rand.uniform(-.003,.003); h=.044+rand.uniform(-.004,.011)
                    geom(sid+'_can',(x+.028,y+dy,zz+h),(r,h),colors[(i+j)%6],'cylinder')
                    geom(sid+'_lid',(x+.028,y+dy,zz+2*h+.002),(r+.001,.004),metal,'cylinder')
                    geom(sid+'_base',(x+.028,y+dy,zz+.002),(r+.001,.004),metal,'cylinder')
                else:
                    # Authored existing retail labels, not stock interaction clones.
                    side_x=.053 if side=='stock' else .088
                    h=.062+rand.uniform(-.008,.025)
                    if side=='receiving':
                        carton=(.58+rand.uniform(-.05,.05),.43+rand.uniform(-.04,.04),.29+rand.uniform(-.025,.025),1)
                        geom(sid+'_box',(x+front*.06,y+dy,zz+h),(side_x,.033,h),carton)
                        geom(sid+'_packing_tape',(x+front*.06,y+dy,zz+2*h+.001),(side_x*.85,.010,.001),(.80,.69,.47,1))
                        geom(sid+'_shipping_label',(x+front*(.06+side_x+.0007),y+dy,zz+h),(.0007,.025,.018),(.87,.85,.76,1))
                    else:
                        geom(sid+'_box',(x+front*.06,y+dy,zz+h),(side_x,.033,h),(1,1,1,1),m=f'product_{(i+j)%6}')
            # Price rail aligned to existing display shelf front, high out of work.
            geom(f'{side}_rail_{i}',(x+front*.220,y,1.872),(.006,.193,.020),(.83,.73,.41,1) if side=="stock" else (.76,.76,.73,1))
            for j in range(3):
                geom(f'{side}_price_{i}_{j}',(x+front*.226,y+(j-1)*.11,1.872),(.0018,.047,.012),(1,1,1,1),m=f'tag_{(i+j)%6}')
            # Two extra narrow sales cartons at the back of second display,
            # not in front of the original decorative pair or reach corridor.
            for j in range(3):
                # Existing pair around ±.09 and x±.06; rearward offset .142.
                xo=x-front*.164
                yy=y+(.008+(j-1)*.098)
                geom(f'{side}_middle_{i}_{j}',(xo,yy,1.459+.058),(.031,.033,.058),(1,1,1,1),m=f'product_{(i+j)%6}')
    # Visual surface detail on the existing remote counter behind the scan
    # work area; geometry is within its existing backing, not on the workpath.
    geom('terminal_face',(.77,2.419,.98),(.112,.005,.062),(.16,.18,.19,1))
    geom('terminal_screen',(.77,2.411,1.00),(.088,.002,.033),(1,1,1,1),m="sign_lcd")
    for row in range(2):
        for j in range(5):
            geom(f'terminal_key_{row}_{j}',(.685+.043*j,2.410,.956+.018*row),(.015,.002,.006),(.41,.46,.47,1))
    # Remote service ticket panels on the physical rear wall.
    geom('register_ticket_frame',(.23,2.844,1.505),(.26,.011,.11),(.23,.27,.27,1))
    geom('register_ticket_print',(.23,2.83,1.505),(.245,.004,.095),(1,1,1,1),m='sign_register')
    # Preserve all original cameras and actuation semantics.
    return ET.tostring(root,encoding='unicode')
