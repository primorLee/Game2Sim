"""Seeded layout and original MuJoCo geometry; no external models or textures."""
import math
import random

COLORS = ((.91,.24,.24),(.93,.56,.17),(.85,.78,.22),(.25,.72,.37),(.31,.60,.91),(.68,.34,.83))
COLOR_NAMES = ("red","orange","yellow","green","blue","purple")
YROWS = (-1.66,-1.08,-.50,.08,.66,1.24)
RX, SX = -1.40, 1.40
TOP = .730
HALF = .055
SCAN = (.18, 2.11, .90)
PACKS = {0:(-.38, 2.24),5:(.70, 2.24)}


def build_layout(seed):
    rng=random.Random(seed)
    order=list(range(6))
    rng.shuffle(order)
    receiving={sku:(RX+rng.uniform(-.012,.012),YROWS[slot]+rng.uniform(-.028,.028)) for slot,sku in enumerate(order)}
    slots={sku:(SX,YROWS[sku]) for sku in range(6)}
    return {"receiving":receiving,"manifest":tuple(order),"slots":slots,"base":(rng.uniform(-.16,.16),rng.uniform(-.45,-.30))}


def describe(seed):
    layout=build_layout(seed)
    points=[layout["base"]]
    problems=[]
    for i in range(6):
        source=layout["receiving"][i]
        target=layout["slots"][i]
        if not (-1.43<source[0]<-1.37 and abs(source[0]+.79)<.80):
            problems.append(f"SKU {i} is beyond the reachable receiving range")
        if any(math.dist(source,q)<.18 for j,q in layout["receiving"].items() if j!=i):
            problems.append(f"SKU {i} is too close to another initial carton")
        points.extend([(-.79,source[1]),(.79,target[1])])
    points.append((SCAN[0],1.77))
    way=sum(math.dist(a,b) for a,b in zip(points,points[1:]))
    return {"objects":6,"way_m":round(way,3),"problems":problems,"layout":layout}


def numbers(seq):
    return " ".join(f"{float(n):.8g}" for n in seq)


def box(name, pos, size, color, extra=""):
    return f'<geom name="{name}" type="box" pos="{numbers(pos)}" size="{numbers(size)}" rgba="{numbers(color)}" {extra}/>'


