"""Resolves the published MJCF path for Franka Emika Panda, Hello Robot Stretch 3, or UFactory xArm7.

Checks `downloads/mujoco_menagerie/` inside the task folder first (git-ignored local cache),
and otherwise uses `robot_descriptions` (`panda_mj_description`, `stretch_3_mj_description`,
or `xarm7_mj_description` from MuJoCo Menagerie).
"""

from pathlib import Path

TASK_ROOT = Path(__file__).resolve().parent.parent


def robot_mjcf_path(robot_kind="xarm7"):
    local_root = TASK_ROOT / "downloads" / "mujoco_menagerie"
    if robot_kind == "panda":
        candidate = local_root / "franka_emika_panda" / "panda.xml"
        if candidate.is_file():
            return candidate
        from robot_descriptions import panda_mj_description

        return Path(panda_mj_description.MJCF_PATH)

    if robot_kind == "stretch3":
        candidate = local_root / "hello_robot_stretch_3" / "stretch.xml"
        if candidate.is_file():
            return candidate
        from robot_descriptions import stretch_3_mj_description

        return Path(stretch_3_mj_description.MJCF_PATH)

    if robot_kind == "xarm7":
        candidate = local_root / "ufactory_xarm7" / "xarm7.xml"
        if candidate.is_file():
            return candidate
        from robot_descriptions import xarm7_mj_description

        return Path(xarm7_mj_description.MJCF_PATH)

    raise ValueError(f"unknown robot_kind: {robot_kind!r}")
