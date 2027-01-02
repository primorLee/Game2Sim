"""Original tabletop checkout. The jaw and key positions are dynamic joints."""
from env.layout import KEYS, MASS
from env.paint import carton, housing, terminal, workstation
from env.shop import ASSETS, fixtures, materials
from env.gantry import bridge, frame, sled, column
from xml.sax.saxutils import quoteattr


def xml(xy, dt=.002):
    out = [f"""<mujoco model="two receipts">
      <compiler texturedir={quoteattr(ASSETS.as_posix())}/>
      <asset>{materials()}</asset>
      <option timestep="{dt}" cone="elliptic" impratio="10" integrator="implicitfast"/>
      <visual><global offwidth="1280" offheight="720"/>
        <quality shadowsize="2048" offsamples="2"/>
        <map znear=".005" zfar="4"/>
        <headlight ambient=".24 .24 .26" diffuse=".17 .17 .17" specular=".14 .14 .14"/>
      </visual>
      <default>
        <geom type="box" solref=".005 1" friction=".8 .005 .0001"/>
        <default class="paint"><geom contype="0" conaffinity="0" mass="0"/></default>
      </default>
      <worldbody>
        <light pos="-.3 -.35 .9" dir=".3 .25 -1" directional="true" diffuse=".56 .53 .47"/>
        <light pos=".34 .24 .55" dir="-.4 -.44 -1" diffuse=".31 .35 .40" castshadow="false"/>
        <light pos=".3 -.34 1" dir="-.18 .45 -.6" diffuse=".26 .25 .23" specular=".08 .08 .08" castshadow="false"/>
        <camera name="cashier" pos="0 -.39 .41" xyaxes="1 0 0 0 .73 .685" fovy="50"/>
        <camera name="station" pos=".575 -.98 .72" xyaxes=".86 .5 0 -.20 .344 .92" fovy="42"/>
        {frame()}
        <geom name="counter" pos="0 0 -.019" size=".377 .337 .019" material="oak"/>
        {fixtures()}
        {workstation()}
        <geom pos="0 .103 .003" size=".045 .044 .003" rgba=".07 .17 .20 1"/>
        <geom pos="0 -.1 .005" size=".068 .086 .005" rgba=".08 .12 .16 1"/>
        <body name="bridge" gravcomp="1">
          <joint name="x" type="slide" axis="1 0 0" range="-.2 .2"/>
          <inertial pos="0 0 .49" mass=".52" diaginertia=".015 .001 .015"/>
          {bridge()}
          <body name="sled" gravcomp="1">
          <joint name="y" type="slide" axis="0 1 0" range="-.2 .2"/>
          <inertial pos="0 0 .50" mass=".28" diaginertia=".001 .001 .001"/>
          {sled()}
          <body name="carriage" gravcomp="1">
          <joint name="z" type="slide" axis="0 0 1" range=".017 .167"/>
          <geom name="palm" type="cylinder" size=".0375 .056" pos="0 0 .081"
                mass=".97" rgba=".13 .19 .24 1"/>
          {housing()}{column()}
          <camera name="wrist" pos="0 -.064 .026" xyaxes="1 0 0 0 .72 .694" fovy="76"/>"""]
    for name, sign in (("left", -1), ("right", 1)):
        out.append(f"""<body name="{name}" gravcomp="1">
              <joint name="{name}" type="slide" axis="{sign} 0 0" range=".0001 .025" damping="2"/>
              <geom name="{name}" pos="{sign * .004} 0 .002" size=".004 .011 .023" mass=".05"
                    friction="1.2 .005 .0001" solref=".004 1" priority="1" rgba=".16 .22 .25 1"/>
            </body>""")
    out.append("</body></body></body>")
    for i, (x, y) in enumerate(xy):
        out.append(f"""<body name="box{i}" pos="{x} {y} .024"><freejoint/>
          <geom name="box{i}" size=".018 .019 .024" mass="{MASS[i]}"
                material="{'abcdef'[i]}"/>
          {carton()}
        </body>""")
    for key, (x, y) in KEYS.items():
        color = {"OK": ".07 .64 .43", "C": ".95 .32 .20"}.get(key, ".81 .86 .90")
        out.append(f"""<body name="key{key}" pos="{x} {y} .019" gravcomp="1">
          <joint name="key{key}" type="slide" axis="0 0 -1" stiffness="600" damping="6" range="0 .006"/>
          <geom name="key{key}" size=".016 .016 .003" mass=".02" rgba="{color} 1"/>
          {terminal(key)}
        </body>""")
    out.append("""</worldbody>
      <equality><joint joint1="left" joint2="right" solref=".004 1"/></equality>
      <actuator>""")
    for axis in ("x", "y", "z", "left", "right"):
        kp, kv, force = (12000, 220, 45) if axis in ("x", "y", "z") else (9000, 37, 20)
        out.append(f'<position joint="{axis}" kp="{kp}" kv="{kv}" forcerange="{-force} {force}"/>')
    return "".join(out) + "</actuator></mujoco>"
