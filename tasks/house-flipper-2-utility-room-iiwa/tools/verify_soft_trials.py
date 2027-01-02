"""Independent exact-table, native rate, physical deformable trace and control audit."""
import ast,csv,gzip,hashlib,json,math,sys,tarfile
from pathlib import Path
from collections import defaultdict
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root))
from env import softface
from env.room import FINGERS as FINGER_LINKS
rows={(x['condition'],int(x['seed'])):x for x in csv.DictReader((root/'results/trials.csv').open())}
seeds=range(101,117)
expected={'win':(1,100,''),'lose':(0,round(7*100./11,6),'wrong_finish_submission'),'lose_rule_off':(1,100,''),'shortcut':(0,0,'incomplete_submission')}
assert set(rows)=={(c,s) for c in expected for s in seeds}
digests={r['code'] for r in rows.values()};assert len(digests)==1,digests
expected_code=sys.argv[2] if len(sys.argv)>2 else next(iter(digests));assert digests=={expected_code}
archive_path=Path(sys.argv[3]) if len(sys.argv)>3 else None
archive=tarfile.open(archive_path,'r') if archive_path is not None else None
is_wheeled='wheeled' in root.name
rate_records=[]
for (condition,seed),r in rows.items():
    completed,score,prohibited=expected[condition]
    assert (int(r['completed']),int(r['timed_out']),float(r['benchmark_score']),r['prohibited_action'])==(completed,0,score,prohibited),r
    assert float(r['source_score'])==completed
    a=json.loads((root/f'results/rate-audit/{condition}-{seed}.json').read_text())
    assert a['score']==score and a['completed']==bool(completed) and not any(a['raw_joint_tick_excess']),a
    if is_wheeled:
        assert a['wheel_actuator_torque_peak_nm']<=2.00001 and a['base_speed_peak_m_s']<=.13 and a['drive_tire_contact_ticks']>500
    rate_records.append(a)
