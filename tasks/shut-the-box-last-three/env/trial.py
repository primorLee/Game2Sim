"""Single episode driver, also used by the evidence renderer and camera policies."""

from env.layout import LIMIT, start
from env.rules import TILES, Game, schedule
from policies import plans


def describe(seed):
    poses = start(seed)
    lanes = [y for _, y in poses]
    gap = min(abs(y - lanes[i - 1]) for i, y in enumerate(lanes[1:], 1)) - 0.042
    return {
        "minimum_clearance_mm": round(gap * 1000, 3),
        "problems": [] if gap > 0.009 else ["selectors too close"],
        "layout": [poses, schedule(seed)],
    }


class Watchdog(Exception):
    pass


def reset(m, seed):
    import mujoco as mj

    from env.control import PARK, control, ik
    from env.layout import OPEN, direction, lane
    from env.robot import DOF, POSTURE

    if abs(m.body("tile1").pos[1] - lane(1, direction(seed))) > 1e-6:
        raise ValueError("wrong rack orientation for seed")
    d = mj.MjData(m)
    d.qpos[:DOF] = ik(m, PARK)
    d.qpos[DOF:-11] = POSTURE
    d.qpos[-9:] = OPEN
    mj.mj_forward(m, d)
    control(m, d, d.qpos[:DOF], 0.0)
    return d


def run(plan, seed, rules_off=(), *, faces=None, images=False, archive=None):
    import mujoco as mj

    from env.control import Motor
    from env.detect import Sensors
    from env.layout import direction
    from env.record import Record
    from env.robot import ROOT, TIPS
    from env.scene import model
    from env.views import Eyes

    order = direction(seed)
    m = model(order)
    d = reset(m, seed)
    game = Game(rules_off)
    rolls = list(schedule(seed) if faces is None else faces)
    initial = {"q": d.qpos.round(6).tolist(), "rolls": rolls, "rack": start(seed)}
    play = plan if callable(plan) else getattr(plans, plan)
    sensor = Sensors(m, d, TIPS)
    rec = Record()
    eyes = Eyes(m) if images else None
    step = 0
    roll_i = 0
    rec.add(d, game, "start", 0)

    def advance(label):
        nonlocal step
        for _ in range(5):
            mj.mj_step(m, d)
            sensor.update()
        step += 5
        game.seconds = round(d.time, 3)
        if step % 25 == 0:
            rec.add(d, game, label, sensor.target if sensor.witness.active else 0)
        if game.seconds >= LIMIT:
            raise Watchdog()

    motor = Motor(m, d, advance, order)

    def earned(name, **info):
        check = sensor.witness
        if not check.earned:
            game.stop(
                "missed_" + name,
                contact=check.tripped,
                rest_samples=check.rest.count,
                **info,
            )
            return False
        game.note(name, **info)
        return True

    try:
        while not game.over:
            obs = {
                "open": tuple(sorted(game.open)),
                "rack": tuple(range(1, 10))[::order],
                "total": game.roll,
                "dice": game.last,
                "penalty": game.penalty,
                "seconds": game.seconds,
                "score": 45 - game.penalty,
            }
            if images:
                mj.mj_forward(m, d)
                obs.update(eyes.see(d, game.last))
            cmd = play(obs)
            game.note("tool", args=list(cmd))
            if cmd == ("press",):
                sensor.reset("key")
                motor.press()
                if not earned("press"):
                    break
                if not sensor.stable(set(TILES) - game.open):
                    game.stop("rack_disturbed")
                elif roll_i >= len(rolls):
                    game.stop("rolls_exhausted")
                else:
                    game.reveal(rolls[roll_i])
                    roll_i += 1
            elif cmd and cmd[0] == "bank":
                nums = cmd[1:]
                if (
                    not nums
                    or len(set(nums)) != len(nums)
                    or not set(nums) <= game.open
                ):
                    game.stop("not_open")
                    break
                selected = set(TILES) - game.open
                for n in nums:
                    sensor.reset("tile", n)
                    motor.flip(n)
                    if not earned("flip", tile=n):
                        break
                    selected.add(n)
                    if not sensor.stable(selected):
                        game.stop("rack_disturbed")
                        break
                if not game.over:
                    sensor.reset("bar")
                    motor.pull()
                    if not earned("pull"):
                        break
                    if not sensor.stable(selected):
                        game.stop("rack_disturbed")
                    else:
                        game.close(nums)
            elif cmd == ("wait",):
                for _ in range(100):
                    advance("wait")
            else:
                raise ValueError(cmd)
    except Watchdog:
        game.stop("watchdog")
    finally:
        if eyes:
            eyes.close()
        rec.add(d, game, "end", 0)
        name = play.__name__ + "".join("_no_" + s for s in rules_off)
        rec.save(archive or ROOT / "recordings" / f"{name}-{seed}.npz", game.events)
    return {
        "completed": game.completed,
        "timed_out": game.timed_out,
        "seconds": game.seconds,
        "source_score": game.penalty,
        "benchmark_score": 45 - game.penalty,
        "start": initial,
        "events": game.events,
        "notes": game.events[-1]["event"],
    }