def world(seed):
    from env.graphics import scene_assets

    layout=build_layout(seed)
    body=[]
    visual='contype="0" conaffinity="0" group="2"'
    body.append('<geom name="floor" type="plane" size="4 5 .1" material="tiles"/>')
    finish=lambda name: f' material="{name}"'
    body.append(box("north_wall",(0,2.95,.82),(2.13,.04,.82),(1,1,1,1),finish("painted_wall")))
    # Close only the far wall; an open-top/front cutaway still reveals the actual scene.
    body.append(box("rear_upper_wall",(0,2.95,2.14),(2.13,.04,.50),(1,1,1,1),visual+finish("painted_wall")))
    body.append(box("rear_crown_channel",(0,2.89,2.62),(2.13,.045,.033),(.66,.68,.65,1),visual))
    body.append(box("rear_wall_baseboard",(0,2.89,.12),(2.11,.015,.09),(.39,.42,.37,1),visual))
    body.append(box("checkout_mat",(0,1.88,.0007),(.51,.43,.0007),(1,1,1,1),visual+finish("rubber_mat")))
    for side in (-1,1):
        body.append(box(f"side_{side}",(2.15*side,.25,.80),(.04,2.75,.8),(1,1,1,1),finish("painted_wall")))
        for y in (-1.9, 0, 1.6):
            body.append(box(f"trim_{side}_{y}",(2.10*side,y,.33),(.014,.20,.33),(.22,.37,.42,1),visual))
    for side in (-1,1):
        # Visible isolating panel and wall strip up-light support behind the upper shelves.
        x=side*2.15
        body.append(box(f"side_upper_panel_{side}",(x,.25,2.14),(.04,2.75,.54),(1,1,1,1),visual+finish("painted_wall")))
        body.append(box(f"wall_fill_shell_{side}",(x-side*.095,.92,2.28),(.057,.77,.038),(.46,.53,.49,1),visual))
        body.append(box(f"wall_fill_lens_{side}",(x-side*.125,.92,2.24),
                        (.039,.72,.008),(.84,.85,.81,1),visual+finish("luminaire_lens")))
    for y in (-1.74, 0.15, 2.05):
        # Suspended batten is supported by the cutaway structural cross-rail.
        body.append(box(f"cross_rail_{y}",(0,y,2.68),(2.13,.037,.034),(.58,.62,.57,1),visual))
        for side in (-1,1):
            body.append(box(f"wall_lamp_angle_{y}_{side}",(2.10*side,y,2.63),(.04,.092,.085),(.52,.55,.51,1),visual))
            body.append(box(f"batten_bracket_{y}_{side}",(.67*side,y,2.611),(.03,.043,.051),(.37,.41,.37,1),visual))
        body.append(box(f"ceiling_led_shell_{y}",(0,y,2.56),(.79,.054,.026),(.45,.51,.46,1),visual))
        body.append(box(f"ceiling_led_lens_{y}",(0,y,2.53),(.755,.046,.008),(.91,.93,.84,1),visual+finish("luminaire_lens")))
    body.append(box("north_tiles",(0,2.902,.42),(2.08,.020,.36),(.48,.54,.49,1),visual))
    body.append(box("door_panel",(-1.44,2.870,1.07),(.42,.023,1.02),(.38,.42,.39,1),visual))
    body.append(box("door_window",(-1.44,2.843,1.45),(.26,.004,.31),(.39,.52,.53,1),visual))
    body.append(box("door_handle",(-1.14,2.822,1.0),(.045,.025,.015),(.69,.71,.68,1),visual))
    body.append(box("checkout_sign_frame",(.35,2.890,1.94),(.588,.019,.225),(.25,.31,.28,1),visual))
    body.append(box("checkout_banner",(.35,2.867,1.94),(.57,.012,.21),(1,1,1,1),visual+' material="sign_register"'))
    body.append(box("checkout_fascia",(.17,2.52,.41),(.83,.08,.36),(1,1,1,1),visual+finish("laminate")))
    body.append(box("checkout_belt",(.15,2.50,.77),(.83,.09,.027),(1,1,1,1),visual+finish("rubber_mat")))
    body.append(box("cash_drawer",(.81,2.44,.80),(.11,.09,.040),(.25,.29,.27,1),visual))
    body.append(box("register_lcd",(.78,2.45,.98),(.13,.026,.075),(1,1,1,1),visual+' material="sign_lcd"'))
    body.append(box("lcd_post",(.78,2.48,.865),(.03,.027,.08),(.25,.28,.27,1),visual))
    body.append(box("checkout_front_gasket",(.17,2.43,.45),(.83,.014,.025),(.66,.69,.63,1),visual))
    for side,x in [("receiving",RX),("shelf",SX)]:
        stock=side=="shelf"
        back=x+(.247 if stock else -.247)
        lip=x+(-.197 if stock else .197)
        body.append(box(f"{side}_backboard",(back,-.21,1.12),(.023,1.73,.87),(1,1,1,1),finish("powder_coat")))
        for z in (.385,1.43,1.85):
            body.append(box(f"{side}_plank_{z}",(x,-.21,z),(.228,1.74,.029),(1,1,1,1),finish("powder_coat")))
            body.append(box(f"{side}_lip_{z}",(lip,-.21,z+.02),(.014,1.74,.032),(.71,.72,.67,1)))
        for col,y in enumerate((-1.91,-1.36,-.79,-.21,.37,.95,1.51)):
            body.append(box(f"{side}_stile_{col}",(back-.03 if stock else back+.03,y,1.02),
                            (.025,.023,1.02),(.36,.42,.39,1),visual))
        mname="sign_stock" if stock else "sign_receive"
        body.append(box(f"{side}_banner",(back-.04 if stock else back+.04,-.36,2.07),
                        (.014,.43,.17),(1,1,1,1),visual+f' material="{mname}"'))
        for i,y in enumerate(YROWS):
            for k in (0,1):
                if stock:
                    # Original background stock on a separate decorative display shelf.
                    body.append(box(f"decor_sku_{i}_{k}",(x+.06,y+(k*2-1)*.09,1.534),
                                    (.059,.050,.075),(1,1,1,1),visual+f' material="product_{i}"'))
                else:
                    body.append(box(f"shipping_crate_{i}_{k}",(x-.05,y+(k*2-1)*.088,1.522),
                                    (.076,.062,.063),(.59,.43,.30,1),visual))
                    body.append(box(f"shipping_tape_{i}_{k}",(x-.05,y+(k*2-1)*.088,1.587),
                                    (.068,.012,.002),(.75,.63,.43,1),visual))
    for kind,x in [("receiving",RX),("shelf",SX)]:
        for i,y in enumerate(YROWS):
            body.append(box(f"{kind}_top_{i}",(x,y,TOP-.038),(.20,.23,.038),(1,1,1,1),finish("laminate")))
            body.append(box(f"{kind}_pedestal_{i}",(x,y,.30),(.16,.193,.30),(1,1,1,1),finish("powder_coat")))
            rgb=COLORS[i] if kind=="shelf" else (.45,.50,.51)
            body.append(box(f"{kind}_label_{i}",(x+(.19 if x<0 else -.19),y,TOP+.003),
                            (.034,.132,.003),(*rgb,1),visual))
            if kind=="shelf":
                body.append(box(f"shelf_border_{i}",(x+.20,y,TOP+.125),(.02,.23,.125),(.63,.68,.63,1)))
                body.append(box(f"shelf_price_card_{i}",(x-.162,y,.550),(.002,.114,.037),(1,1,1,1),visual+f' material="tag_{i}"'))
                for strip in range(i+1):
                    body.append(box(f"shelf_mark_{i}_{strip}",(x-.10,y+(strip-(i/2))*.037,TOP+.005),
                                    (.026,.009,.002),(.10,.13,.14,1),visual))
    for n,(px,py) in PACKS.items():
        body.append(box(f"pack_table_{n}",(px,py,TOP-.038),(.19,.22,.038),(1,1,1,1),finish("laminate")))
        body.append(box(f"pack_post_{n}",(px,py,.30),(.15,.18,.30),(.46,.50,.48,1)))
        body.append(box(f"pack_label_{n}",(px,py-.12,TOP+.004),(.14,.035,.004),(*COLORS[n],1),visual))
    body.append(box("scanner_pedestal",(SCAN[0],2.45,.36),(.107,.12,.36),(.28,.40,.45,1)))
    body.append(box("scanner_panel",(SCAN[0],2.37,.783),(.117,.041,.067),(.36,.92,.68,1)))
    body.append(box("scanner_beam",(SCAN[0],SCAN[1],SCAN[2]-.094),(.12,.11,.003),(.23,.90,.61,.60),visual))
    for i,(x,y) in layout["receiving"].items():
        body.append(f'<body name="sku_{i}" pos="{numbers((x,y,TOP+HALF+.012))}"><freejoint name="free_{i}"/>')
        body.append(box(f"carton_{i}",(0,0,0),(HALF,.030,HALF),(1,1,1,1),
                        f'mass="0.095" friction="1.1 .006 .001" material="product_{i}"'))
        for strip in range(i+1):
            body.append(box(f"sku_mark_{i}_{strip}",((strip-i/2)*.013,0,HALF+.001),
                            (.004,.031,.001),(.98,.96,.89,1),visual))
        body.append(box(f"sku_band_{i}",(0,-.031,.005),(.040,.001,.019),(.92,.92,.83,1),visual))
        body.append('</body>')
    content=''.join(body)
    xml = f'''<mujoco model="Rush Shelf Recovery">
      <compiler angle="radian"/><option timestep=".008" integrator="implicitfast" gravity="0 0 -9.81"/>
      <visual><global offwidth="1280" offheight="720"/><quality shadowsize="2048" offsamples="4"/><headlight active="0"/></visual>
      <asset>{scene_assets()[0]}</asset>
      <default><geom condim="4" friction=".9 .01 .001" solimp=".92 .99 .001" solref=".015 1"/></default>
      <worldbody>
       <light name="receiving_batten" pos="0 -1.74 2.506" dir="0 .12 -1" directional="false" cutoff="76" exponent="1" attenuation="1 .045 .035" diffuse=".88 .86 .80" specular=".05 .05 .05" castshadow="false"/>
       <light name="aisle_batten" pos="0 .15 2.506" dir="0 0 -1" directional="false" cutoff="76" exponent="1" attenuation="1 .045 .035" diffuse=".85 .84 .79" specular=".06 .06 .06" castshadow="true"/>
       <light name="checkout_batten" pos="0 2.05 2.506" dir="0 .10 -1" directional="false" cutoff="76" exponent="1" attenuation="1 .045 .035" diffuse=".93 .91 .85" specular=".05 .05 .05" castshadow="false"/>
       <light name="left_wall_strip" pos="-2.028 .92 2.229" dir=".8 .12 -.72" directional="false" cutoff="70" exponent="1" attenuation="1 .06 .04" diffuse=".46 .47 .47" specular=".025 .025 .025" castshadow="false"/>
       <light name="right_wall_strip" pos="2.028 .92 2.229" dir="-.8 .12 -.72" directional="false" cutoff="70" exponent="1" attenuation="1 .06 .04" diffuse=".46 .47 .47" specular=".025 .025 .025" castshadow="false"/>
       <camera name="overview" pos="0 -5.5 6.0" xyaxes="1 0 0 0 .71 .704" fovy="54"/>
       {content}
      </worldbody>
      <actuator/>
    </mujoco>'''

    import xml.etree.ElementTree as ET
    from env.tiago import assemble
    from env.decor_v4 import decorate
    from env.payment_terminal import add_terminal
    from env.tiago_collision import decompose_native_fingers
    from env.physical_volume import harden_scene
    from env.day_mechanics import add_day_mechanics
    return add_day_mechanics(harden_scene(add_terminal(decorate(decompose_native_fingers(assemble(ET.fromstring(xml)))))))
