from env.scene import ROOM_X,ROOM_Y
def supported_slot(i,pose,contacts,speed,held):
 if held or speed>.12 or not .84<pose[2]<.91:return None
 for room,x in ROOM_X.items():
  if abs(pose[0]-x)<.09 and abs(pose[1]-ROOM_Y[i])<.1 and (f"instrument_{i}",f"table_top_{room}_{i}") in contacts:return room
 return None
def survey_zone(pose,held):
 if not held:return None
 for room,x in ROOM_X.items():
  if abs(pose[0]-x)<.10 and abs(pose[1]-ROOM_Y[0])<.105 and .88<pose[2]<1.04:return room
 return None
