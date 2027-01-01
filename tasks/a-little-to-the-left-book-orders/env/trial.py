from env.rules import layout, faults, Game, N
from policies import plans


def describe(seed):
    books = layout(seed)
    return dict(
        objects=N,
        span_m=round(books[-1]["x"] - books[0]["x"], 3),
        min_gap_mm=min(
            round(1000 * (b["x"] - a["x"])) for a, b in zip(books, books[1:])
        ),
        problems=faults(books),
        layout=books,
    )


def run(plan, seed, rules_off=()):
    from env.robot import Robot

    books = layout(seed)
    game = Game(books, rules_off)
    with Robot(game, seed, plan) as robot:
        try:
            getattr(plans, plan)(robot)
        except TimeoutError:
            if not game.timed_out:
                raise
        if not game.over:
            game.submit()
        robot.record()
        return dict(
            completed=game.completed,
            timed_out=game.timed_out,
            seconds=game.seconds,
            source_score=game.score,
            benchmark_score=round(50 * len(game.slots) / N + 50 * game.score, 3),
            start=dict(books=books, qpos=robot.start),
            events=game.events,
            notes=game.events[-1].get("reason", ""),
        )
