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
            photo(e, "ore", "ore")
        _x, y, z = e.world.tip()
        if z < 0.043 and y < -0.04:
            photo(e, "wrist", "wrist")
        if e.world.handled:
            photo(e, "station", "main")
            if y > 0.088 and z < 0.12:
                photo(e, "load", "load")
        if g.gears == 1 and g.plates == 2 and abs(z - 0.20) < 0.01:
            photo(e, "stock", "stock")
        if g.outcome == "complete":
            photo(e, "delivered", "stock")

    assert run("reserve", 8101, observe=observe)["completed"]
    assert seen == {"station", "ore", "wrist", "load", "stock", "delivered"}


if __name__ == "__main__":
    main()
