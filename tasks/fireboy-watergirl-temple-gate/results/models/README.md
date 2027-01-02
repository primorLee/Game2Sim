# Item 5 · Independent Two-Model Playtest Archive

Two independent AI model families played all three Temple Gate robot models from scratch in isolated, spoiler-free player folders containing only `PLAYER_BRIEF.md`, `seed0_survey.json`, and the four camera/scene PNGs (`cam_01..04_*.png`). Neither model saw `policies/`, `tests/`, `results/`, `NOTES.md`, or any hint of the reference winning plan. Every submitted script was AST-audited before execution to confirm it imports only Python standard library modules (`heapq`, `math`) plus `from env.controls import Controller`, accesses `env.survey` only, and never reads contacts/live poses or writes state.

## Summary by Model, Robot, and Round (Seed 0, Isaac Sim 5.1 CPU PhysX 200 Hz)

| Model | Robot | Round 1 | Round 2 | Best Trial |
|---|---|---|---|---|
| **Model A · OpenAI `gpt-6.3-astra`** | Franka Emika Panda | **13/13** (`score 8/8`, `100.0`, `180.30 s`) | *(reused R1)* | **13/13** (`180.30 s`) |
| **Model A · OpenAI `gpt-6.3-astra`** | Kinova Jaco2 J2N7S300 | Crashed at `lever()` IK (`z=1.12` at `reach=0.552`) | **13/13** (`score 8/8`, `100.0`, `202.90 s`) | **13/13** (`202.90 s`) |
| **Model A · OpenAI `gpt-6.3-astra`** | KUKA LBR iiwa + Allegro Hand | Crashed at `lever()` IK (`z=0.764` at `reach=0.360`) | **13/13** (`score 8/8`, `100.0`, `179.77 s`) | **13/13** (`179.77 s`, **best overall**) |
| **Model B · Google Gemini (`pro`)** | Franka Emika Panda | **13/13** (`score 8/8`, `100.0`, `222.92 s`) | *(reused R1)* | **13/13** (`222.92 s`) |
| **Model B · Google Gemini (`pro`)** | Kinova Jaco2 J2N7S300 | Crashed at `sweep_lever()` IK (`z=1.095` transition) | **13/13** (`score 8/8`, `100.0`, `260.02 s`) | **13/13** (`260.02 s`) |
| **Model B · Google Gemini (`pro`)** | KUKA LBR iiwa + Allegro Hand | Crashed at `sweep_lever()` IK (`z=0.760` at `reach=0.43`) | **13/13** (`score 8/8`, `100.0`, `222.65 s`) | **13/13** (`222.65 s`, **best overall**) |

## Per-Sub-Goal Completion Times (Winning Runs, Seed 0, `scores.json`)

All six winning runs earned every single one of the **13 scored milestones** (`button_a`, `button_b`, 2 × `gate_a` crossings, 6 × friction crystal deposits `red/blue_gem_1..3`, `lever_latched`, `crate_settled`, and simultaneous twin-exit `completed`) with `prohibited_action = null`:

- **Model A (`gpt-6.3-astra`)**:
  - Franka (R1, `180.30 s`): `button_a` 13.16 s · `button_b` 30.89 s · `gem_1` pair 47.83 s · `gem_2` pair 104.95 s · `plate_c` 153.51 s · `gem_3` pair 174.04 s · `completed` **180.30 s**
  - Kinova (R2, `202.90 s`): `button_a` 15.22 s · `button_b` 32.95 s · `gem_1` pair 51.03 s · `gem_2` pair 121.04 s · `plate_c` 173.29 s · `gem_3` pair 195.04 s · `completed` **202.90 s**
  - KUKA+Allegro (R2, `179.77 s`, best): `button_a` 13.16 s · `button_b` 30.89 s · `gem_1` pair 47.83 s · `gem_2` pair 104.12 s · `plate_c` 152.44 s · `gem_3` pair 173.53 s · `completed` **179.77 s**
- **Model B (`Gemini pro`)**:
  - Franka (R1, `222.92 s`): `button_a` 13.25 s · `button_b` 25.63 s · `gem_1` pair 43.21 s · `gem_2` pair 102.90 s · `plate_c` 126.61 s · `gem_3` pair 215.47 s · `completed` **222.92 s**
  - Kinova (R2, `260.02 s`): `button_a` 15.25 s · `button_b` 27.64 s · `gem_1` pair 46.35 s · `gem_2` pair 126.03 s · `plate_c` 151.48 s · `gem_3` pair 249.02 s · `completed` **260.02 s**
  - KUKA+Allegro (R2, `222.65 s`, best): `button_a` 13.35 s · `button_b` 25.73 s · `gem_1` pair 43.29 s · `gem_2` pair 102.77 s · `plate_c` 126.51 s · `gem_3` pair 215.39 s · `completed` **222.65 s**

## Best-Trial Videos & Full Recordings (Hugging Face `v4`)

- **Model A (`OpenAI gpt-6.3-astra`, KUKA LBR iiwa + Allegro, 13/13, 179.77 s):**
  - Video: [modelA_gpt_best_kuka.mp4](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v4/models/modelA_gpt_best_kuka.mp4)
  - Full recording: [modelA_gpt_best_kuka-0.json.gz](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v4/models/modelA_gpt_best_kuka-0.json.gz)
- **Model B (`Google Gemini pro`, KUKA LBR iiwa + Allegro, 13/13, 222.65 s):**
  - Video: [modelB_gemini_best_kuka.mp4](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v4/models/modelB_gemini_best_kuka.mp4)
  - Full recording: [modelB_gemini_best_kuka-0.json.gz](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v4/models/modelB_gemini_best_kuka-0.json.gz)

## Files in This Folder

- `PLAYER_BRIEF.md`: exact spoiler-free briefing provided to both models.
- `scores.json`: structured milestone timestamps and outcomes parsed from the six winning `.json.gz` recordings.
- `modelA_gpt_6_3_astra/round{1,2}/play_{franka,kinova,kuka}.py`: Model A scripts for every round and robot.
- `modelB_gemini_pro/round{1,2}/play_{franka,kinova,kuka}.py`: Model B scripts for every round and robot.
