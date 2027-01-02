"""Record full trial states and render review videos from those recordings.

    python capture.py record --plans win,lose,bleeding_off,shortcut
    python capture.py render win 0 results/media/win.mp4 --stride 4
    python capture.py render lose 0 results/media/lose.mp4 --stride 2

Recording uses the same env.trial.run as the published trial table. Rendering
is offline and changes no physics or result. Needs Pillow and imageio-ffmpeg
only to render; recording needs the same packages as env/requirements.txt.
"""
import argparse
import gzip
import io
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
GAMES = RESULTS / "games"
MEDIA = RESULTS / "media"
RENDER_SCENE = ROOT / "render" / "scene.xml"
PLANS = {
    "win": ("winning_swap", ()),
    "lose": ("clamp_omitted", ()),
    "bleeding_off": ("clamp_omitted", ("bleeding",)),
    "shortcut": ("carrier_height_drop", ()),
    "shortcut_guard_off": ("carrier_height_drop", ("placement_guard",)),
}
SAMPLE_TICKS = 5  # 20 Hz from the 100 Hz control clock


def seeds(text):
    out = []
    for part in text.split(","):
        a, sep, b = part.partition("-")
        out.extend(range(int(a), int(b or a) + 1))
    return out


def _frame(ep):
    w, g = ep.world, ep.game
    d = w.data
    return {
        "t": round(g.seconds, 3),
        "robot": [round(float(d.qpos[a]), 6) for a in [*w.arm_qadr, *w.finger_qadr]],
        "organs": [[round(float(v), 6) for v in d.qpos[w.qadr[n]:w.qadr[n] + 7]] for n in w.bodies],
        "retractor": round(w.retractor_extension(), 6),
        "ctrl": [round(float(v), 5) for v in d.ctrl[:8]],
        "contacts": [int(w.robot_contacts(n)) for n in w.bodies],
        "reserve": round(g.reserve, 3), "score": round(g.source_score, 2), "completed": g.completed,
        "dead": g.dead, "timed_out": g.timed_out, "retractor_locked": g.retractor_locked,
        "seated": len(g.seated), "disposed": len(g.disposed), "events": len(g.events),
    }


