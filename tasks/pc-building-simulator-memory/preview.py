"""Recreate the review frames using only the running simulator and its model cameras."""

from pathlib import Path

from PIL import Image

from env.trial import run


def main():
    where = Path("results/media")
    where.mkdir(parents=True, exist_ok=True)
    seen = set()

    def photo(session, name, view):
        if name in seen:
            return
        seen.add(name)
        if view in ("wrist", "main"):
            pixels = session.observation()[view]
            Image.fromarray(pixels).save(where / (name + ".png"))
        else:
            pixels = session.picture(1600, 900, view)
            Image.fromarray(pixels).convert("RGB").save(where / (name + ".jpg"), quality=95)
        print(name, round(session.game.seconds, 3), session.game.display(), flush=True)

    def observe(e):
        g = e.game
        if g.tick % 12 and g.outcome == "playing":
            return
        if g.tick == 0:
            photo(e, "board", "board")
        _x, y, z = e.world.tip()
        if g.released and not g.removed:
            photo(e, "latch", "latch")
        if g.removed and z > 0.138:
            photo(e, "station", "main")
        if g.latched and y < -0.075 and z < 0.12:
            photo(e, "power", "power")
        if g.returned:
            if y < -0.19 and z < 0.069:
                photo(e, "wrist", "wrist")
            if abs(y) < 0.045 and z < 0.116:
                photo(e, "insert", "insert")

    assert run("capacity_first", 7101, observe=observe)["completed"]
    assert seen == {"station", "latch", "wrist", "insert", "board", "power"}


if __name__ == "__main__":
    main()
