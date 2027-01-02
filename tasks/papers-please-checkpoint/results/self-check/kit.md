# One shift at the inspection booth (after the game Papers, Please)

You are the inspector of a border booth. You control a wheeled robot with one arm behind a desk. Six entrants come to the window, one after the other. Each slides a passport into the inbound tray. You decide with a stamp whether the person may enter, and give the passport back through the return tray.

## Rules

- Today's date and the bulletin of the day are on the calendar on the desk, and every `look` gives them as numbers. The bulletin names one nationality whose entrants are denied today. Expired passports are denied too. A passport that expires today is still valid. Everybody else is approved.
- A passport needs the approve stamp or the deny stamp, pressed on it while it lies on the green pad. A passport that comes back without a stamp, with both stamps, or with the wrong one is a citation.
- An entrant who was processed correctly pays 5 credits. The first two citations of a shift are warnings. The third one costs 5 credits and ends the shift as failed.
- At the end of the shift your wages have to pay the costs of the day, 30 credits for rent, food, and heat. If they do not, the shift has failed.
- The next entrant comes 1 s after the last passport has gone back.
- The booth closes after 480 s. Time runs only while a tool acts.

**Goal:** all six entrants are processed, and the shift is completed.

## The robot and the desk

The robot drives sideways along the desk and works with one arm and a two-finger hand, which holds one thing at a time. The places, from left to right as the robot sees them (y in metres): `inbound` the tray of the incoming passports (0.55), `pad` the green pad where a passport is read and stamped (0.20), `approve_stamp` the green stamp (-0.10), `stamp_bar` the black tab of the stamp bar (-0.20), `deny_stamp` the red stamp (-0.30), `return` the tray for passports that go back (-0.58). Both stamps stand on the stamp bar. At the start the bar is pushed in under a steel hood, where the hand cannot reach the stamps. The robot starts at `pad` with an empty hand, and the first passport lies in the inbound tray.

## Tools

- `look(camera)`: the picture of a camera (`robot_head`, `player`, `desk_top`) and the numbers of the booth: `date`, `bulletin` (`banned_nationality`, `expired_passports`), `clock_s`, `shift_s`, `credits`, `citations`, `processed`, `entrants`.
- `read_passport()`: the data page of the passport that lies on the pad. The robot has to stand at the pad. Answer: `{"passport": {"name", "nationality", "expires", "number"}}`, dates as YYYY-MM-DD, or `{"passport": None, "note": ...}`.
- `go(place)`: drives to one of the six places. Answer: `{"at": place}`.
- `pull_bar()`: at `stamp_bar`, grips the tab and pulls the bar out. Answer: `{"bar_out_mm": ...}`, 170 when it is all the way out.
- `pick()`: grips and lifts what lies at the place where the robot stands. Answer: `{"finger_gap_mm": ...}`, the gap between the fingers, near 0 when they closed on nothing.
- `place()`: lays what the hand holds down at the place where the robot stands, and opens the hand. Answer: `{"placed_at": place}`.
- `press_stamp()`: at the pad, with a stamp in the hand: presses it down on the passport and lifts it again. Answer: `{"pressed": True}` or an error.
- `release()`: opens the hand.
- `wait(seconds)`: stands still, at most 30 s. Answer: `{"clock_s": ...}`.

## Pictures

`robot_head.png`, `player.png`, and `desk_top.png` show the start of this shift from the three cameras.
