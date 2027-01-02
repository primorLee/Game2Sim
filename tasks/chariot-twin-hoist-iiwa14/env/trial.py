"""Standard Game2Sim entry. Importing describe requires only the standard library."""

import os
from pathlib import Path
from .layout import DT, LIMIT, layout, active, faults
from .rules import Dispatch


def describe(seed):
    s = layout(seed)
    return dict(
        layout=s,
        problems=faults(s),
        line0_mm=s["lines"][0],
        line1_mm=s["lines"][1],
        payload_g=s["mass_g"],
        station_A=s["targets"][0],
        station_B=s["targets"][1],
        exit_mm=s["targets"][2],
        height_A=s["heights"][0],
        height_B=s["heights"][1],
    )


class End(Exception):
    pass


def episode(
    seed,
    off,
    fn,
    *,
    record=None,
    dt=DT,
    ids=(0, 1),
    limit=LIMIT,
    grip_mu=1.10,
    view=None,
):
    from .kit import boot

    boot()
    from .physics import World
    from .detect import measure
    from .record import Record
    from .skills import Pair

    s = layout(seed)
    if faults(s):
        raise ValueError(faults(s))
    if dt not in (0.002, 0.001):
        raise ValueError("expected 1 or 2 ms")
    actual = active(s, off)
    game = Dispatch(actual, off, round(dt * 1000), limit)
    w = World(actual, dt, ids, grip_mu)
    try:
        data = Record(record, w, off)

        def tick(nom):
            w.advance(nom)
            row = measure(w.objects, w.slide, w.hits)
            before = game.latches
            game.tick(row)
            for i in range(2):
                if (before ^ game.latches) & (1 << i):
                    w.fire(i)
            data.append(row, game)
            if game.state != "running":
                raise End

        policy = Pair(w, tick, data.action)
        # A transcript of the visible job card. It contains no simulator state.
        policy.signs = {
            k: list(actual[k]) if isinstance(actual[k], list) else actual[k]
            for k in ("targets", "direction", "heights", "lines")
        }
        if view is not None:
            policy.camera = lambda: view(w, game)
        try:
            fn(policy)
            game.end("stopped")
        except End:
            pass
        except BaseException:
            if record:
                game.end("interrupted")
                data.save(
                    dict(
                        completed=False,
                        seed=seed,
                        goals=game.points,
                        benchmark_score=game.points * 100 / 7,
                        seconds=game.t / 1000,
                        start=s,
                        actual=actual,
                        events=game.events,
                        notes="interrupted",
                    )
                )
            raise
        result = dict(
            completed=game.state == "delivered",
            timed_out=game.state == "benchmark_timeout",
            seconds=game.t / 1000,
            source_score=bin(game.collected).count("1"),
            seed=seed,
            goals=game.points,
            benchmark_score=game.points * 100 / 7,
            start=s,
            actual=actual,
            events=game.events,
            notes=game.state,
            diagnostics=dict(
                **data.stats(),
                best_ms=game.longest,
                latched=game.latches,
                open=game.opened,
            ),
        )
        data.save(result)
        return result
    finally:
        w.close()


def run(
    plan, seed, rules_off, *, record=None, dt=DT, ids=(0, 1), limit=LIMIT, grip_mu=1.10
):
    from policies import plans

    fn = getattr(plans, plan)
    if record is None and os.getenv("G2S_RECORD"):
        tag = "".join("-" + k for k in rules_off)
        if dt != DT:
            tag += "-fine"
        if ids != (0, 1):
            tag += "-solo" + str(ids[0])
        record = Path(os.environ["G2S_RECORD"]) / f"{plan}{tag}-{seed}.npz"
    return episode(
        seed, rules_off, fn, record=record, dt=dt, ids=ids, limit=limit, grip_mu=grip_mu
    )
