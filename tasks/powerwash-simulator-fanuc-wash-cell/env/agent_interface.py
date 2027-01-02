"""Low-level agent access to the same physical model; no privileged object pose."""
import io
import numpy as np
import mujoco as mj
from env import workcell as w
from env.detect import spray

class WashCell:
    """A model receives camera images and proprioception, not simulator truth."""
    def __init__(self,seed):
        self.m,self.d=w.build(seed); self.coverage=np.zeros(self.m.ngeom)
        self.enabled=False;self._events=[];w.settle(self.m,self.d,1.)
        self.renderer=None
    def observe(self):
        if self.renderer is None:self.renderer=mj.Renderer(self.m,height=360,width=640)
        opt=mj.MjvOption();opt.geomgroup[3]=0;opt.sitegroup[:]=0
        images={}
        for cam in ('robot_cam','wrist_cam'):
            self.renderer.update_scene(self.d,camera=cam,scene_option=opt)
            images[cam]=self.renderer.render().copy()
        return {'images_rgb':images,'joints_rad':self.d.qpos[:6].copy(),
                'joint_velocity_rad_s':self.d.qvel[:6].copy(),
                'gripper_command':float(self.d.ctrl[6]),
                'cleaned_cells':int((self.coverage>=.14).sum()),'total_cells':54,
                'time_s':float(self.d.time),'washer_enabled':self.enabled}
    def action(self,joints_rad,gripper_0_255,spray_on=False):
        """Advance 0.28 simulated seconds. Absolute radians; max target change 0.8 rad/s.
        The spray gate is the actual bilateral-contact and dwell/ray detector.
        """
        q=np.asarray(joints_rad,dtype=float)
        if q.shape!=(6,) or not np.isfinite(q).all() or not np.isfinite(gripper_0_255):raise ValueError('invalid action')
        if not isinstance(spray_on,bool):raise TypeError('spray_on must be a boolean')
        q=np.clip(q,self.m.jnt_range[:6,0],self.m.jnt_range[:6,1])
        self.d.ctrl[:6]+=np.clip(q-self.d.ctrl[:6],-.8*.28,.8*.28)
        self.d.ctrl[6]=np.clip(gripper_0_255,0,255)
        previous=w.RECORD
        def detect(m,d):
            if w.switch_pressed(m,d):self.enabled=True
        w.RECORD=detect
        try:
            if spray_on:spray(self.m,self.d,self.coverage,True,self._events,enabled=self.enabled)
            else:w.settle(self.m,self.d,.28)
        finally:
            w.RECORD=previous
        return self.observe()
    def close(self):
        if self.renderer:self.renderer.close()
