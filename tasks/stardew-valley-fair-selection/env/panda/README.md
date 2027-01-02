# Franka Emika Panda

This is a subset of [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda) under the [Apache License 2.0](LICENSE). See the [model history and derivation](https://github.com/google-deepmind/mujoco_menagerie/blob/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda/README.md).

The original XML is here for provenance. The mesh files are packed without changing their contents. [arm.py](../arm.py) reads the collision subset from `contact.zip` into memory and makes the task-specific changes there. [mesh.py](../mesh.py) also reads `visual.zip` for the RGB views. There is no install step or asset download.
