# G1 contact station

## The brief

### Task

- Game outside the catalog is Synth Riders. The task ID is `synth-riders-g1-contact`.
- Study one-handed special sections in an original, silent contact station. Main ability is understanding mechanisms. Can the agent remember which hand started the section when either hand can reach the next target?
- Seven scored targets plus a head gate. Tap, sustain a two-hand press, squat to clear a light curtain and reach across to a shared pad without losing balance. No music, chart, art, moving rails, song score or multiplayer.
- A full streak wins. A missed cue, wrong hand, head collision or fall loses. Only a simulator watchdog is a timeout.
- Plan for 16 seeds with shuffled cues, mirrored starts and small changes to the three pad locations. A round lasts about 19 simulated seconds.

### Rules and robot

- [Developer overview](https://synthridersvr.com/synth-riders-mixed-reality-update/) covers catching targets, rails and obstacles. [Virtual Grip](https://virtual-grip.com/synth-riders-review-oculus-quest/) and a [PSVR guide](https://www.reddit.com/r/PSVR/comments/p1k2e8/) describe matched hands and the first hand binding a green sequence. We measure consecutive catches, with our own switch travel, dwell times and gate height.
- One floating Unitree G1 with rubber hands in MuJoCo 3.5.0 on Linux CPU. Two feet must support the body during reaching and ducking. No grasping or walking is required.

### Test plan

- Win by remembering the first hand. Lose by switching only at the shared pad. Disable the same-hand rule and replay with identical motor commands.
- Try to bypass the obstacle by staying upright. Disable head clearance to check that shortcut.
- Original procedural apparatus under Apache-2.0. Fetch the [mjlab 1.6.2](https://pypi.org/project/mjlab/1.6.2/) G1 model from the pinned wheel. No game assets.

### Team

- @liu-ming-hua leads the humanoid contribution, with Codex assistance on implementation and evaluation.
- Target first video 2027-01-01. Feedback on scope and measuring a streak is welcome.
