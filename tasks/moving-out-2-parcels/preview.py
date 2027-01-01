"""Generate review images from a single five-carton pilot on a development seed."""

from pathlib import Path

from PIL import Image

from env.trial import run


def main():
    dest = Path("results/media")
    dest.mkdir(parents=True, exist_ok=True)
    seen = set()

    def save(s, key, view):
        if key in seen:
            return
        seen.add(key)
        if view in {"main", "wrist", "head"}:
            img = s.observation()[view]
            Image.fromarray(img).save(dest / (key + ".png"))
        else:
            img = s.picture(1600, 900, view)
            Image.fromarray(img).convert("RGB").save(dest / (key + ".jpg"), quality=95)
        print(key, s.game.seconds, s.game.display(), flush=True)

    def observe(s):
        g = s.game
        if g.tick % 12 and g.outcome == "playing":
            return
        w = s.world
        x, _y, z = w.arm.tip()
        if g.tick == 0:
            save(s, "station", "main")
            save(s, "overview", "overview")
        if not g.lifted and w.arm.grip(w.parts["box_1"]):
            save(s, "wrist", "wrist")
            save(s, "head", "head")
        if len(g.lifted) == 1 and -0.9 < x < -0.7:
            save(s, "grip", "grip")
        if len(g.lifted) == 1 and x < -0.81 and z > 0.185:
            save(s, "pickup", "pickup")
        if len(g.lifted) == 1 and -0.35 < x < 0.25:
            save(s, "carry", "load")
        if g.outcome == "complete":
            save(s, "delivered", "drop")

    result = run("short_route", 0, observe=observe)
    assert result["completed"]
    assert len(seen) == 8


if __name__ == "__main__":
    main()
