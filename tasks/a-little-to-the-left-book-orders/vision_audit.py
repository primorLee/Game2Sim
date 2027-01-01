"""Offline, paired order recognition. Re-render both observation events from each trace."""

from pathlib import Path
import csv
import mujoco as mj
import numpy as np
from PIL import Image
from audit import rows
from env.rules import layout, by
from env.scene import xml
from env.variation import configure
from policies import vision, fixed


def assess(seed, export=None):
    books = layout(seed)
    model = mj.MjModel.from_xml_string(xml(books, seed))
    conditions = configure(model, seed)
    data = mj.MjData(model)
    frames = rows("agent", seed)
    images = []
    with mj.Renderer(model, height=720, width=960) as camera:
        for frame in frames:
            if not any(e["event"] == "observation" for e in frame["events"]):
                continue
            data.qpos[:] = frame["q"]
            mj.mj_forward(model, data)
            camera.update_scene(data, camera="survey")
            images.append(camera.render().copy())
    assert len(images) == 2
    if export:
        Image.fromarray(images[0]).save(export)
    # Both methods use the unobstructed half of each capture. Keep the old
    # threshold's design resolution and its fixed orthographic calibration.
    small = [
        np.array(Image.fromarray(im).resize((480, 360), Image.Resampling.BOX))
        for im in images
    ]
    old = [fixed.measure(im) for im in small]
    original = old[1][:3] + old[0][3:] if all(len(x) == 6 for x in old) else []
    single = vision.measure(images[0])
    new = vision.measure(*images)

    def metrics(pred):
        if len(pred) != 6:
            return 0, 0, ""
        order = sorted(range(6), key=lambda i: pred[i][0])
        error = max(
            max(abs(x - b["x"]), abs(y - b["y"])) for (_, x, y), b in zip(pred, books)
        )
        return (
            1,
            int(len({v[0] for v in pred}) == 6 and order == by(books, "height")),
            round(1000 * error, 3),
        )

    return [
        seed,
        *metrics(original),
        *metrics(single),
        *metrics(new),
        frames[-1]["score"],
        round(conditions["roll"], 2),
        round(conditions["exposure"], 3),
        str(conditions["mat"]),
    ]


if __name__ == "__main__":
    output = []
    for start in (200, 300):
        batch = [assess(i) for i in range(start, start + 16)]
        output += batch
        print(
            start,
            "fixed, single, paired, physically solved",
            *[sum(r[k] for r in batch) for k in (2, 5, 8, 10)],
        )
    with Path("results/vision.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "seed",
                "fixed_found",
                "fixed_strict_order",
                "fixed_max_xy_mm",
                "single_found",
                "single_strict_order",
                "single_max_xy_mm",
                "registered_found",
                "registered_strict_order",
                "registered_max_xy_mm",
                "completed",
                "roll_deg",
                "exposure",
                "mat_rgb",
            ]
        )
        writer.writerows(output)
