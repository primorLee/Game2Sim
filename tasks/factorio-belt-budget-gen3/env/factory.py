"""Native Panda and friction-only fingers in one live Bullet world.

Only material transformation creates/destroys carried objects after reset.
"""
import base64
import gzip
import io
import json
import math
from pathlib import Path

import pybullet as p

from env.detect import SettledContacts
from env.layout import coordinates, PAD_HALF, PAD_TOP, TOKEN_Z, PORTS, OUTPUTS, START, SELECTOR, X_LIMIT, Y_LIMIT, Z_LIMIT
from env.rules import Game, DEADLINE, TIME_FACTOR
from env.visuals import decorate_panda, part_shape, shape, box, SLATE, STEEL, LIGHT
from env.panda import Panda, FINGERS, MOVABLE, OPEN, CLOSED, TCP, ARM, SPEED, MAX_NATIVE, CONTACT_NATIVE

HZ = 240
STEP = 1 / HZ
PORT_COLORS = {
    "fuel": (.69,.45,.23,1), "ore": (.76,.39,.21,1), "plate_out": (.66,.73,.83,1),
    "gear_in": (.24,.52,.72,1), "gear_out": (.25,.60,.83,1),
    "belt_plate": (.60,.48,.20,1), "belt_gear": (.60,.48,.20,1),
    "belt_out0": (.87,.70,.26,1), "belt_out1": (.87,.70,.26,1),
}


