# V8.1 experiments · Unitree G1

## Reproduction

The [64 formal rows](results/trials.csv) name commit `000e6ef` and code `5be18395b6`. A clean local clone with identical simulation code installed the Python 3.12 requirements, downloaded the model files and ran the idle plan. All 64 replays matched on this host. [Independent comparison](compare_replay.py) also matched every event in the recordings. We ran the table again on the PR branch. All 64 results and event traces matched the development version, including all 16 full win logs after decompression. This does not establish portability across hardware. The two camera tests use the Isaac Sim 4.5 worker. Other tests run on CPU.

## Generalization

The [scan](results/layouts.csv) checked 160 layouts on seeds 1000–1159. Seeds 0–15 overlap development. After freezing the controller, [validation](validate_v8.py) used 11800–11815. The winning plan completed each, the direct route was intercepted and skipping authorization prevented receipt. On the original 16 layouts, disabling initial authorization let the shortcut complete. The network press still applied. See [extra trials](results/extra.csv).

## Mechanisms

In [seed 0 probes](results/probes.csv), omitting the ladder ended in `river_bypass`, and omitting the second press in `offline`. Fast and slow central BT approaches ended in `intercepted` and `order_complete`. With rack feedback, peak sway was 7.579 degrees. Without it, peak sway was 7.765 degrees. The direct patrol route plus a lateral dodge ended in `order_complete`. These comparisons are single trials. The positive-work metric excludes any external attitude assist.

Run `python validate_v8.py --audit-only` for trace checks, `python validate_v8.py --workers 4` for the additional runs and `python probes.py` for the variants. The [shared audit](../death-stranding-g1-ridge/results/self-check.md) includes limitations and model experiments. This is a simulated robot adaptation with a numeric next-sector survey, five preloaded cases, a powered transfer rack, an anchored ladder and assisted locomotion. It has no real hardware validation.
