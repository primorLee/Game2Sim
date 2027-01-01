# Assets

| File or folder | Contents | Origin and license | Changes |
|---|---|---|---|
| downloads/ | Franka Emika Panda MJCF and meshes | [MuJoCo Menagerie, pinned tree](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda), [Apache 2.0](https://github.com/google-deepmind/mujoco_menagerie/blob/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda/LICENSE) | Files left intact. Runtime additions include the base, contact settings and gripper gains. |
| env/ | Greenhouse, beds, crops, trolley and trays | Original procedural geometry, Apache 2.0 | Generated at reset |
| recordings/ | Joint states and contacts | Local simulation output, Apache 2.0 | Replay archives |
| media/ | Footage and stills | Rendered from this task, Apache 2.0 | Labels and robot camera inset |
| dataset/ | Seed-by-seed recordings | Simulation output, Apache 2.0 | Compressed NumPy arrays |

From this directory run `python fetch_panda.py` with Git installed. It performs a public sparse checkout at the pinned commit and copies the robot directory including its license into downloads/. No credentials or game install are needed.
