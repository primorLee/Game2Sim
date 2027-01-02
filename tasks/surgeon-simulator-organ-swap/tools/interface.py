"""Tool interface for an external robot-use policy.

    from env.interface import Session
    with Session(seed=0, width=400, height=225) as bench:
        view = bench.observe()                 # RGB wrist camera + HUD numbers
        view = bench.act("servo_to", x=0.50, y=0.10, z=0.84, seconds=1.2)
        view = bench.act("grip", opening=0.021, seconds=0.8)
        view = bench.act("wait", seconds=0.3)

The camera is the wrist RGB stream the operator sees. The HUD numbers are the
blood reserve, implant count, retractor latch and elapsed simulated time.
Coordinates in `servo_to` are metres in the bench frame, with 1.5 s maximum
motion per call. `grip` has a 0..0.04 m opening. This is a lower-level teleop
tool surface; the reference plans are privileged scripts, not a trained policy.
"""
import math

from env.rules import ADMIN_LIMIT_S, HZ
from env.trial import Episode
from env.world import ENV

TOOLS = ("servo_to", "grip", "wait", "observe")


class Session(Episode):
    def __init__(self, seed=0, rules_off=(), width=400, height=225):
        super().__init__(seed, rules_off)
        import mujoco
        self.width, self.height = int(width), int(height)
        # A model sees the same high-fidelity set as the published pictures.
        # Physics still steps the collision-calibrated world from env/scene.xml.
        scene = ENV.parent / "render" / "scene.xml"
        self._render_model = mujoco.MjModel.from_xml_path(str(scene)) if scene.is_file() else self.world.model
        self._render_data = mujoco.MjData(self._render_model)
        self._render_opt = mujoco.MjvOption()
        self._render_opt.geomgroup[:] = [1, 1, 1, 0, 0, 0]
        self._render_camera = mujoco.mj_name2id(self._render_model, mujoco.mjtObj.mjOBJ_CAMERA, "wrist")
        self._renderer = mujoco.Renderer(self._render_model, self.height, self.width)

    def observe(self):
        import mujoco
        if len(self._render_data.qpos) == len(self.world.data.qpos):
            self._render_data.qpos[:] = self.world.data.qpos
            mujoco.mj_forward(self._render_model, self._render_data)
        self._renderer.update_scene(self._render_data, self._render_camera, self._render_opt)
        rgba = self._renderer.render()
        g = self.game
        return {"rgb": rgba[..., :3].copy(), "elapsed_s": round(g.seconds, 3),
                "remaining_s": round(max(0.0, ADMIN_LIMIT_S - g.seconds), 3),
                "blood_reserve": round(g.reserve, 2), "implants": len(g.seated),
                "failed_organs_removed": len(g.disposed), "retractor_locked": bool(g.retractor_locked),
                "completed": bool(g.completed), "dead": bool(g.dead), "timed_out": bool(g.timed_out)}

    def _play(self, moves):
        for _ in moves:
            if self.game.over:
                break
            self.step()
        return self.observe()

    def act(self, tool, **kwargs):
        if self.game.over:
            raise RuntimeError("the episode has ended")
        arm = self.arm
        if tool == "observe":
            return self.observe()
        if tool == "servo_to":
            x, y, z = float(kwargs["x"]), float(kwargs["y"]), float(kwargs["z"])
            seconds = float(kwargs.get("seconds", 1.0))
            if not all(math.isfinite(v) for v in (x, y, z, seconds)):
                raise ValueError("servo_to needs finite metres and seconds")
            if not (0.24 <= x <= 0.92 and -0.30 <= y <= 0.30 and 0.58 <= z <= 1.05):
                raise ValueError("servo_to target is outside the guarded bench envelope")
            if not (0.05 <= seconds <= 1.5):
                raise ValueError("servo_to seconds must be between 0.05 and 1.5")
            return self._play(arm.move_to([x, y, z], seconds, arm.last_grip))
        if tool == "grip":
            opening = float(kwargs.get("opening", 0.021))
            seconds = float(kwargs.get("seconds", 0.9))
            if not math.isfinite(opening) or not (0.0 <= opening <= 0.04):
                raise ValueError("grip opening must be 0..0.04 m")
            if not (0.05 <= seconds <= 1.5):
                raise ValueError("grip seconds must be between 0.05 and 1.5")
            return self._play(arm.set_gripper(opening, seconds))
        if tool == "wait":
            seconds = float(kwargs.get("seconds", 0.25))
            if not (0.0 <= seconds <= 1.5):
                raise ValueError("wait seconds must be between 0 and 1.5")
            return self._play(arm.hold(seconds, arm.last_grip))
        raise ValueError("unknown tool %r; choose one of %s" % (tool, ", ".join(TOOLS)))

    def close(self):
        renderer = getattr(self, "_renderer", None)
        if renderer is not None:
            renderer.close()
            self._renderer = None
