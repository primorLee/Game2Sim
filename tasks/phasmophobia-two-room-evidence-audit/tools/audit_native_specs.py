"""Published native physical specification cross-check on retained actual traces."""
import argparse, gzip, json
from pathlib import Path
import numpy as np

def rotate(q,p):
    w=q[:,:1];v=q[:,1:]
    return p+2*np.cross(v,np.cross(v,p)+w*p)

def audit(records):
    kp=np.array([2000]*4+[500]*3);kv=np.array([100]*4+[50]*3)
    nominal=np.array([32]*4+[13]*3)
    peak=np.array([54]*4+[34]*3)
    fault=np.array([105]*4+[52]*3)
    torque=np.zeros(7);max_v=np.zeros(10);base_v=site_v=0;count=0;over=np.zeros(7,dtype=int);over_nom=np.zeros(7,dtype=int)
    for p in sorted(records.glob('*.jsonl.gz')):
        with gzip.open(p,'rt') as fp:rows=[json.loads(l) for l in fp]
        count+=len(rows)
        q=np.array([r['qpos'][3:10] for r in rows]);v=np.array([r['qvel'][:10] for r in rows]);u=np.array([r['ctrl'][3:10] for r in rows])
        t=np.abs(kp*(u-q)-kv*v[:,3:]);torque=np.maximum(torque,t.max(axis=0))
        over+=(t>peak).sum(axis=0);over_nom+=(t>nominal).sum(axis=0)
        max_v=np.maximum(max_v,np.abs(v).max(axis=0));base_v=max(base_v,float(np.linalg.norm(v[:,:2],axis=1).max()))
        def site(i):return np.array([r['body_pos'][i] for r in rows]),np.array([r['body_quat'][i] for r in rows])
        b,bq=site(1);w,wq=site(9);world=w+rotate(wq,np.array([0,0,-.181525]));bq[:,1:]*=-1;local=rotate(bq,world-b)
        dt=np.diff([r['t'] for r in rows]);dist=np.linalg.norm(np.diff(local,axis=0),axis=1)
        site_v=max(site_v,float((dist[dt>0]/dt[dt>0]).max()))
    assert count==32779 and not over.any() and not over_nom.any()
    return dict(sampled_states=count,measured_hard_limits_nm=fault.tolist(),separate_motor_peak_nm=peak.tolist(),
        conservative_motor_nominal_nm=nominal.tolist(),sampled_reconstructed_pd_preclip_max_nm=torque.tolist(),
        sampled_exceed_peak=over.tolist(),sampled_exceed_nominal=over_nom.tolist(),sampled_abs_qvel_max=max_v.tolist(),
        sampled_base_speed_max_m_s=base_v,sampled_arm_relative_pinch_speed_max_m_s=site_v,
        source='https://www.kinovarobotics.com/uploads/User-Guide-Gen3-R07.pdf#page=26',
        hard_limit_source='https://www.kinovarobotics.com/uploads/User-Guide-Gen3-R07.pdf#page=129',
        general_joint_speed_source='https://www.kinovarobotics.com/uploads/User-Guide-Gen3-R07.pdf#page=103',
        arm_speed_payload_source='https://www.kinovarobotics.com/product/gen3-robots',
        grip_source='https://assets.robotiq.com/website-assets/support_documents/document/online/2F-85_2F-140_TM_InstructionManual_HTML5_20190206.zip/2F-85_2F-140_TM_InstructionManual_HTML5/Content/6.%20Specifications.htm',
        caveat='Sampled replay quantities only, not every integration tick, firmware certification or hardware force measurements. Native modeled tendon actuator effort is not comparable directly to fingertip force. Planar base force caps are simulation limits, not verified physical motor ratings.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('records',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();a.output.write_text(json.dumps(audit(a.records),indent=2)+'\n')
