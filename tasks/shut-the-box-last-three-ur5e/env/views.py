import mujoco as mj


class Eyes:
    def __init__(self, m, wide=False):
        from env.finish import paint

        self.m = paint(m)
        self.view = mj.Renderer(m, 720 if wide else 360, 1280 if wide else 640)
        self.wrist = mj.Renderer(m, 240, 320)
        self.opt = mj.MjvOption()
        self.opt.geomgroup[3] = 0

    def see(self, d, dice=None):
        # Electronic display, visible to either camera and shared with film playback.
        pips = [
            (),
            (4,),
            (0, 8),
            (0, 4, 8),
            (0, 2, 6, 8),
            (0, 2, 4, 6, 8),
            (0, 2, 3, 5, 6, 8),
        ]
        for side, n in enumerate(dice if dice is not None else (0, 0)):
            for i in range(9):
                g = self.m.geom(f"pip{side}_{i}")
                g.rgba[:] = [0.045, 0.075, 0.08, 1 if i in pips[n] else 0]
        result = {}
        for k, r in [("player", self.view), ("wrist", self.wrist)]:
            r.update_scene(d, camera=k, scene_option=self.opt)
            result[k] = r.render()
        return result

    def close(self):
        self.view.close()
        self.wrist.close()