def record(key, seed, folder=GAMES):
    from env.trial import run
    plan, off = PLANS[key]
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    name = ("bleeding_off" if key == "bleeding_off" else key) + f"-{seed}.jsonl.gz"
    path = folder / name
    began = time.time(); count = [0]
    with path.open("wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
            text = io.TextIOWrapper(gz, encoding="utf-8", newline="\n")
            text.write(json.dumps({"type": "header", "task": "surgeon-simulator-organ-swap", "plan": plan, "rules_off": list(off),
                                   "seed": seed, "sample_hz": 20, "control_hz": 100, "version": 1}, separators=(",", ":")) + "\n")

            def observe(ep):
                if ep.game.tick % SAMPLE_TICKS == 0 or ep.game.over:
                    text.write(json.dumps(_frame(ep), separators=(",", ":")) + "\n")
                    count[0] += 1

            result = run(plan, seed, off, observer=observe)
            text.write(json.dumps({"type": "result", "completed": result["completed"], "timed_out": result["timed_out"],
                                   "seconds": round(result["seconds"], 3), "source_score": result["source_score"],
                                   "events": result["events"], "notes": result["notes"]}, separators=(",", ":")) + "\n")
            text.flush()
    print(f"record {key} seed {seed}: {count[0]} states, {result['source_score']:.0f}, {time.time()-began:.1f}s -> {path.name}", flush=True)
    return path


def read_recording(path):
    header, frames, result = None, [], None
    with gzip.open(path, "rt", encoding="utf-8") as file:
        for line in file:
            obj = json.loads(line)
            if obj.get("type") == "header":
                header = obj
            elif obj.get("type") == "result":
                result = obj
            else:
                frames.append(obj)
    if header is None or not frames:
        raise ValueError(f"{path} is not a complete recording")
    return header, frames, result


def _font(size, bold=False):
    names = ["C:/Windows/Fonts/seguisb.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for path in names:
        try:
            from PIL import ImageFont
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    from PIL import ImageFont
    return ImageFont.load_default()


def _label(draw, xy, text, font, fill, anchor="la"):
    x, y = xy
    # restrained drop shadow keeps labels legible on bright stainless steel
    draw.text((x + 2, y + 2), text, font=font, fill=(0, 0, 0, 190), anchor=anchor)
    draw.text((x, y), text, font=font, fill=fill, anchor=anchor)


def render(key, seed, output, stride=4, fps=20, recording=None, still=None):
    import numpy as np
    import mujoco
    from PIL import Image, ImageDraw, ImageEnhance
    import imageio.v2 as imageio
    from env.world import World, SCENE

    path = Path(recording) if recording else GAMES / (key + f"-{seed}.jsonl.gz")
    header, frames, result = read_recording(path)
    w = World(seed)  # read the calibrated qpos addresses; recording stays on the physics model
    m = mujoco.MjModel.from_xml_path(str(RENDER_SCENE))
    d = mujoco.MjData(m)
    if m.nq != w.model.nq:
        raise RuntimeError("render and physics models disagree on qpos layout")
    hand_camera = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_CAMERA, "wrist")
    opt = mujoco.MjvOption()
    opt.geomgroup[:] = [1, 1, 1, 0, 0, 0]
    main_renderer = mujoco.Renderer(m, 720, 1280)
    wrist_renderer = mujoco.Renderer(m, 225, 400)
    cam = mujoco.MjvCamera()
    cam.type = mujoco.mjtCamera.mjCAMERA_FREE
    cam.lookat[:] = [0.48, 0.10, 1.04]
    cam.distance = 2.18
    cam.azimuth = 124
    cam.elevation = -4

    title_font, big_font, mid_font, small_font, mono = _font(24, True), _font(46, True), _font(27, True), _font(21), _font(19)
    names = ["win", "lose", "bleeding_off", "shortcut", "shortcut_guard_off"]
    pretty = {
        "win": ("WINNING PLAN", "retract, extract, implant in matched collars", (72, 220, 202)),
        "lose": ("LOSING PLAN", "same skills, retraction omitted", (255, 148, 73)),
        "bleeding_off": ("LOSING PLAN · bleeding rule off", "ablation: the omitted retractor no longer kills", (180, 190, 198)),
        "shortcut": ("SHORTCUT", "drop grafts from carrier height", (255, 170, 72)),
        "shortcut_guard_off": ("SHORTCUT · placement guard off", "ablation: uncontrolled insertion would count", (180, 190, 198)),
    }
    title, subtitle, accent = pretty.get(key, (key.upper(), "", (72, 220, 202)))
    output = Path(output); output.parent.mkdir(parents=True, exist_ok=True)
    frames_used = frames[::stride]
    if frames_used[-1] is not frames[-1]:
        frames_used.append(frames[-1])
    speed = stride * (20.0 / fps)
    started = time.time(); best_still = None; best_gap = 999

    def put_frame(draw, state, main_wrist):
        # top glass strip
        draw.rounded_rectangle((20, 18, 1260, 106), radius=18, fill=(7, 19, 24, 216), outline=(255, 255, 255, 35), width=1)
        draw.rounded_rectangle((34, 34, 41, 90), radius=3, fill=accent + (255,))
        _label(draw, (58, 31), "SURGICAL BENCH", title_font, (142, 164, 171, 255))
        _label(draw, (58, 56), "organ swap  /  Game2Sim", mid_font, (243, 246, 242, 255))
        _label(draw, (1234, 33), title, title_font, accent + (255,), anchor="ra")
        _label(draw, (1234, 63), f"SEED {seed:02d}   ·   {speed:g}× speed", mid_font, (232, 238, 234, 255), anchor="ra")

        # bottom scoreboard
        draw.rounded_rectangle((20, 614, 705, 700), radius=16, fill=(7, 19, 24, 216), outline=(255, 255, 255, 35), width=1)
        score = state["score"]; reserve = state["reserve"]
        _label(draw, (42, 625), "IMPLANTS", small_font, (142, 164, 171, 255))
        _label(draw, (43, 648), f"{state['seated']} / 2", big_font, (243, 246, 242, 255))
        _label(draw, (220, 625), "BLOOD RESERVE", small_font, (142, 164, 171, 255))
        ratio = max(0.0, min(1.0, reserve / 100.0))
        draw.rounded_rectangle((220, 658, 462, 682), radius=8, fill=(29, 46, 50, 255))
        gauge = (72, 220, 202) if ratio > .5 else ((255, 170, 72) if ratio > .15 else (255, 93, 84))
        if ratio > 0:
            draw.rounded_rectangle((220, 658, 220 + max(18, int(242 * ratio)), 682), radius=8, fill=gauge + (255,))
        _label(draw, (220, 648), f"{reserve:5.1f}%", small_font, (232, 238, 234, 255))
        _label(draw, (490, 625), "RETRACTOR", small_font, (142, 164, 171, 255))
        latched = state["retractor_locked"]
        _label(draw, (490, 651), "LOCKED" if latched else "OPEN / SKIPPED", mid_font, ((72, 220, 202) if latched else (255, 148, 73)) + (255,))
        _label(draw, (490, 676), f"rack {state['retractor']*1000:4.1f} mm", small_font, (142, 164, 171, 255))

        # simulation clock / plan subtitle
        draw.rounded_rectangle((20, 112, 552, 148), radius=12, fill=(7, 19, 24, 184))
        _label(draw, (33, 118), f"t = {state['t']:05.2f} s", mono, (232, 238, 234, 255))
        _label(draw, (175, 118), subtitle, small_font, (190, 207, 209, 255))

        # outcome pill when the run ends, or live state
        if state["completed"]:
            draw.rounded_rectangle((908, 122, 1260, 187), radius=16, fill=(17, 112, 105, 232), outline=(134, 246, 223, 255), width=2)
            _label(draw, (1084, 135), "PROCEDURE COMPLETE", mid_font, (240, 255, 248, 255), anchor="ma")
        elif state["dead"]:
            draw.rounded_rectangle((908, 122, 1260, 187), radius=16, fill=(138, 30, 38, 232), outline=(255, 154, 138, 255), width=2)
            _label(draw, (1084, 135), "EXSANGUINATION", mid_font, (255, 239, 230, 255), anchor="ma")
        elif state["timed_out"]:
            draw.rounded_rectangle((908, 122, 1260, 187), radius=16, fill=(67, 60, 43, 232), outline=(255, 205, 135, 255), width=2)
            _label(draw, (1084, 135), "ADMINISTRATIVE TIMEOUT", mid_font, (255, 244, 225, 255), anchor="ma")

    with imageio.get_writer(str(output), fps=fps, codec="libx264", quality=8, pixelformat="yuv420p", macro_block_size=1,
                            ffmpeg_params=["-preset", "medium", "-crf", "22", "-movflags", "+faststart"]) as writer:
        for i, state in enumerate(frames_used):
            d.qpos[:] = 0.0
            for a, v in zip([*w.arm_qadr, *w.finger_qadr], state["robot"]):
                d.qpos[a] = v
            for name, q in zip(w.bodies, state["organs"]):
                d.qpos[w.qadr[name]:w.qadr[name] + 7] = q
            d.qpos[w.retractor_qadr] = state["retractor"]
            mujoco.mj_forward(m, d)
            main_renderer.update_scene(d, cam, opt)
            main = Image.fromarray(main_renderer.render()).convert("RGBA")
            wrist_renderer.update_scene(d, hand_camera, opt)
            wrist = Image.fromarray(wrist_renderer.render()).convert("RGBA").resize((400, 225), Image.Resampling.LANCZOS)
            # wrist inset and its label are composited on the main "player" view
            main.alpha_composite(wrist, (1280 - 400 - 24, 720 - 225 - 24))
            overlay = Image.new("RGBA", main.size, (0, 0, 0, 0)); draw = ImageDraw.Draw(overlay)
            draw.rectangle((1280 - 424, 720 - 249, 1280 - 24, 720 - 24), outline=(242, 246, 240, 215), width=2)
            draw.rounded_rectangle((1280 - 402, 720 - 227, 1280 - 24, 720 - 191), radius=9, fill=(7, 19, 24, 205))
            _label(draw, (1280 - 394, 720 - 225), "WRIST CAMERA  ·  policy view", small_font, (243, 246, 242, 255))
            put_frame(draw, state, wrist)
            composed = ImageEnhance.Brightness(Image.alpha_composite(main, overlay).convert("RGB")).enhance(1.035)
            writer.append_data(np.asarray(composed))
            if i % 80 == 0:
                print(f"render {output.name}: {i}/{len(frames_used)} frames", flush=True)
            gap = abs(state["t"] - 55.5)
            if gap < best_gap and state["completed"] is False:
                best_gap, best_still = gap, composed.copy()
        # results card for two seconds
        final = frames_used[-1]
        for _ in range(fps * 2):
            overlay = Image.new("RGBA", (1280, 720), (0, 0, 0, 0)); draw = ImageDraw.Draw(overlay)
            draw.rounded_rectangle((300, 265, 980, 475), radius=24, fill=(7, 19, 24, 234), outline=accent + (255,), width=3)
            outcome = "PROCEDURE COMPLETE" if final["completed"] else ("EXSANGUINATION" if final["dead"] else "NOT COMPLETED")
            _label(draw, (640, 300), outcome, big_font, accent + (255,), anchor="ma")
            line = f"score {final['score']:.0f} / 100     reserve {final['reserve']:.1f}%     t = {final['t']:.2f} s"
            _label(draw, (640, 370), line, mid_font, (238, 244, 240, 255), anchor="ma")
            if final["completed"]:
                detail = "both grafts accepted · both failed organs removed · retractor locked"
            elif final["dead"]:
                detail = "second unretracted extraction exceeded the blood reserve"
            else:
                detail = "uncontrolled insertion rejected by the placement guard"
            _label(draw, (640, 412), detail, small_font, (170, 190, 194, 255), anchor="ma")
            writer.append_data(np.asarray(Image.alpha_composite(main, overlay).convert("RGB")))
    main_renderer.close(); wrist_renderer.close()
    if still and best_still is not None:
        Path(still).parent.mkdir(parents=True, exist_ok=True); best_still.save(still, quality=92, optimize=True)
    size = output.stat().st_size / 1e6
    print(f"rendered {output}: {len(frames_used)} source frames, {speed:g}x, {len(frames_used)/fps+2:.1f}s video, {size:.2f} MB, wall {time.time()-started:.1f}s", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    rec = sub.add_parser("record")
    rec.add_argument("--plans", default="win")
    rec.add_argument("--seeds", type=seeds, default=[0])
    ren = sub.add_parser("render")
    ren.add_argument("key", choices=list(PLANS))
    ren.add_argument("seed", type=int, default=0)
    ren.add_argument("output", type=Path)
    ren.add_argument("--stride", type=int, default=4)
    ren.add_argument("--fps", type=int, default=20)
    ren.add_argument("--recording", type=Path)
    ren.add_argument("--still", type=Path)
    allp = sub.add_parser("all")
    allp.add_argument("--seeds", type=seeds, default=list(range(16)))
    args = parser.parse_args()
    if args.command == "record":
        for key in args.plans.split(","):
            for seed in args.seeds:
                record(key, seed)
    elif args.command == "render":
        render(args.key, args.seed, args.output, args.stride, args.fps, args.recording, args.still)
    elif args.command == "all":
        for seed in args.seeds:
            record("win", seed)
        for key in ("lose", "bleeding_off", "shortcut"):
            record(key, 0)
        render("win", 0, MEDIA / "win.mp4", stride=4, still=MEDIA / "win-still.jpg")
        render("lose", 0, MEDIA / "lose.mp4", stride=2, still=MEDIA / "lose-still.jpg")


if __name__ == "__main__":
    main()
