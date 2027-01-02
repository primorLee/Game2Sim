# V8.1 body and hand review

## Source comparison

The reference view uses a separate MuJoCo load of each downloaded model. Hinge angles come from the initial task pose. The two models share a root position, five camera views and lighting in Isaac Sim 4.5 RTX. The rack and cargo are hidden for these views only. The comparison measures world-space positions of corresponding visual vertices before rendering. It matches repeated mesh instances by centroid. Values below represent numerical agreement in that pose, with no claim about hardware accuracy, contact fidelity or every pose.

| Robot | Source and changes | Shared mesh instances | Max vertex deviation |
|---|---|---:|---:|
| Unitree G1 | [Unitree URDF](../../ASSETS.md). Shared parts retain source RGBA, including dark head and light panels. The two rubber hands give way to articulated hands on 6.5 mm couplers. | 34 | 1.49 × 10⁻⁸ m |
| Fourier GR1T2 | [FFTAI MJCF](../../../death-stranding-gr1-ridge/ASSETS.md). The old import omitted the chest offset and left gaps. Retain the torso, neck, shoulder and wrist chain, texture and UVs. Fit 29 mm couplers at the wrist flanges. | 35 | 2.87 × 10⁻⁸ m |
| AGIBOT G2 | [Simplified URDF via ILLEON](../../../death-stranding-g2-ridge/ASSETS.md). Both views use the neutral Genie Sim arm finish. Eight steering assembly meshes are excluded. The carrier uses spherical drive contacts. | 38 from 32 names | 3.22 × 10⁻⁸ m |

The front, side and oblique views show a connected neck and shoulders on GR1T2. The head opening on G1 also appears on the stock mesh. The G2 result is limited to the simplified model. It cannot establish equivalence to the full manufacturer model. All three use a light finish on the Dex3-1 hands. A separate local G1 with O6 hands and wrist cameras provided a visual reference. Its mount is provisional and its files are outside this package.

After fetching assets, run the following from each task folder. The script checks geometry and G1 colors, and exports scene and camera arrays for each view pair. To inspect the optional local assembly, append `--o6 /path/to/assembly.xml` in the G1 directory.

```sh
PYTHONPATH=. python ../death-stranding-g1-ridge/results/self-check/compare_body.py recordings/body-check
```

### G2 check against the manufacturer

The [Genie Sim URDF](https://github.com/AgibotTech/genie_sim/blob/203ecec41f3e40e4ab757e6a32d2689a64ef067e/source/agent2act/examples/urdf/G2_NO_GRIPPER.urdf) and the simplified URDF agree on all 14 arm joint types, parent and child links, local transforms and axes. Only one of five body joints and none of the three head joints match on all those fields. Different local frames do not directly measure world-space shape errors. This check excludes mesh appearance, inertia and joint limits. The source panel in the G2 film uses the simplified description.

Save the linked raw file locally. From the G2 task run the following command. The script verifies the file digest.

```sh
python ../death-stranding-g1-ridge/results/self-check/g2_frames.py /path/to/G2_NO_GRIPPER.urdf
```

## Loading under contact

The hands open around the case. At 1.34 s the finger targets start closing and the thumbs oppose the fingers. At 2.40 s the robot starts lifting. Actual knuckle angles come from the four index and middle finger base joints. Each of the 48 formal winning traces recorded six pads in contact at transfer, including both thumbs. The rule still requires at least four pads and continuous support from both hands for at least 200 ms above the height threshold. Only after alignment can the rack engage. The hands reopen as the rack takes over.

| Seed 0 trace | Before closing | Before lifting | Rise at transfer | Continuous support |
|---|---:|---:|---:|---:|
| [G1](../traces/win-0-0.jsonl) | 0–0.01° | 31.15–31.50° | 121.3 mm | 352 ms |
| [GR1T2](../../../death-stranding-gr1-ridge/results/traces/win-0-0.jsonl) | 0° | 25.47–25.62° | 122.1 mm | 358 ms |
| [G2](../../../death-stranding-g2-ridge/results/traces/win-0-0.jsonl) | 0° | 26.56–29.32° | 112.9 mm | 330 ms |

During development GR1T2 stalled on seed 9 with interception disabled. The returning tracker caught the forearm. It now clears the robot laterally after capture before driving home. All formal and additional trials were repeated. The initial six film renders used identical visible poses to the final traces. Only a terminal control command differed in the losing recordings. The model recordings used the final environment.

Local review files are under `recordings/v8.1-rtx/review/` in the G1 task. The first 13 seconds of `body-and-grasp.mp4` show the source comparisons. The remaining footage shows the same seed 0 grasps at half speed with measured angles. The loaded posture is still stiff. Simplified pads and wrist mounts, powered stowage and assisted balance limit interpretation.
