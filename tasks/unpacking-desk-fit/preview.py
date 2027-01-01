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
            photo(e, "station", "main")
        x, _y, z = e.world.tip()
        if 0.05 < e.world.cover_position() < 0.119:
            photo(e, "slide", "open")
        if g.opened and z > 0.19:
            photo(e, "items", "items")
        if g.opened and 0.535 < x < 0.56 and z < 0.044:
            photo(e, "wrist", "wrist")
        if g.lifted and z > 0.16:
            photo(e, "transfer", "main")
        if g.outcome == "complete":
            photo(e, "placed", "placed")

    assert run("reserve", 4201, observe=observe)["completed"]
    assert seen == {"station", "slide", "wrist", "items", "transfer", "placed"}


if __name__ == "__main__":
    main()
