"""The cameras of the robot. The renderer is loaded only when somebody asks for a picture."""


class Eyes:
    """What the robot sees in a trial, from the same renderer as the videos. The first picture takes about 20 seconds, because the look is built then."""

    def __init__(self, plan, data, game):
        self.plan, self.data, self.game, self.pictures = plan, data, game, None

    def take(self, camera="wrist"):
        """A picture of 640 x 480 from a camera of the robot: `wrist` or `base`."""
        import mujoco

        from env.film import moment

        if self.pictures is None:
            from env.picture import Pictures
            from env.scene import build

            model = build(self.plan, look=True)
            self.copy, self.pictures = mujoco.MjData(model), Pictures(model, self.plan, 640, 480)
        for name in ("qpos", "mocap_pos", "mocap_quat"):
            getattr(self.copy, name)[:] = getattr(self.data, name)
        mujoco.mj_forward(self.pictures.model, self.copy)
        return self.pictures.take(self.copy, f"robot {camera}", moment(self.game))

    def close(self):
        if self.pictures:
            self.pictures.close()
            self.pictures = None
