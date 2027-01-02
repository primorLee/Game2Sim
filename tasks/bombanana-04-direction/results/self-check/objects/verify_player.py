"""Decode every frame of a Field Relay POV video. No graphics context, network or writes.

    python verify_player.py <recording.npz> <movie.mp4> --task tasks/bombanana-04-direction \
        --lang en --plan-label "Model identifier"

Use the same local fonts as the renderer when comparing the three textual HUD regions.
The central-crop comparison applies only to the relay camera, not the seated replay eye.
"""

import argparse
import json
import subprocess
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("video", type=Path)
    parser.add_argument("--task", type=Path)
    parser.add_argument("--lang", choices=["en", "zh"], default="en")
    parser.add_argument("--plan-label")
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--end", type=float)
    args = parser.parse_args()
    with np.load(args.input, allow_pickle=False) as data:
        meta = json.loads(str(data["metadata"]))
        r = SimpleNamespace(
            meta=meta,
            mobile=meta["robot"] == "mixed",
            robot=meta["robot"],
            times=None,
            t=data["t"],
            events=json.loads(str(data["events"])),
            states=[json.loads(s) for s in data["states"]],
        )
    task = args.task
    if task is None:
        root = Path(__file__).resolve().parents[5]
        task = root / "tasks" / ("bombanana-04-direction" + ("" if r.robot == "panda" else "-" + r.robot))
    sys.path.insert(0, str(task.resolve()))
    import movie as m

    r.cuts = m.Replay.plan_player_view(r)
    assert set(r.cuts) <= {"player", "relay"}
    assert np.allclose(r.eye, [0.335, -0.473, 0.46])
    hud = m.Display(r, args.lang)
    source = json.loads(
        subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(args.video)])
    )["streams"]
    assert len(source) == 1
    v = source[0]
    assert (v["width"], v["height"], v["codec_name"]) == (1920, 1080, "h264")
    assert v["r_frame_rate"] == v["avg_frame_rate"] and v["r_frame_rate"] in ("10/1", "20/1")
    fps = int(v["r_frame_rate"].split("/")[0])
    end = r.t[-1] if args.end is None else min(args.end, r.t[-1])
    times = np.arange(max(0, args.start), end - 1.0e-5, 1.0 / fps)
    indices = [int(np.argmin(abs(r.t - t))) for t in times]
    report_frames = 0
    if end == r.t[-1]:
        report_frames = round(fps * 2.2)
        indices.extend([len(r.t) - 1] * (round(fps * 0.65) + round(fps * 2.2)))
    assert len(indices) == int(v["nb_frames"]), (len(indices), v["nb_frames"])
    assert abs(float(v["duration"]) - len(indices) / fps) < 0.01
    # Compile crops into one small RGB atlas per frame, including the
    # relay's square vertical frustum and the simultaneous B inset.
    filters = (
        "[0:v]split=4[h][f][a][b];"
        "[h]crop=1512:180:0:0,scale=756:90:flags=area[hs];"
        "[f]crop=810:48:24:1018,scale=405:24:flags=area,pad=756:24:0:0[fs];"
        "[hs][fs]vstack=inputs=2[left];"
        "[a]crop=864:864:336:0,scale=96:96:flags=area[as];"
        "[b]crop=288:288:1584:418,scale=96:96:flags=area[bs];"
        "[as][bs]hstack=inputs=2,pad=192:114:0:0[right];"
        "[left][right]hstack=inputs=2[combined]"
    )
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-threads",
        "2",
        "-i",
        str(args.video),
        "-filter_complex_threads",
        "1",
        "-filter_complex",
        filters,
        "-map",
        "[combined]",
        "-fps_mode",
        "passthrough",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    ]

    @lru_cache(None)
    def clock_value(num, warning):
        image = Image.new("RGB", (184, 58), "#09161f")
        m.text(ImageDraw.Draw(image), (92, 30), num, 53, m.RED if warning else m.GOLD, "cond", "mm")
        return np.asarray(image.resize((92, 29), Image.Resampling.BOX))[:, :, 0]

    @lru_cache(None)
    def viewpoint(name):
        image = Image.new("RGB", (1512, 180), "#122326")
        r.eye_name = name
        hud.viewpoint(ImageDraw.Draw(image, "RGBA"))
        return np.asarray(image.crop((1136, 134, 1496, 170)).resize((180, 18), Image.Resampling.BOX))[
            :, :, 0
        ]

    @lru_cache(None)
    def planplate():
        plan = meta["plan"].upper()
        if args.plan_label and args.plan_label.lower() != plan.lower():
            plan = args.plan_label + " / " + plan
        image = Image.new("RGB", (810, 48), "#0b1923")
        m.text(
            ImageDraw.Draw(image),
            (11, 24),
            f"MUJOCO {meta['version']}    /    {m.ROBOTS[r.robot]}   /   {plan}   /   SEED {meta['seed']:02d}   /   1×   /   T+000.00 s",
            19,
            m.FOG,
            "cond",
            width=791,
        )
        frame = np.asarray(image.resize((405, 24), Image.Resampling.BOX))[:, :, 1]
        # Exclude the time digits, while keeping the plan, seed and speed.
        end = int(np.where(frame.max(axis=0) > 64)[0].max()) - 35
        return frame[:, :end]

    def confidence(observed, reference):
        a = observed.astype(np.float32).ravel()
        b = reference.astype(np.float32).ravel()
        a -= a.mean()
        b -= b.mean()
        return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1.0e-5))

    worst = {"clock": 1.0, "lens": 1.0, "plan_seed_speed": 1.0}
    seen = Counter()
    diffs = []
    totals = set()
    errors = []
    planmask = planplate()
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        for no, idx in enumerate(indices):
            raw = proc.stdout.read(114 * 948 * 3)
            assert len(raw) == 114 * 948 * 3, no
            frame = np.frombuffer(raw, np.uint8).reshape(114, 948, 3)
            status = r.states[idx]
            lens = str(r.cuts[idx])
            seen[lens] += 1

            def bar(origin):
                return sum(
                    int(frame[40:43, x : x + 10, 1].mean() > 145)
                    for x in [(origin + 48 * k + 7) // 2 for k in range(4)]
                )

            marks = sum(int(frame[32:35, 559 + 20 * k : 562 + 20 * k, 0].mean() > 155) for k in range(3))
            score = [bar(532), bar(777), marks]
            totals.add(score[0] + score[1])
            expected = [status[k] for k in ("color", "direction", "strikes")]
            if score != expected:
                errors.append((no, "score", score, expected))
            timer = clock_value(m.stamp(status["clock"], True), status["clock"] <= 30)
            glyphs = frame[67:85, 568:748, 0]
            values = {
                "clock": confidence(frame[18:47, 151:243, 0], timer),
                "lens": confidence(glyphs, viewpoint(lens)),
                "plan_seed_speed": confidence(frame[90:114, : planmask.shape[1], 1], planmask),
            }
            other = confidence(glyphs, viewpoint("relay" if lens == "player" else "player"))
            if values["lens"] <= other:
                errors.append((no, "lens mismatch", lens))
            for k, x in values.items():
                worst[k] = min(x, worst[k])
                if x < 0.87:
                    errors.append((no, k, round(x, 3)))
            # The final results card covers the middle of the image. Keep
            # checking all HUD fields, compare image pairs only while visible.
            if lens == "relay" and no < len(indices) - report_frames:
                # Exclude the top and bottom player HUD and scale both to 96x96.
                a = frame[21:85, 756:852].astype(np.int16)
                b = frame[21:85, 852:948].astype(np.int16)
                diff = float(np.abs(a - b).mean())
                diffs.append(diff)
                if diff > 14:
                    errors.append((no, "B altered sensor", round(diff, 3)))
        assert not proc.stdout.read(1)
        assert proc.wait() == 0
    result = dict(
        movie=args.video.name,
        recording=args.input.name,
        seed=meta["seed"],
        plan=meta["plan"],
        plan_label=args.plan_label,
        robot=r.robot,
        lang=args.lang,
        fps=fps,
        decoded=len(indices),
        duration_s=round(len(indices) / fps, 3),
        lens_frames=seen,
        progress_steps=sorted(totals),
        min_template_correlation={k: round(v, 4) for k, v in worst.items()},
        relay_frames_compared=len(diffs),
        relay_center_crop_max_mean_absolute_difference=round(max(diffs, default=0.0), 4),
        mismatches=len(errors),
    )
    if errors:
        result["examples"] = errors[:6]
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
