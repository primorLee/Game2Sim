"""Reference plans share all manipulation primitives, differing in viewpoint choice.
The reference evaluator has privileged layout state; external agents use the camera API.
"""
import numpy as np
from scipy.spatial.transform import Rotation

def sequence(L,reposition):
    """Yield physical, time-bounded actions; no object state is directly set."""
    x,y=L['tool_x'],L['tool_y'];ys,zs=L['ys'],L['zs']
    R=np.diag([1,-1,-1])
    yield 'switch_approach',np.array([.37,-.41,.46]),R,3.
    yield 'grasp',195,None,1.
    yield 'press_switch',np.array([.37,-.41,.315]),R,2.
    yield 'switch_retract',np.array([.37,-.41,.46]),R,2.
    yield 'grasp',0,None,1.
    yield 'approach',np.array([x,y,.48]),R,3.
    yield 'descend',np.array([x,y,.339]),R,2.
    yield 'grasp',195,None,1.
    yield 'lift',np.array([x,y,.50]),R,2.
    for side,cy in enumerate(ys):
        if side==1 and reposition:
            for ty in ys:yield 'reposition',np.array([.29,ty,zs[-1]-.007]),R,2.5
        for row in ([0,1,2] if side==0 else [2,1,0]):
            z=zs[row];vantage=cy if reposition else ys[0]
            pos=np.array([.48,vantage,z-.007])
            yaw=np.arctan2(cy-pos[1],.89-pos[0])
            yield 'aim',pos,Rotation.from_rotvec([0,0,yaw]).as_matrix()@R,2.5
            yield 'spray',None,None,.28

def win(layout):return sequence(layout,True)
def lose(layout):return sequence(layout,False)
def shortcut(layout):
    yield 'spray_unheld',None,None,.28
def nothing(layout):
    yield 'wait',None,None,1.
