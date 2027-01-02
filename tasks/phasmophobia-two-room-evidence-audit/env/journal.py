"""Shared physically triggered journal selection for every named embodiment."""
import math
from env.rules import KINDS
from env.scene import JOURNAL_THRESHOLD
def journal_init(robot,hand_geoms):
 robot.journal_qids=[int(robot.model.joint(f"journal_button_slide_{i}").qposadr[0]) for i in range(3)]
 robot.journal_geom_ids=[int(robot.model.geom(f"journal_button_{i}").id) for i in range(3)]
 robot.journal_hand_ids={int(g) if isinstance(g,int) else int(robot.model.geom(g).id) for g in hand_geoms}
 robot.journal_dwell={i:0 for i in range(3)}
def journal_tick(robot):
 # Physical 7mm travel sustained on three actual 8ms detector samples
 # and contact with the robot's hand. Tools, scene and body collisions
 # cannot register a selection, nor can a named command alone.
 for i,g in enumerate(robot.journal_geom_ids):
  supported=robot.action=="press" and robot.data.qpos[robot.journal_qids[i]]>=JOURNAL_THRESHOLD
  if supported:
   supported=any((int(c.geom1)==g and int(c.geom2) in robot.journal_hand_ids)
               or (int(c.geom2)==g and int(c.geom1) in robot.journal_hand_ids) for c in robot.data.contact)
  robot.journal_dwell[i]=robot.journal_dwell[i]+1 if supported else 0
  if robot.journal_dwell[i]>=math.ceil(3*robot.rule.time_scale):robot.rule.mark_journal(KINDS[i])
def journal_snapshot(robot):
 return {"selected":robot.rule.journal_selected,"button_travel_m":[round(float(robot.data.qpos[q]),6) for q in robot.journal_qids]}
