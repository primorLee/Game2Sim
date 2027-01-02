"""Player-only bounded native target interface; does not change benchmark scoring.

A player sees only observe(), move(), grip(), wait(). The optional roll target
is a physical end-effector orientation affordance, not a symbolic game action.
The runner validates generated scripts separately to prohibit private attributes.
"""
import math
class Player:
    def __init__(self,native):
        self._native=native
        self._nominal=tuple(native.orientation)
    def observe(self):
        from env.workshop import EE
        obs=self._native.observe()
        measured=self._native.call('getLinkState',self._native.tool,EE,computeForwardKinematics=True)[5]
        obs['actual_wrist_orientation_xyzw']=list(measured)
        obs['public_cartesian_roll_offset_limits_rad']=[-.35,.35]
        # Player-visible named physical controls and supports, measured from
        # their native link/AABB geometry. Never read seeded target variables,
        # score predicates, inventory hidden state, or reference policy.
        obs['visible_control_cap_xyz_m']={name:[round(q,5) for q in self._native.call('getLinkState',body,0,computeForwardKinematics=True)[4]] for name,body in self._native.buttons.items()}
        supports={}
        for name,body in self._native.pads.items():
            lo,hi=self._native.call('getAABB',body,-1)
            supports[name]={'top_center_xyz_m':[round((lo[0]+hi[0])/2,5),round((lo[1]+hi[1])/2,5),round(hi[2],5)],'surface_xy_size_m':[round(hi[j]-lo[j],5) for j in (0,1)]}
        obs['visible_support_surfaces']=supports
        obs['public_interface_version']='v17-visible-native-geometry-v2'
        return obs
    def move(self,x,y,z,roll_offset_rad=0.):
        import pybullet as p
        vals=[float(x),float(y),float(z),float(roll_offset_rad)]
        if not all(math.isfinite(v) for v in vals) or abs(vals[3])>.35:
            raise ValueError('Non-finite Cartesian target or wrist-roll offset outside ±0.35 rad')
        n=self._native
        r,q,yaw=p.getEulerFromQuaternion(self._nominal)
        # Only the native IK orientation target is set. No joint/body pose,
        # velocity, clock, reward, or object state is written here.
        n.orientation=p.getQuaternionFromEuler((r+vals[3],q,yaw))
        try:return n.move(*vals[:3])
        finally:n.orientation=self._nominal
    def grip(self,closed,effort_N=None):
        if not isinstance(closed,bool):raise ValueError('closed must be bool')
        return self._native.grip(closed,effort_N)
    def wait(self,seconds):return self._native.wait(seconds)
