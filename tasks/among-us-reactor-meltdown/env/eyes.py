"""The cameras of the robots. The renderer is loaded only when somebody asks for a picture."""

CAMERAS = {"head": "d435i_camera_rgb", "wrist": "d405_rgb", "navigation": "nav_camera_rgb"}


class Eyes:
    """The cameras of all robots in a trial. The first picture takes about 20 seconds, because the look is built then."""

    def __init__(self, plan, data, game):
        self.plan, self.data, self.game, self.pictures = plan, data, game, None

    def take(self, robot, camera):
        import mujoco
        import numpy as np

        if self.pictures is None:
            from env.picture import Pictures
            from env.scene import build

            model = build(self.plan, look=True)
            self.copy, self.pictures = mujoco.MjData(model), Pictures(model, 640, 480)
        self.copy.qpos[:], self.copy.time = self.data.qpos, self.data.time
        mujoco.mj_forward(self.pictures.model, self.copy)
        picture = self.pictures.take(self.copy, f"{robot} {CAMERAS[camera]}", alarm=self.game.left() is not None)
        return np.rot90(picture) if camera == "head" else picture  # the head camera of the real robot is turned on its side, too

    def close(self):
        if self.pictures:
            self.pictures.close()
