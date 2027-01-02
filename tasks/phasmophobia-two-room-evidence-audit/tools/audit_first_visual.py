"""Independently audit the newly captured first-robot trial traces and old physical endpoints."""
import argparse,csv,gzip,hashlib,json
from pathlib import Path
from collections import Counter
def main():
 p=argparse.ArgumentParser();p.add_argument("--prior",type=Path);p.add_argument("--recordings",type=Path,required=True);a=p.parse_args()
 root=Path(__file__).resolve().parents[1]
 rows=list(csv.DictReader((root/"results/trials.csv").open()))
 assert len(rows)==64 and len(set((r["seed"],r["condition"],r["trial"]) for r in rows))==64
 counts=Counter((r["condition"],r["completed"]) for r in rows)
 assert counts==Counter({("win","1"):16,("lose","0"):16,("lose_rule_off","1"):16,("shortcut","0"):16})
 assert all(r["timed_out"]=="0" and not r["prohibited_action"] for r in rows)
 digest={r["code"] for r in rows};assert len(digest)==1
 out={"runtime":next(iter(digest)),"current_rows":len(rows),"completion":{"win":16,"lose":0,"lose_rule_off":16,"shortcut":0},"replay":{}}
 out["physical_journal_metrics"]={}
 out["winning_progress"]={}
 for r in rows:
  metrics=json.JSONDecoder().raw_decode(r["notes"].split("journal physical metrics ",1)[1])[0];events=[json.loads(l) for l in (root/r["trace_ref"]).read_text().splitlines()]
  acts={e.get("action") for e in events if e["event"]=="action"}
  if r["condition"]=="shortcut":
   assert not metrics["hand_contacts"] and not any(e["event"]=="journal_selected" for e in events)
  else:
   assert max(metrics["max_travel_m"])<=.019
   assert metrics["hand_peak_normal_N"]<10. and metrics["other_peak_normal_N"]<10.
   assert {"drive","scan","press"}<=acts and metrics["hand_contacts"]>0
   assert sum(x>=.007 for x in metrics["max_travel_m"])>=1
   assert any(e["event"]=="journal_selected" for e in events)
   if r["condition"]=="win":
    scored=[e for e in events if e.get("scored_subgoal")]
    unique={ (e["event"],e.get("room"),e.get("instrument")) for e in scored}
    assert len(scored)>=8 and len(unique)>=8 and events[-1]["journal_confirmed"]
    assert {e["room"] for e in scored if e["event"]=="survey_sample"}=={"A","B"}
    assert {e["instrument"] for e in scored if e["event"]=="instrument_deployed"}=={"thermometer","emf","book"}
    assert {e["instrument"] for e in scored if e["event"]=="evidence_observed"}=={"thermometer","emf","book"}
    kinds={k:sum(e.get("action")==k for e in events if e["event"]=="action") for k in ("drive","scan","press")}
    assert all(kinds.values())
    out["winning_progress"][r["seed"]]=dict(scored_subgoal_events=scored,scored_subgoal_count=len(scored),unique_scored_subgoals=len(unique),qualifying_action_counts=kinds,qualifying_action_kind_count=len(kinds),trace_ref=r["trace_ref"])
  out["physical_journal_metrics"][f'{r["condition"]}-{r["seed"]}']=metrics
 if a.prior:
  old={ (r["seed"],r["condition"],r["trial"]):r for r in csv.DictReader((a.prior/"results/trials.csv").open())}
  eq=[];endpoint_equal=0;differences=[]
  for r in rows:
   prev=old[(r["seed"],r["condition"],r["trial"])]
   k=["start","completed","timed_out","seconds","source_score","benchmark_score","prohibited_action","notes"]
   changed=[x for x in k if r[x]!=prev[x]]
   if changed:differences.append({"seed":r["seed"],"condition":r["condition"],"fields":changed})
   else:endpoint_equal+=1
   same=(root/r["trace_ref"]).read_bytes()==(a.prior/prev["trace_ref"]).read_bytes()
   eq.append(same)
  out["prior_physical_rows_equal"]=endpoint_equal
  out["prior_physical_differences"]=differences
  out["prior_event_traces_byte_identical"]=sum(eq)
 for r in rows:
  c,s=r["condition"],int(r["seed"])
  if c!="win" and not (c=="lose" and s==0):continue
  n=f"{'win' if c=='win' else 'loss'}-{s:02}.jsonl.gz";f=a.recordings/n
  assert f.is_file()
  all_events=[];frames=0;gripped=0;last=None;first=None;press_samples=[];selected_event=[];cabinet_contact_peak=0.;cabinet_contacts=0;held_scan_samples=[]
  with gzip.open(f,"rt") as stream:
   for line in stream:
    x=json.loads(line);t=x["t"]
    assert all(k in x for k in ("qpos","qvel","ctrl","contacts","act","score","events","grip_skus","body_pos","body_quat"))
    if last is not None:assert t>=last
    else:first=t
    all_events.extend(x["events"]);frames+=1;last=t
    selected_event.extend(e for e in x["events"] if e["event"]=="journal_selected")
    for item in x["contacts"]:
     if any((g or "").startswith(("journal_cabinet","journal_backplate","journal_stop")) for g in item[:2]):
      cabinet_contacts+=1;cabinet_contact_peak=max(cabinet_contact_peak,item[4][0])
    if x["act"]=="press":
     for j,v in enumerate(x["journal_state"]["button_travel_m"]):
      if v>=.007:
       actual=[c for c in x["contacts"] if f"journal_button_{j}" in c[:2] and any((g or "").startswith(("left_pad","right_pad")) for g in c[:2])]
       if actual:press_samples.append({"t":t,"button":j,"travel_m":v,"peak_normal_N":max(c[4][0] for c in actual)})
    if x["act"]=="scan" and 0 in x["grip_skus"]:
     pads=[c for c in x["contacts"] if "instrument_0" in c[:2] and any((g or "").startswith(("left_pad","right_pad")) for g in c[:2])]
     if any(any((g or "").startswith("left_pad") for g in c[:2]) for c in pads) and any(any((g or "").startswith("right_pad") for g in c[:2]) for c in pads):
      held_scan_samples.append({"t":t,"frame":frames-1,"pad_names":sorted({g for c in pads for g in c[:2] if (g or "").startswith(("left_pad","right_pad"))})})
    if x["grip_skus"]:
     for i in x["grip_skus"]:
      obj=f"instrument_{i}";pairs=set()
      for item in x["contacts"]:
       a1,b1=item[:2];pairs.add((a1,b1));pairs.add((b1,a1))
      assert any((obj,f"left_pad{k}") in pairs for k in (1,2)),(s,t,obj)
      assert any((obj,f"right_pad{k}") in pairs for k in (1,2)),(s,t,obj)
      gripped+=1
  assert frames>100 and first==0. and abs(last-float(r["seconds"]))<.0011 and gripped>0
  expected=[json.loads(l) for l in (root/r["trace_ref"]).read_text().splitlines()]
  assert all_events==expected,(n,len(all_events),len(expected))
  assert len(selected_event)==1 and press_samples
  assert cabinet_contact_peak<10.,(n,cabinet_contacts,cabinet_contact_peak)
  which=("Shade","Myling","Revenant").index(selected_event[0]["choice"])
  matching=[x for x in press_samples if x["button"]==which and abs(x["t"]-selected_event[0]["t"])<=.15]
  assert matching,(n,selected_event,press_samples)
  if c=="win":
   row=out["winning_progress"][r["seed"]];scan_proof=[]
   for ev in row["scored_subgoal_events"]:
    if ev["event"]=="survey_sample":
     candidates=[x for x in held_scan_samples if abs(x["t"]-ev["t"])<=.15]
     assert candidates,(n,ev)
     scan_proof.append({"event":ev,"nearest_actual_held_native_contact":min(candidates,key=lambda x:abs(x["t"]-ev["t"]))})
   assert len(scan_proof)==2
   row.update(raw_record=n,raw_record_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),physical_held_scan_evidence=scan_proof,physical_journal_press_evidence=min(matching,key=lambda x:abs(x["t"]-selected_event[0]["t"])),journal_selection_event=selected_event[0])
  out["replay"][n]={"frames":frames,"final_s":last,"opposed_contact_object_frames":gripped,"selected_event":selected_event[0],"cabinet_contact_samples":cabinet_contacts,"cabinet_peak_normal_N":cabinet_contact_peak,"physical_press_sample":min(matching,key=lambda x:abs(x["t"]-selected_event[0]["t"])),"sha256":hashlib.sha256(f.read_bytes()).hexdigest()}
 assert len(out["replay"])==17 and len(out["winning_progress"])==16
 out["minimum_unique_scored_subgoals"]=min(x["unique_scored_subgoals"] for x in out["winning_progress"].values())
 out["minimum_qualifying_action_kinds"]=min(x["qualifying_action_kind_count"] for x in out["winning_progress"].values())
 assert out["minimum_unique_scored_subgoals"]>=5 and out["minimum_qualifying_action_kinds"]>=3
 out["total_frames"]=sum(x["frames"] for x in out["replay"].values())
 print(json.dumps(out,indent=2))
if __name__=="__main__":main()