for s in seeds:assert len({rows[(c,s)]['start'] for c in expected})==1,s
assets=[]
actuator_caps=[140, 140, 120, 110, 70, 32, 32, 20, 20]
peak_recorded_motor_load=[0.]*len(actuator_caps)
for seed in seeds:
    path=root/f'recordings/win-{seed}.jsonl.gz'
    n=0;accepted=0;motion=0;soft_cells=defaultdict(set);jam=0;events=[];held_frames=0;last_t=-1.;trash_proof={};button_proof=[];dust_proof=[];dust_native_contact=set();dust_native_force=set();dust_native_lift=set();previous_vac=None;previous_t=None
    compressed=path.open('rb') if path.is_file() else archive.extractfile(path.name)
    with compressed, gzip.open(compressed,'rt') as raw:
        for line in raw:
            r=json.loads(line);n+=1
            assert r['t']>=last_t;last_t=r['t']
            assert len(r['joints'])==9 and len(r['poses'])==11
            for j,state in enumerate(r['joints']):
                load=abs(state[3]);peak_recorded_motor_load[j]=max(peak_recorded_motor_load[j],load)
                assert load<=actuator_caps[j]+.005,(seed,r['t'],j,load,actuator_caps[j])
            assert set(r['soft_nodes'])=={'cloth','sage','ochre'} and set(r['soft_velocities'])=={'cloth','sage','ochre'}
            assert all(len(v)==25 for v in r['soft_nodes'].values()) and len(r['coupon_joint_states'])==7
            assert all(math.isfinite(x) and abs(x)<2.5 for group in r['soft_nodes'].values() for node in group for x in node)
            if is_wheeled:assert len(r['mobile_base']['wheels'])==2
            held_frames+=bool(r['held'])
            events.extend(v for v in r['events'] if v['event']!='command')
            for key,values in r['coverage'].items():
                tag,material=ast.literal_eval(key)
                if tag.startswith(('paint','stain')):soft_cells[tag].update(values)
            # Author-side raw audit of actual native suction, contact, lift
            # and physical stable waste support, separate from wiping/press.
            v=r['vacuum_physical'];assert len(v['force_ticks'])==len(v['intake_contact_ticks'])==4
            assert all(0<=z<=v['force_ticks'][j] for j,z in enumerate(v['intake_contact_ticks']))
            if previous_vac is not None:
                delta_ticks=max(0,round((r['t']-previous_t)*240))+1
                for k in ('force_ticks','intake_contact_ticks'):
                    assert all(0<=x-y<=delta_ticks for x,y in zip(v[k],previous_vac[k])),(seed,r['t'],k)
            previous_vac=v;previous_t=r['t']
            if v['actual_force_samples']:
                assert v['motor_on'] and v['actual_held'] and 'vacuum_body' in r['held']
            for j,f,position in v['actual_force_samples']:
                assert 0<=j<4 and 0<math.sqrt(sum(x*x for x in f))<=.03600001
                dust_native_force.add(j)
                assert all(math.isfinite(x) for x in position)
            for j in range(4):
                tag='dust'+str(j)
                if r['poses'][tag][0][2]>=.028 and v['force_ticks'][j]>0:dust_native_lift.add(j)
                if v['motor_on'] and any(set(c[:2])=={tag,'vacuum_body'} and c[6]>0 for c in r['contacts']):dust_native_contact.add(j)
            for event in r['events']:
                if event['event']=='dust_zone_vacuumed':
                    assert event['particles']==4 and v['dust_cleaned'] and not v['motor_on'] and v['currently_supported']==[0,1,2,3]
                    assert all(x>=20 for x in v['force_ticks']) and all(x>=20 for x in v['intake_contact_ticks']) and all(x>=.028 for x in v['max_lift_m'])
                    assert all(x>=8 for x in v['cup_support_ticks'])
                    samples=[]
                    for j in range(4):
                        tag='dust'+str(j);x,y,z=r['poses'][tag][0]
                        speed=math.sqrt(sum(k*k for k in r['velocities'][tag][0]))
                        c=[q for q in r['contacts'] if set(q[:2])=={tag,'dust_cup'} and q[6]>.0001]
                        assert abs(x-.41)<.046 and abs(y-.214)<.034 and .029<z<.065 and speed<.03 and c,(seed,r['t'],j)
                        samples.append({'particle':j,'native_pos_m':[x,y,z],'speed_m_s':speed,'physical_cup_normal_N':max(q[6] for q in c)})
                    dust_proof.append({'t':r['t'],'force_ticks':v['force_ticks'],'native_intake_contact_ticks':v['intake_contact_ticks'],'native_lift_m':v['max_lift_m'],'stable_cup_support_ticks':v['cup_support_ticks'],'actual_particles':samples})
            # Count only independently scored subgoals, and validate the
            # non-grasp/place action kinds from actual native trace evidence.
            for event in r['events']:
                if event['event']=='trash_collected':
                    tag='trash'+str(event['index']);x,y,z=r['poses'][tag][0]
                    speed=math.sqrt(sum(v*v for v in r['velocities'][tag][0]))
                    contacts=[c for c in r['contacts'] if tag in c[:2] and any(str(v).startswith('static:') for v in c[:2]) and c[6]>.035]
                    assert tag not in r['held'] and .35<x<.47 and -.21<y<.17 and .04<z<.08 and speed<.05 and contacts,(seed,r['t'],tag)
                    trash_proof[tag]={'t':r['t'],'actual_pos_m':[x,y,z],'speed_m_s':speed,'contact_normal_n':max(c[6] for c in contacts)}
                elif event['event']=='submit_button':
                    robot_tags={'panda','kuka-iiwa14-r820','ufactory-xarm6'}
                    native=[]
                    for c in r['contacts']:
                        if c[0] in robot_tags and str(c[1]).startswith('static:') and c[3]==0 and c[2] in FINGER_LINKS and c[6]>.035:native.append(c)
                        if c[1] in robot_tags and str(c[0]).startswith('static:') and c[2]==0 and c[3] in FINGER_LINKS and c[6]>.035:native.append(c)
                    assert native,(seed,r['t'],'physical submit native finger contact missing')
                    button_proof.append({'t':r['t'],'native_finger_button_normal_n':max(c[6] for c in native)})

            if n%20==0 or r['soft_load_bearing_contacts']:
                for group in r['soft_nodes'].values():
                    for a,b,_ in softface.EDGES:
                        rest=math.dist(softface.POINTS[a],softface.POINTS[b])
                        change=abs(math.dist(group[a],group[b])-rest)
                        motion=max(motion,change)
            for hit in r['soft_load_bearing_contacts']:
                material,tag=hit['tool'],hit['surface']
                assert material in r['held'] and hit['force_N']>=.10
                actual=[c for c in r['contacts'] if any(isinstance(v,str) and v.startswith('flex:'+material+':') for v in c[:2]) and tag in c[:2] and c[6]>.0]
                native_force=sum(c[6] for c in actual)
                assert native_force>=.10-1e-6,(r['t'],hit,native_force)
                reaction=abs(r['coupon_joint_states'][tag][3])
                assert abs(reaction-hit['force_N'])<.001
                assert not any({c[0],c[1]}=={material,tag} and c[6]>.05 for c in r['contacts'])
                accepted+=1
    assert n>1000 and held_frames>0 and accepted>0 and motion>.0003,(seed,n,accepted,motion)
    assert r['source_score']==1 and r['benchmark_score']==100
    assert abs(last_t-float(rows[('win',seed)]['seconds']))<.00051
    assert sum(x['event']=='work_order_completed' for x in events)==1
    assert set(trash_proof)=={'trash0','trash1','trash2'}
    assert set(soft_cells)=={*(f'stain{i}' for i in range(3)),*(f'paint{i}' for i in range(4))}
    assert all(v=={0,1,2} for v in soft_cells.values())
    assert len(button_proof)==1 and len(dust_proof)==1
    assert dust_native_force==dust_native_contact==dust_native_lift==set(range(4)),(seed,dust_native_force,dust_native_contact,dust_native_lift)
    assert {e['index'] for e in events if e['event']=='trash_collected'}=={0,1,2}
    assert {e['index'] for e in events if e['event']=='stain_removed'}=={0,1,2}
    assert {e['index'] for e in events if e['event']=='patch_painted'}=={0,1,2,3}
    # Wiping and applying paint share one independent low-level compliance
    # mechanism. Press is a second distinct button action. Grasp, place,
    # carry and ordinary arm motion are not counted as independent kinds.
    independent_action_kinds=['force-validated compliant surface wiping/application','native suction-powered dust removal','physical submit-button press']
    scoring_subgoals=11

    source=path.open('rb') if path.is_file() else archive.extractfile(path.name)
    with source as raw:
        digest=hashlib.sha256()
        while chunk:=raw.read(1024*1024):digest.update(chunk)
        sha=digest.hexdigest()
    assets.append({'file':path.name,'sha256':sha,'obs_frames':n,'held_frames':held_frames,'actual_measured_soft_contacts':accepted,'max_mesh_edge_deformation_m':motion,'seconds':last_t,'scored_subgoals':scoring_subgoals,'independent_action_kinds':independent_action_kinds,'trace_ref':rows[('win',seed)]['trace_ref'],'trash_contact_proof':trash_proof,'button_contact_proof':button_proof,'dust_native_physical_proof':dust_proof,'physical_surface_bins':{k:sorted(v) for k,v in soft_cells.items()}})
print(json.dumps({'runtime':expected_code,'trials':len(rows),'win_results':16,'lose_results':16,'rule_off_results':16,'shortcut_results':16,
                  'recordings':assets,'actual_integrator_ticks':sum(v['solver_ticks_including_settle'] for v in rate_records),
                  'max_joint_rates':[max(v['actual_native_peak'][i] for v in rate_records) for i in range(9)],
                  'zero_native_joint_rate_violations':True,'minimum_actual_scored_subgoals_each_win':min(v['scored_subgoals'] for v in assets),'minimum_independent_non_grasp_place_action_kinds_each_win':min(len(v['independent_action_kinds']) for v in assets),'recorded_actual_actuator_caps_nm_or_n':actuator_caps,'peak_recorded_actual_motor_load_nm_or_n':peak_recorded_motor_load},indent=2))
