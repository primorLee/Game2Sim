# Notes

For the next person or assistant who works on this folder.

## The brief

Not shown to a maintainer yet. The proposal is a draft, and it waits for the owner of the task.

## Single rounds while building

One round each, on one CPU core. They show that the parts work and nothing more.

| Plan | Rules | Seed 1 | Seed 2 | Seed 3 |
|---|---|---|---|---|
| `win` | all on | won, 104.88 s | won, 93.44 s | won, 105.08 s |
| `lose` | all on | lost, 2 citations | lost, 2 citations | lost, 2 citations |
| `lose` | `permit_must_agree` off | won, 65.62 s | won, 64.58 s | won, 65.88 s |
| `deny_all` | all on | lost, 2 citations | lost, 1 citation | lost, 2 citations |
| `deny_all` | `no_false_denial` off | won, 61.18 s | won, 61.26 s | won, 61.48 s |
| `approve_all` | all on | lost, 3 citations | lost, 4 citations | lost, 3 citations |
| `permit_only` | all on | lost, 1 citation | lost, 2 citations | lost, 1 citation |
| `both_stamps` | all on | lost, 2 citations | lost, 1 citation | lost, 2 citations |
| `both_stamps` | `red_overrules` off | won, 88.74 s | won, 88.84 s | won, 89.10 s |
| `push_through` | all on | not won: nobody takes the papers, timeout at 420 s | not run | not run |
| `push_through` | `visa_before_return` off | won, 32.16 s | won, 32.20 s | won, 32.38 s |

Seed 4 has a wrong number and an expired permit, where seeds 1 to 3 have only wrong names below the passport: `win` won in 104.98 s, `lose` got 2 citations, and `lose` with `permit_must_agree` off won in 65.72 s.

In all these rounds, no ray from a camera met any printed part of a permit while its passport lay on it, 322 to 4200 looks a round.

## Done

- The layouts of seeds 0 to 199 have no fault by `env/layout.py`: every permit lies below its passport, and every shift has the mix of travellers that the shortcuts need
- 24 unit tests pass

## Open

- The pictures. The renderer has drawn small drafts on the processor, with tiny textures, the contact shapes of the robot, and few props. The full scene has never been drawn, because it needs more memory than we allow on this computer
- Contact shapes for the props on the desk: lamp, calendar, list, binders, cup, thermos
- The measurements of the robot, the table of trials, the videos

## Failed, and why

- On a Mac, MuJoCo 4.2.0 leaves a hidden window behind whenever the size of the viewport changes, even if the canvas stays the same. Our first repair drew small pictures into a corner of one large canvas, which caused just that: the second picture on a Mac brought a third window, and the program stopped itself. The reason is in `FilamentContext::ValidateSwapChains`. Now every picture fills the canvas, small ones are made from large ones, `tests/test_one_window.py` copies the rule of MuJoCo and counts, and `look/windows.py` counts on the Mac. The new repair has not run on a Mac yet
- The fingers hit the passport hard enough to push it through the drawer. The motor of the gripper now follows a target that moves at 0.10 m/s, and contacts of the papers are stiffer
- The arm at rest stood between the ceiling camera and the papers, so nothing could be read. It now rests to the left
- The camera at the wrist sat inside its own case and saw only that. It moved 14 mm forward
- The first draft of the idea moved the passport to a stamp, which uncovers the permit for everybody. Now the stamp comes to the passport, and uncovering is a movement of its own
