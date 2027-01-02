# Field Relay 04 / player card

You are the independent controller designer for a fresh round of a cooperative robot puzzle. Write one Python function for a simulator runner. The same program plays four teams consisting of three Panda arms, three UR5e, three xArm7, or Panda A + mobile Stretch B + standing G1 C. Different trials vary the colors, physical tolerances, insert, timing, and clues. You have no game files or prior trajectories. Attached A/B/C images are camera samples on a different setup and a different printed table. The live sensor methods below read current observations, not these samples.

## Game

Time limit 180 simulation seconds, starting at 0 of 8 with zero marks and the cover shut. Only A may operate the case. A cannot see colors, B cannot receive messages, C cannot send any messages. Each of the four neutral color selectors must be moved to its correct vertical detent according to its color on C's printed page. Each different correct selector gives one point, repeats give none. There is also a sequence of four direction clues. A feels a number, B sees a lamp color; C's printed page has the direction for each combination. The clue changes when the button registers. Every correct direction adds a point. A wrong input adds a strike and resets that unfinished module to zero. Three strikes, or reaching the end of the independent rising handle's track, end the game. It rises continuously after the cover opens and travels from the bottom to the end in about 24 s. Its visible meter is 0 to 10. Light and radio outages may interrupt perception and communication for up to 10 s. Each has a separate physical recovery target. The round ends at 8 advances, at a loss or at timeout.

## Tool contract

Write `def MODEL_NAME(team):`. Inside, use `from env.player import Pad` followed by `p = Pad(team)`. No other imports. The engine supplies one team. Never inspect team or private fields, files, the simulator or the evaluator. Use only the following methods. Calls are synchronous. Game time advances while a physical action, a message or a wait is performed. The engine ends your program automatically on a terminal event. Do not catch exceptions or write an unbounded non-advancing loop. No return value is required.

A single function schedules all three roles. Respect information boundaries even inside one function. You may coordinate by public counters and order of actions. Keep each role's private observations local to that role. Transfers require the actual messages and wrist signal below. Do not use a local variable or action timing to transmit a private value across roles. The printed table and actual answer must only be computed by C. No guesses, seed tests or hardcoded page.

Public:
- `p.status()` returns a fresh dictionary of `clock` (seconds remaining), `colors` (count), `directions` (count), `strikes`, `open` (boolean). No time cost.
- `p.wait(seconds)` waits between 0.01 and 1.0 seconds. `p.clear()` discards old packets and starts a fresh exchange. No other side effects.
- `p.send(sender, tag, value)` takes approx 0.13 to 0.29 s, returns nothing. Valid strings listed below. Radio outage loses messages. Only the latest packet per tag is stored. `p.hear(recipient, tag)` consumes that tag or gives None. It never waits. B receives nothing. Use the following routes literally.
- B to A: tag `layout` values `left middle`, tag `slot` values `1 2 3 4`, tag `move` any of `up down left right`, tag `request` value `refresh`.
- B to C: `cap` or `lamp` any of `blue red green yellow`, `echo` any direction, `repeat` value `again`.
- A to C: `code` digit string 1..9, `ack` any direction, `done` count string 0..4, `ask` value `repeat`.

A only:
- `p.open()` aligns from wrist images and lifts cover (~3 s). `p.park()` withdraws from the work area (~0.7 s).
- `p.mount(layout)` chooses A's coordinate frame for the two possible insert placements, accepting `left` or `middle`. No physical change. Layout must come through A's inbox.
- `p.meter()` current handle meter integer, `p.busy()` whether the service motion is still running. `p.service()` commands one physical return stroke (~2.2 s). Optional `p.service(background=True)` runs this one stroke concurrently with later commands. Other A motions wait for its completion. There is no automatic service.
- `p.slide(slot, direction)` with slot integer 1..4 and direction `up` or `down` (~1.6 s). `p.press(direction)` on a direction key (~1.7 s). Both move the actual arm. `p.probe()` physically touches all six pins (~3.4 s) and returns a digit string or None. A's hand can obstruct B's panel view.

B only:
- `p.look(view)` moves B to `panel` or `signal` view (~0.6–1.8 s). `p.caps()` observes the original neutral selector bank while in panel view, returning (layout string, four color strings as a list in slot order 1..4) or None. This neutral-bank detector does not work on moved selectors. `p.lamp()` returns the current color word from the panel or None. Both use live RGB.
- `p.warnings()` returns (light_off, radio_off), two booleans. `p.repair(device)` strikes a prop at `lamp` or `radio` (~2–6 s). The ball can miss. This changes B's viewpoint.
- `p.seen()` consumes the recognized sign from the latest physical C gesture captured while B faced the signal. Returns a direction, `yes`, `again` or None. No message or direct access to C's intended sign.

C only:
- `p.page()` moves C toward the reader and returns the whole chart decoded from the live camera (can return None on obstruction). `p.page(clear=True)` uses the alternate hand-clear posture. Each costs up to 1 s. Page data format: dict with `manual_color` mapping color to vertical direction, `manual_dir` mapping each digit STRING to a dict mapping lamp color to direction. Only C sees this information.
- `p.show(word)` performs a wrist gesture (~1.7–3 s) and returns nothing. Valid signs are `up down left right yes again`. B's camera gets the physical motion. C cannot tell if it was recognized.
- Each role also has `p.image(role)` if it wants raw pixels in addition to the sensor decoders above. Role is the string A, B or C.

Return only runnable Python code for MODEL_NAME. You may use Python built-in types, local variables, control flow and nested helper functions. Do not use system tools, import any other modules, or query another session.
