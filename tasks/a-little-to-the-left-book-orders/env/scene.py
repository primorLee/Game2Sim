"""Procedural bench. All lengths in meters. Decorative marks have no mass."""

from env.rules import X, TARGET
from env.finishes import (
    ASSETS,
    worktop,
    binding,
    housing,
    mast,
    trim,
    equipment,
    floor_lines,
)

RADIUS = 0.045
WHEELS = range(4)
AXES = ("drive", "reach", "lift", "left", "right")


def bogie():
    wheels = ""
    for i in WHEELS:
        x = 0.053 if i % 2 else -0.053
        y = 0.36 + (0.1005 if i > 1 else -0.1005)
        sign = 1 if i > 1 else -1
        wheels += f"""
        <body name="wheel{i}" pos="{x} {y} {-0.34 + RADIUS}">
          <joint name="axle{i}" type="hinge" axis="0 1 0" damping=".002" armature=".0003"/>
          <geom type="cylinder" name="tire{i}" quat="1 1 0 0" size="{RADIUS} .016" mass=".095" rgba=".075 .09 .11 1"
            friction="1.1 .001 .0001" solref=".005 1" priority="1"/>
          <geom type="cylinder" quat="1 1 0 0" pos="0 {sign * 0.016} 0" size=".032 .002" mass="0" contype="0" conaffinity="0" rgba=".62 .65 .63 1"/>
          {mark(0.012, sign * 0.019, 0, 0.016, 0.001, 0.003, ".86 .46 .12")}
        </body>"""
    return wheels


def mark(x, y, z, a, b, c, color):
    return (
        f'<geom type="box" pos="{x} {y} {z}" size="{a} {b} {c}" '
        f'rgba="{color} 1" mass="0" contype="0" conaffinity="0"/>'
    )


def xml(books, seed=0):
    from env.variation import sample

    density = sample(seed)["density"]
    objects, fingers = "", ""
    decor = worktop(X, TARGET)
    shades = [
        ".105 .20 .32",
        ".45 .165 .21",
        ".09 .46 .49",
        ".71 .43 .28",
        ".91 .71 .32",
        ".98 .88 .66",
    ]
    for i, b in enumerate(books):
        w, h = b["thickness"] / 2000, b["height"] / 2000
        objects += f"""
        <body name="book{i}" pos="{b["x"]} {b["y"]} .015">
          <freejoint/>
          <geom name="cover{i}" type="box" material="cloth" size="{w} {h} .015" rgba="{shades[b["light"]]} 1" density="{density}" solref=".006 1"/>
          {binding(w, h, b["light"])}
        </body>"""
    for side, sign in [("left", -1), ("right", 1)]:
        fingers += f"""
        <body name="{side}">
          <joint name="{side}" type="slide" axis="{sign} 0 0" range=".001 .0425"/>
          <geom name="{side}pad" type="box" pos="{sign * 0.005} 0 .023" size=".005 .018 .021"
                mass=".08" rgba=".22 .26 .27 1" priority="1" friction="2 .003 .0001" solref=".004 1"/>
          {trim(sign * 0.005, -0.0182, 0.032, 0.005, 0.0003, 0.009, ".98 .58 .18")}
        </body>"""
    return f"""<mujoco model="Bindery">
    {ASSETS}
    <option timestep=".002" integrator="implicitfast" cone="elliptic" impratio="10"/>
    <visual>
      <global offwidth="1280" offheight="720"/>
      <quality shadowsize="2048" offsamples="4"/>
      <headlight ambient=".32 .32 .32" diffuse=".25 .25 .25" specular=".1 .1 .1"/>
      <map znear=".005" zfar="6"/>
    </visual>
    <worldbody>
      <light pos="-.4 -.6 1.6" dir=".15 .25 -1" diffuse=".55 .51 .46" directional="true"/>
      <light pos=".8 .3 .72" dir="-.7 -.4 -1" diffuse=".11 .14 .19" castshadow="false" directional="true"/>
      <camera name="survey" pos="0 0 1" fovy="39"/>
      <camera name="bench" pos="0 -.46 1.31" xyaxes="1 0 0 0 1 .36" fovy="31"/>
      <camera name="side" pos="1.24 1.04 .83" xyaxes="-.91 1.24 0 -.70 -.52 1.54" fovy="40"/>
      <geom type="plane" name="floor" pos="0 0 -.34" size="4 4 .1" rgba=".19 .245 .27 1"/>
      {floor_lines()}
      <geom name="table" type="box" pos="0 0 -.025" size=".405 .235 .025" material="wood"/>

      {decor}
      {"".join(f'<geom name="stud{j}" type="cylinder" pos="{x} {y} .015" size=".009 .015" rgba=".92 .035 .90 1"/>' for j, (x, y) in enumerate(((-0.385, 0.214), (0.385, 0.214), (-0.385, -0.214), (0.385, -0.214))))}
      <body name="base">
        <freejoint name="drive"/>
        <geom name="ballast" type="box" pos="0 .417 -.219" size=".084 .021 .018" mass=".62" rgba=".19 .23 .26 1"/>
        <geom type="box" name="chassis" pos="0 .36 -.277" size=".100 .084 .040" mass="2.07" rgba=".21 .3 .34 1"/>
        <geom type="box" pos="0 .36 .001" size=".028 .028 .238" mass=".78" rgba=".75 .8 .79 1"/>
        {mast()}
        {equipment()}
        <body name="arm">
          {trim(0, 0.26, 0.273, 0.013, 0.265, 0.001, ".13 .20 .25")}
          {trim(0, 0.26, 0.275, 0.003, 0.26, 0.001, ".78 .53 .23")}
          <joint name="reach" type="slide" axis="0 1 0" range="-.145 .145"/>
          <geom type="box" pos="0 .26 .256" size=".018 .277 .016" mass=".40" rgba=".52 .61 .65 1"/>
          <camera name="hand" pos="0 -.114 .215" xyaxes="1 0 0 0 1 .52" fovy="65"/>
          <body name="lift">
            <joint name="lift" type="slide" axis="0 0 1" range="-.001 .134"/>
            <geom type="box" pos="0 0 .152" size=".013 .013 .096" mass=".145" rgba=".28 .34 .39 1"/>
            <geom type="box" pos="0 0 .052" size=".053 .021 .008" mass=".195" rgba=".87 .89 .84 1"/>
            {housing()}
            {fingers}
          </body>
        </body>
        {bogie()}
      </body>
      {objects}
    </worldbody>
    <equality><joint joint1="left" joint2="right" solref=".005 1"/></equality>
    <actuator>
      {"".join(f'<velocity joint="axle{i}" kv=".11" ctrlrange="-18.8 18.8" forcerange="-.28 .28"/>' for i in WHEELS)}
      <position joint="reach" kp="4200" kv="170" forcerange="-38 38"/>
      <position joint="lift" kp="4500" kv="116" forcerange="-30 30"/>
      <position joint="left" kp="3000" kv="30" forcerange="-22 22"/>
      <position joint="right" kp="3000" kv="30" forcerange="-22 22"/>
    </actuator>
    </mujoco>"""
