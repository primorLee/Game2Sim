import mujoco as mj
import numpy as np


def dispatch(t, single=False, grip=0.66):
    r, d, g = t.walker, t.d, t.game
    hands = t.pads
    r.manual = True
    box = t.m.geom("box5").id
    clamp = d.body("clamp5")
    parcel = d.body("case5")
    held = 0
    support = [0.0, 0.0]
    digits = set()

    def curls():
        # Measure the base knuckle of each opposing finger, not the target command.
        return [
            round(
                float(
                    np.degrees(abs(d.joint(f"{side}_hand_{finger}_0_joint").qpos[0]))
                ),
                2,
            )
            for side in ("left", "right")
            for finger in ("index", "middle")
        ]

    def advance(action):
        nonlocal held
        t.action = action

        def step():
            nonlocal held
            t.physics()
            if action == "lift":
                digits.clear()
                support[:] = [0.0, 0.0]
                for index, pair in enumerate(d.contact.geom):
                    a, b = sorted(pair)
                    if b == box and a in hands:
                        mj.mj_contactForce(t.m, d, index, t.force)
                        if t.force[0] > 0.05:
                            digits.add(t.m.geom(a).name)
                        support[hands[a]] += float(t.force[0])
                held = (
                    held + 1
                    if min(support) > 0.5
                    and len(digits) >= 4
                    and parcel.xpos[2] > 0.957
                    else 0
                )

        r.drive((0.0, 0.0, 0.0), step)

    for k in range(245):
        if g.over:
            return False
        if k == 67:
            open_deg = curls()
        if k == 120:
            closed_deg = curls()
        r.aim(
            "lift",
            np.interp(k, [0, 66, 120, 180], [0, 0.5, 0.5, 1]),
            grip * np.clip((k - 67) / 29, 0, 1),
            single,
        )
        # Telescoping overhead beam and vertical slide. Aim for the
        # calibrated intake point using the rack frame and slide encoders.
        offset = d.body("slide5").xmat.reshape(3, 3).T @ (
            [0.388, 0, 0.99] - d.body("slide5").xpos
        )
        d.ctrl[t.offset + 12] = np.clip(offset[0] + 0.112, 0, k * 0.007)
        d.ctrl[t.offset + 11] = np.clip(-offset[2], 0, max(0, k - 93) * 0.008)
        advance("scoop" if k < 67 else "close" if k < 120 else "lift")
        if held * t.dt < 0.2 or k < 180:
            continue
        jaw = clamp.xpos + clamp.xmat.reshape(3, 3) @ t.m.eq_data[5, 3:6]
        error = np.linalg.norm(jaw - parcel.xpos)
        if error < 0.009 and np.dot(clamp.xquat, parcel.xquat) ** 2 > 0.995:
            g.tell(
                "two_hand_lift",
                case=5,
                pads=sorted(digits),
                open_deg=open_deg,
                closed_deg=closed_deg,
                rise_m=round(float(parcel.xpos[2] - 0.872), 4),
                support_s=round(held * t.dt, 4),
                normal_n=[round(x, 3) for x in support],
                error_m=round(float(error), 5),
            )
            d.eq_active[5] = 1
            break
    else:
        g.happen("missed_load")
        return False

    lower, boom = d.ctrl[t.offset + 11 : t.offset + 13]
    for k in range(210):
        if g.over:
            return False
        r.aim(
            "lift",
            np.interp(k, [0, 28, 98, 150], [1, 1, 0.5, 0]),
            grip * max(0, 1 - k / 14),
        )
        d.ctrl[t.offset + 11] = np.interp(
            k, [0, 96, 172, 201], [lower, -0.152, -0.152, 0]
        )
        d.ctrl[t.offset + 12] = np.interp(k, [98, 170], [boom, 0])
        d.ctrl[t.offset + 13] = np.clip((k - 50) * 0.02, 0, 1.8)
        advance("stow")
    r.manual = False
    g.tell("stowed", case=5, height_m=round(float(parcel.xpos[2]), 4))
    return True
