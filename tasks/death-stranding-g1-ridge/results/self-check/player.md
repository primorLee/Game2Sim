Play a delivery simulator on three different robots. Output a single Python fenced code block containing ONLY def attempt(robot): with a general strategy. No imports, no private attributes, no writing to the robot, no text explanation. The only input is robot. Your script is run unmodified once per robot.
The order is to deliver all six rare metal cases in usable condition to the Distribution Center 50 m west, and bring it online. Each case below 100% damage counts and earns up to 100 likes minus damage. Start at 0 s with 0 likes, five 1.8 kg cases attached, one on intake. Watchdog 165 s. Cameras in start-*/0.jpg (intake), 1.jpg (eyes) show start. Numeric wrist map available throughout instead of vision.
Public API:
robot.done (boolean attribute, stop when true), robot.load_kg (float), robot.station (int, 0 to 4 inclusive).
robot.collect() returns bool for releasing and settling ONE case at an unlocked destination.
robot.confirm() touches delivery panel to unlock rack at destination.
robot.wait(seconds)
robot.connect() operates network terminal when empty at destination.
robot.load() attempts two-hand loading and gate push before departure, returns bool.
robot.survey() returns current leg dict with board (3 [warning, grade_percent] pairs in lane order, warning 1 means scanner danger or no bridge support, 0 means clear), rough_mm (3 roughness values), bank_deg, center and crest. Never modify it.
robot.cross(lane, scan, speed=0.91, cruise=0.91, balance=True, escape=True, deploy=True, dodge=0, offset=0.0) travels past the current obstacle on lane index 0/1/2 with a current survey dict as scan. speed near crest and cruise elsewhere in m/s must each be 0.4 to 1.25. balance controls rack, escape sprints during pursuit, deploy pushes ladder at river, dodge may be -1 or 1 for sidestep during lock, offset within 0.16 m. No return value.
robot.dock() required once after each cross to reach next station, including at final destination. No return value.
Terrain in order: ridge, cargo patrol pursuing nearby couriers (contact risks losing shipment), timefall and sound-sensitive creatures (hearing above 0.62 m/s), river with one deployable ladder, final hillside. Falling or losing cargo ends run.
