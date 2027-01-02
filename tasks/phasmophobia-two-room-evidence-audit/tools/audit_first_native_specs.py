"""Memory-bounded native-spec audit on all newly produced physical states."""
import argparse,math,gzip,json
from pathlib import Path
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def rotate(q,p):
 w,*v=q;vp=cross(v,p);vv=cross(v,tuple(a+w*b for a,b in zip(vp,p)))
 return tuple(a+2*b for a,b in zip(p,vv))
def main():
 p=argparse.ArgumentParser();p.add_argument('records',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
 kp=[2000]*4+[500]*3;kv=[100]*4+[50]*3;nom=[32]*4+[13]*3;peak=[54]*4+[34]*3;fault=[105]*4+[52]*3
 torque=[0.]*7;maxv=[0.]*10;n=0;base=0.;site_speed=0.;over_nom=[0]*7;over_peak=[0]*7;force=0.;surface=(0.,None);surface_noninstrument=(0.,None);instrument=(0.,None)
 for path in sorted(a.records.glob('*.jsonl.gz')):
  last_t=None;last_local=None
  with gzip.open(path,'rt') as fs:
   for line in fs:
    r=json.loads(line);n+=1
    q=r["qpos"][3:10];v=r["qvel"][:10];u=r["ctrl"][3:10]
    vals=[abs(x*(a-b)-y*c) for x,y,a,b,c in zip(kp,kv,u,q,v[3:])]
    for j,val in enumerate(vals):
     torque[j]=max(torque[j],val);over_nom[j]+=val>nom[j];over_peak[j]+=val>peak[j]
    for j,val in enumerate(v):maxv[j]=max(maxv[j],abs(val))
    base=max(base,math.hypot(*v[:2]))
    b,bq=r["body_pos"][1],r["body_quat"][1]
    w,wq=r["body_pos"][9],r["body_quat"][9]
    p=rotate(wq,(0,0,-.181525))
    local=rotate((bq[0],-bq[1],-bq[2],-bq[3]),tuple(x+y-z for x,y,z in zip(w,p,b)))
    if last_t is not None and r["t"]>last_t:site_speed=max(site_speed,math.dist(local,last_local)/(r["t"]-last_t))
    last_t=r["t"];last_local=local
    for c in r["contacts"]:
     if len(c)>4:
      impact=float(c[4][0]);ip=any((g or "").startswith("instrument_") for g in c[:2]);sp=any((g or "").startswith(("kit_","table_")) for g in c[:2]);ref=[path.name,r["t"],*c[:2]]
      if ip and any((g or "").startswith(("left_pad","right_pad")) for g in c[:2]):force=max(force,impact)
      if ip and impact>instrument[0]:instrument=(impact,ref)
      if sp and impact>surface[0]:surface=(impact,ref)
      if sp and not ip and impact>surface_noninstrument[0]:surface_noninstrument=(impact,ref)
 out=dict(sampled_states=n,measured_hard_limits_nm=fault,separate_motor_peak_nm=peak,conservative_motor_nominal_nm=nom,
  sampled_reconstructed_pd_preclip_max_nm=torque,sampled_exceed_peak=over_peak,sampled_exceed_nominal=over_nom,
  sampled_abs_qvel_max=maxv,sampled_base_speed_max_m_s=base,sampled_arm_relative_pinch_speed_max_m_s=site_speed,
  sampled_instrument_native_pad_normal_N_max=force,sampled_any_instrument_normal_N_max=instrument,sampled_any_kit_table_normal_N_max=surface,sampled_noninstrument_kit_table_normal_N_max=surface_noninstrument,
  source="https://www.kinovarobotics.com/uploads/User-Guide-Gen3-R07.pdf#page=26",
  hard_limit_source="https://www.kinovarobotics.com/uploads/User-Guide-Gen3-R07.pdf#page=129",
  caveat="Sampled reconstructed native dynamics in this simulated controller. Measured contact normal force is not the motor output torque. No actual hardware or all-tick certification.")
 assert n>30000 and not any(over_peak) and not any(over_nom)
 a.out.write_text(json.dumps(out,indent=2)+"\n")
if __name__=="__main__":main()