class Factory:
    def __init__(self, seed, rules_off=(), recording=None, frame_sink=None):
        self.id = p.connect(p.DIRECT)
        self.seed = seed
        self.frame_sink = frame_sink
        self.record = gzip.open(recording, "wt", encoding="utf-8", compresslevel=4) if recording else None
        self.xy = coordinates(seed)
        self.game = Game(rules_off)
        self.detector = SettledContacts(minimum_steps=4)
        self.press_samples = 0
        self.hatch_open=False; self.tray_pulled=False; self.hatch_contact=False; self.tray_contact=False
        self.pads = {}
        self.items = {}
        self.counter = 0
        self.steps = 0
        self.action = "reset"
        self.finger_slow_hold=0
        self._world()
        for _ in range(36):
            self.call("stepSimulation")
        self.start = {
            "seed": seed,
            "pads_m": self.xy,
            "selector_xyz_m": [*SELECTOR,.072],
            "products": {a["name"]: [round(x, 3) for x in self.pos(b)]
                         for b, a in sorted(self.items.items())},
            "arm_start_joint_rad_or_m": [round(q[0],5) for q in self.robot.joints()],
        }
        self._record_frame()

    def call(self, function, *args, **kw):
        return getattr(p, function)(*args, physicsClientId=self.id, **kw)

    def close(self):
        if self.record:
            self.record.close()
            self.record = None
        self.robot.close()
        self.call("disconnect")

    def _box_shapes(self, half, color, shift=(0.,0.,0.)):
        c = self.call("createCollisionShape", p.GEOM_BOX, halfExtents=half, collisionFramePosition=shift)
        v = self.call("createVisualShape", p.GEOM_BOX, halfExtents=half, rgbaColor=color,
                      visualFramePosition=shift)
        return c,v

    def _box(self, xyz, half, color, mass=0):
        c,v = self._box_shapes(half,color)
        return self.call("createMultiBody", mass,c,v,xyz)

    def _world(self):
        self.call("setGravity",0,0,-9.81)
        self.call("setTimeStep",STEP)
        self.call("setPhysicsEngineParameter",numSolverIterations=80, deterministicOverlappingPairs=1)
        floor=self._box((0,0,-.035),(1.29,.79,.035),(.26,.29,.34,1))
        matpath=Path(__file__).resolve().parent/"materials"
        self.concrete=self.call("loadTexture",str(matpath/"concrete.png"))
        self.brushed=self.call("loadTexture",str(matpath/"brushed-steel.png"))
        self.call("changeVisualShape",floor,-1,textureUniqueId=self.concrete)
        for tag,(x,y) in self.xy.items():
            if tag=="plate_out":continue
            rgb = PORT_COLORS.get(tag, (.31,.66,.46,1) if tag.startswith("ship") else (.49,.51,.56,1))
            self.pads[tag] = self._box((x,y,PAD_TOP/2),(PAD_HALF,PAD_HALF,PAD_TOP/2),rgb)
            self.call("changeDynamics",self.pads[tag],-1,lateralFriction=.9)
            self.call("changeVisualShape",self.pads[tag],-1,textureUniqueId=self.brushed)
        decorate_panda(self.call,{k:v for k,v in self.xy.items() if k!="plate_out"},self.concrete,self.brushed)
        self._mechanisms()
        self._selector()
        self.mineral_palette=self.call("loadTexture",str(Path(__file__).with_name("models")/"minerals-palette.png"))
        self.part_looks = {kind:part_shape(self.call,kind) for kind in ("coal","ore","plate","gear","belt")}
        self.part_collision = self.call("createCollisionShape",p.GEOM_CYLINDER,radius=.023,height=2*TOKEN_Z)
        self.robot=Panda(self.call)
        self.tool=self.robot.body
        self.robot.reset(START)
        self.goal=START
        self._spawn("coal","coal")
        for i in range(6):
            self._spawn("ore",f"ore{i}")
        from env.visuals import decorate_industrial_context
        decorate_industrial_context(self.call,self.concrete,self.brushed)
        from env.visuals import decorate_distinct_machine_faces
        decorate_distinct_machine_faces(self.call)

    def _mechanisms(self):
        base=Path(__file__).with_name("mechanisms")
        fx,fy=self.xy["fuel"];fa=math.atan2(fy,fx)
        px,py=self.xy["plate_out"];pa=math.atan2(py,px)
        self.hatch=self.call("loadURDF",str(base/"hatch.urdf"),basePosition=(fx,fy,0),baseOrientation=p.getQuaternionFromEuler((0,0,fa)),useFixedBase=True)
        self.drawer=self.call("loadURDF",str(base/"drawer.urdf"),basePosition=(px+.12*math.cos(pa),py+.12*math.sin(pa),0),baseOrientation=p.getQuaternionFromEuler((0,0,pa)),useFixedBase=True)
        self.pads["plate_out"]=self.drawer
        for b in (self.hatch,self.drawer):
            self.call("setJointMotorControl2",b,0,p.VELOCITY_CONTROL,targetVelocity=0.,force=.45)
            self.call("changeDynamics",b,0,lateralFriction=1.2,frictionAnchor=0,restitution=0.,contactStiffness=8000,contactDamping=80)
    def mechanism_handle(self,name):
        b=self.hatch if name=="hatch" else self.drawer
        x=(-.070 if name=="hatch" else -.078);z=(.11 if name=="hatch" else .062)
        pos,ori=self.call("getLinkState",b,0,computeForwardKinematics=1)[4:6]
        return p.multiplyTransforms(pos,ori,(x,0,z),(0,0,0,1))[0]
    def _mechanism_sample(self,raw):
        fingers={self.hatch:set(),self.drawer:set()}
        for c in raw:
            if c[9]<.05:continue
            a,b,ja,jb=c[1],c[2],c[3],c[4]
            if b==self.tool:a,b,ja,jb=b,a,jb,ja
            if a==self.tool and ja in FINGERS and b in fingers and jb==0:
                fingers[b].add(ja)
        self.hatch_contact=self.hatch_contact or bool(fingers[self.hatch])
        self.tray_contact=self.tray_contact or (fingers[self.drawer]==set(FINGERS))
        h=self.call("getJointState",self.hatch,0)[0]
        t=self.call("getJointState",self.drawer,0)[0]
        if not self.hatch_open and bool(fingers[self.hatch]) and h>=.112:
            self.hatch_open=True
            self.game.emit("furnace_access_opened",travel_m=round(h,5),physical_contact=True)
        if not self.tray_pulled and fingers[self.drawer]==set(FINGERS) and t>=.105:
            self.tray_pulled=True
            self.game.emit("output_drawer_pulled",travel_m=round(t,5),physical_bilateral_contact=True)
    def _selector(self):
        x,y=SELECTOR
        self._box((x,y,.024),(.035,.033,.024),(.24,.31,.32,1))
        self._box((x,y-.004,.056),(.024,.023,.008),(.22,.25,.26,1))
        self.selector=self.call("loadURDF",str(Path(__file__).with_name("selector.urdf")),
                                    basePosition=(x,y,.083),useFixedBase=True)
        self.call("setJointMotorControl2",self.selector,0,p.POSITION_CONTROL,targetPosition=0.,
                  force=2.2, maxVelocity=.35, positionGain=.28,velocityGain=1.)

    def _press_sample(self, raw):
        if self.game.belt_configured:
            return
        q=self.call("getJointState",self.selector,0)[0]
        hit=any(c[9]>.12 and ((c[1]==self.tool and c[2]==self.selector and c[3] in FINGERS and c[4]==0)
                   or (c[2]==self.tool and c[1]==self.selector and c[4] in FINGERS and c[3]==0))
                for c in raw)
        self.press_samples=self.press_samples+1 if hit and q<-.009 else 0
        if self.press_samples>=4:
            self.game.emit("selector_pressed",deflection_m=round(-q,5),contact_s=round(4*4*STEP,4))
            self.game.configure_belt()
            self.call("changeVisualShape",self.selector,0,rgbaColor=(.22,.77,.38,1))

    def _spawn(self, kind, pad):
        self.counter += 1
        x,y = self.xy[pad]
        b = self.call("createMultiBody", .06,self.part_collision,self.part_looks[kind],
                      (x,y,PAD_TOP+TOKEN_Z+.0008),p.getQuaternionFromEuler((0,0,math.atan2(y,x))))
        if kind in ("ore","coal"):
            self.call("changeVisualShape",b,-1,textureUniqueId=self.mineral_palette)
        self.call("changeDynamics",b,-1,lateralFriction=1.0, spinningFriction=.015,frictionAnchor=0,
                  rollingFriction=.02, restitution=0, contactStiffness=8000,contactDamping=80)
        self.items[b] = {"name": f"{kind}-{self.counter:02}", "kind":kind, "origin":pad}
        return b

    def _set_jaws(self,q):
        self.robot.jaws(q)

    def pos(self,b):
        return self.call("getBasePositionAndOrientation",b)[0]

    def joints(self):
        return list(self.robot.position())+[s[0] for s in self.robot.joints()[-2:]]

    def _contacts(self):
        pad_names = {v:k for k,v in self.pads.items() if k in PORTS}
        raw = self.call("getContactPoints")
        grip = {}
        pairs = []
        for ct in raw:
            a,b,ja,jb,normal = ct[1],ct[2],ct[3],ct[4],ct[9]
            if normal <= .03:
                continue
            if b==self.tool:
                a,b,ja,jb=b,a,jb,ja
            if a==self.tool and ja in FINGERS and b in self.items:
                grip.setdefault(b,set()).add(ja)
                continue
            if a in pad_names:
                a,b=b,a
            if a in self.items and b in pad_names:
                pairs.append((a,pad_names[b]))
        held = {b for b,j in grip.items() if j==set(FINGERS)}
        readings = [(b,s,math.sqrt(sum(x*x for x in self.call("getBaseVelocity",b)[0])), b in held,True)
                    for b,s in sorted(set(pairs))]
        return raw,held,readings

    def _output(self):
        for mat,ports in OUTPUTS.items():
            for port in ports:
                if not self.game.outputs[mat]:
                    break
                if port=="plate_out" and (not self.tray_pulled or self.call("getJointState",self.drawer,0)[0]<.105):
                    continue
                x,y = self.xy[port]
                any_item = any(abs(self.pos(b)[0]-x)<.074 and abs(self.pos(b)[1]-y)<.070
                               and self.pos(b)[2]<PAD_TOP+TOKEN_Z+.070 for b in self.items)
                if not any_item:
                    self._spawn(mat,port)
                    self.game.outputs[mat] -= 1

    def _supported_finger_control(self):
        # Use only native pose and real surface proximity to the two exposed
        # mechanism handles. No score state, object-class labels, or outcomes.
        x,y,z=self.robot.position()
        approach=False
        for kind,body,top in (("hatch",self.hatch,.145),("drawer",self.drawer,.115)):
            hx,hy,_=self.mechanism_handle(kind)
            if z>top or math.hypot(x-hx,y-hy)>.100:
                continue
            for j in FINGERS:
                if self.call("getClosestPoints",self.tool,body,.007,linkIndexA=j,linkIndexB=0):
                    approach=True
                    break
        if approach:
            self.finger_slow_hold=8
        elif self.finger_slow_hold:
            self.finger_slow_hold-=1
        self.robot.native_ceiling(CONTACT_NATIVE if self.finger_slow_hold else MAX_NATIVE)

    def _arm_contact_waypoint(self, actual, q):
        # A common normalized progress for all joints prevents a Cartesian
        # elbow sweep as individual axes saturate at the native low ceiling.
        span=max(abs(a-b) for a,b in zip(actual,q))
        if span<1e-8:return
        stride=4
        u=0.
        prior_slow=False
        limit=max(66,math.ceil(span/.045*HZ*1.22)+60)
        for _ in range(0,limit,stride):
            if self.game.completed or self.game.timed_out:
                break
            self._supported_finger_control()
            rate=.045 if self.finger_slow_hold else .66
            u=min(1.,u+stride/HZ*rate/span)
            self.robot.set([a+u*(b-a) for a,b in zip(actual,q)])
            self._step(stride)
            if u>=1.:
                break
        self._step(16)

    def _close_to_mechanism(self, xyz):
        for kind,top in (("hatch",.145),("drawer",.115)):
            hx,hy,_=self.mechanism_handle(kind)
            if xyz[2]<=top and math.hypot(xyz[0]-hx,xyz[1]-hy)<=.095:
                return True
        return False

    def _step(self,n):
        event_n = len(self.game.events)
        for _ in range(n):
            if self.game.completed or self.game.timed_out:
                break
            self.steps += 1
            self._supported_finger_control()
            self.call("stepSimulation")
            self.game.advance(self.steps*STEP)
            if self.steps % 4 == 0:
                raw,held,reading = self._contacts()
                self._press_sample(raw)
                self._mechanism_sample(raw)
                for b,port in list(self.detector.see(reading)):
                    obj = self.items.get(b)
                    if port=="fuel" and (not self.hatch_open or self.call("getJointState",self.hatch,0)[0]<.112):continue
                    if obj and self.game.accept(port,obj["kind"],obj["name"]):
                        self.call("removeBody",b)
                        del self.items[b]
                if any(self.game.outputs.values()):
                    self._output()
                if self.steps%12==0 or len(self.game.events)!=event_n:
                    self._record_frame(raw,held)
                    event_n = len(self.game.events)

    def move(self,x,y,z):
        xyz = [float(v) for v in (x,y,z)]
        if not all(math.isfinite(v) for v in xyz) or not (
                abs(xyz[0])<=X_LIMIT and abs(xyz[1])<=Y_LIMIT and .035<=xyz[2]<=Z_LIMIT):
            raise ValueError("out-of-workspace coordinates")
        if self.game.completed or self.game.timed_out:
            return
        current=self.robot.position()
        self.action={"tool":"move","target_m":xyz}
        self.game.emit("command", **self.action)
        # Cartesian waypoints are mapped to seven physical revolute-joint
        # targets using an isolated IK model, never resetting the live arm.
        a0,a1=math.atan2(current[1],current[0]),math.atan2(y,x)
        r0,r1=math.hypot(*current[:2]),math.hypot(x,y)
        distance=math.dist(current,xyz)
        # Near-work vertical motion uses short Cartesian waypoints rather
        # than a single long joint-space chord that can sweep a workpiece.
        # The native 7-axis model's far low approach is susceptible to
        # joint-space chord sweep. Use finer actual closed-loop Cartesian
        # steps and stop early on unintended carrier displacement, rather
        # than continuing through the physical piece.
        fine_descent=x>.55 and z<.14 and current[2]>z+.025
        tracked=[]
        if fine_descent:
            tracked=[(body,tuple(self.pos(body))) for body in self.items
                     if body not in self._contacts()[1] and math.dist(self.pos(body)[:2],(x,y))<.05]
        res=.008 if fine_descent else (.035 if abs(z-current[2])>.025 else .085)
        n=max(1,math.ceil(max(distance/res,abs(a1-a0)/.16)))
        for i in range(1,n+1):
            t=i/n; a=(1-t)*a0+t*a1; r=(1-t)*r0+t*r1
            point=(r*math.cos(a),r*math.sin(a),(1-t)*current[2]+t*z)
            actual=[s[0] for s in self.robot.joints()[:len(ARM)]]
            if fine_descent:self.robot.last_q=list(actual)
            q=self.robot.solve(point)
            if self._close_to_mechanism(self.robot.position()) or self._close_to_mechanism(point):
                self._arm_contact_waypoint(actual,q)
            else:
                self.robot.set(q)
                dt=max(abs(v-w) for v,w in zip(q,actual))/SPEED
                self._step(max(28,round((dt+.12)*HZ)))
            for _ in range(16 if fine_descent else 10 if self.robot.fixed_yaw is not None else 4):
                actual=[x[0] for x in self.robot.joints()[:len(ARM)]]
                if math.dist(self.robot.position(),point)<(.002 if fine_descent else .0045) and (self.robot.fixed_yaw is None or max(abs(v-w) for v,w in zip(q,actual))<.025):break
                self._step(24)
            if fine_descent:
                displaced=[(b,math.dist(self.pos(b)[:2],p0[:2])) for b,p0 in tracked if b in self.items]
                if any(d>.004 for b,d in displaced):
                    self.game.emit("approach_clearance_stop",max_displacement_m=round(max(d for b,d in displaced),6),
                                   native_tcp_m=list(self.robot.position()))
                    self.goal=self.robot.position()
                    return
        self._step(30)
        self.goal=xyz

    def grip(self, closed):
        if self.game.completed or self.game.timed_out:
            return
        self.action = {"tool":"grasp" if closed else "release"}
        self.game.emit("command", **self.action)
        self._set_jaws(CLOSED if closed else OPEN)
        self._step(234)  # 0.975 s allows full stroke at 44 mm/s plus settling.

    def wait(self, seconds):
        if self.game.completed or self.game.timed_out:
            return
        if not math.isfinite(seconds) or not 0<=seconds<=60:
            raise ValueError("wait in [0,60] s")
        self.action = {"tool":"wait","seconds":seconds}
        self.game.emit("command",**self.action)
        self._step(round(seconds*HZ))

    def _record_frame(self, raw=None, held=None, final=False):
        if self.record is None and self.frame_sink is None:
            return
        if raw is None or held is None:
            raw,held,_ = self._contacts()
        def label(b):
            if b==self.tool:
                return "kinova_gen3"
            if b==self.selector:
                return "recipe_selector"
            if b==self.hatch:return "furnace_hatch"
            if b==self.drawer:return "output_drawer"
            if b in self.items:
                return self.items[b]["name"]
            return next((f"pad:{n}" for n,k in self.pads.items() if k==b),f"static:{b}")
        xyz = self.robot.joints()
        block = {"t":round(self.steps*STEP,4),"action":self.action,
                 "joint_rad_or_m":[round(s[0],5) for s in xyz],
                 "joint_velocity_rad_or_m_s":[round(s[1],5) for s in xyz],
                 "joint_motor_Nm_or_N":[round(s[3],5) for s in xyz],
                 "held":[label(b) for b in sorted(held)],
                 "pieces":{a["name"]:{"kind":a["kind"],"pose":self.call("getBasePositionAndOrientation",b),
                             "velocity":self.call("getBaseVelocity",b)}
                           for b,a in sorted(self.items.items())},
                 "contacts":[[label(c[1]),label(c[2]),c[3],c[4],list(c[5]),list(c[7]),round(c[9],4)]
                             for c in raw if c[1] in self.items or c[2] in self.items or
                             c[1]==self.tool or c[2]==self.tool],
                 "hatch_joint_m":round(self.call("getJointState",self.hatch,0)[0],5),
                 "drawer_joint_m":round(self.call("getJointState",self.drawer,0)[0],5),
                 "selector_joint_m":round(self.call("getJointState",self.selector,0)[0],5),
                 "belt_recipe_configured":self.game.belt_configured,
                 "source_score":self.game.produced["belt"],
                 "benchmark_score":self.game.score,
                 "events": self.game.events[self.mask_n:] if hasattr(self,"mask_n") else self.game.events[:],
                 "camera": {view: {"eye_m": eye, "look_at_m": target, "fov_deg": fov}
                            for view in ("overview","wrist","shop")
                            for eye,target,fov in (self.camera(view),)}}
        self.mask_n = len(self.game.events)
        if self.record is not None:
            self.record.write(json.dumps(block,separators=(",",":"))+"\n")
        if self.frame_sink is not None and (final or self.steps%getattr(self.frame_sink,"capture_stride",60)==0):
            self.frame_sink(self,block)

    def camera(self, view):
        if view=="wrist":
            pos,ori=self.call("getLinkState",self.tool,TCP,computeForwardKinematics=1)[4:6]
            eye=p.multiplyTransforms(pos,ori,(.15,.025,-.10),(0,0,0,1))[0]
            target=p.multiplyTransforms(pos,ori,(0,0,.073),(0,0,0,1))[0]
            fov=65
        elif view=="shop":
            eye=(1.25,-1.26,1.08)
            target=(.25,.0,.15)
            fov=55
        else:
            eye=(.32,-.04,2.)
            target=(.32,0,0)
            fov=47
        return eye,target,fov

    def render_rgb(self, width, height, eye, target, fov, up=(0,1,0)):
        """One renderer/light path for model frames and presentation closeups."""
        view=p.computeViewMatrix(eye,target,up)
        proj=p.computeProjectionMatrixFOV(fov,width/height,.04,6.)
        _,_,rgba,_,_=self.call("getCameraImage",width,height,view,proj,renderer=p.ER_TINY_RENDERER,
                                shadow=1,lightDirection=(-1,-2,4),lightColor=(1,.97,.91),
                                lightAmbientCoeff=.51,lightDiffuseCoeff=.76,
                                flags=p.ER_NO_SEGMENTATION_MASK)
        return rgba.tobytes()

    def rgb(self, w, h, view="overview"):
        return self.render_rgb(w,h,*self.camera(view))

    def observe(self):
        from PIL import Image
        # Robot cameras, public gauge data and proprioception; no object IDs,
        # exact poses, hidden seed, contact state or privileged policy data.
        images={}
        for view in ("overview","wrist"):
            buf=io.BytesIO()
            Image.frombytes("RGBA",(512,320),self.rgb(512,320,view)).convert("RGB").save(buf,"JPEG",quality=83)
            images[view]=base64.b64encode(buf.getvalue()).decode("ascii")
        return {"images_jpeg_base64":images,"arm_tcp_xyz_m":[round(v,3) for v in self.joints()[:3]],
                "arm_joint_rad_or_m":[round(s[0],4) for s in self.robot.joints()],
                "elapsed_s":round(self.game.t,2),"clock_limit_s":DEADLINE,"source_elapsed_s":round(self.game.t/TIME_FACTOR,2),"source_clock_limit_s":DEADLINE/TIME_FACTOR,"game_clock_factor":TIME_FACTOR,
                "produced":dict(self.game.produced), "delivered":self.game.delivered,
                "quota":4, "belt_recipe_configured":self.game.belt_configured,
                "furnace_access_open": self.hatch_open, "output_drawer_open":self.tray_pulled,
                "done":self.game.completed or self.game.timed_out}
