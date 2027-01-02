"""Capture evidence, full recordings, 1080p videos and same-source previews for Moon Sweepers.

Commands (run from the task folder):
    python capture.py evidence --out results/evidence.csv
    python capture.py record --plans win,shortcut,shortcut_rule_off,nothing --seeds 0-15
    python capture.py render win 0 results/media/win.mp4 --speed 4
    python capture.py render shortcut 0 results/media/shortcut.mp4 --speed 8
    python capture.py previews --out results/media/preview

Rendering needs MuJoCo's GLFW offscreen backend; if no DISPLAY is set the script starts a private Xvfb.
The full-resolution visual assets in downloads/ are produced by tools/get_assets.py, tools/make_textures.py
and tools/make_meshes.py. Without them the renderer falls back to env/scene.xml and marks the result as
not high fidelity.
"""

import argparse
import atexit
import csv
import gzip
import json
import math
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPTS = ROOT.parent.parent / "skills" / "game2sim" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PLANS = {
    "win": ("sweep_and_seal", ()),
    "shortcut": ("direct_dust_shortcut", ()),
    "shortcut_rule_off": ("direct_dust_shortcut", ("tool_policy",)),
    "nothing": ("nothing", ()),
}
SAMPLE_HZ = 20
CONTROL_HZ = 100
RECORDING_VERSION = 1


def ensure_display():
    if os.environ.get("DISPLAY"):
        return None
    xvfb = shutil.which("Xvfb")
    if not xvfb:
        return None
    display = ":97"
    proc = subprocess.Popen([xvfb, display, "-screen", "0", "1920x1080x24", "-nolisten", "tcp"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.environ["DISPLAY"] = display
    atexit.register(lambda: (proc.terminate(), proc.wait(timeout=3)))
    time.sleep(0.6)
    return proc


def parse_seeds(text):
    out = []
    for piece in str(text).split(","):
        first, _, last = piece.partition("-")
        out.extend(range(int(first), int(last or first) + 1))
    return out


def task_settings():
    import trials

    task = trials.load_task(ROOT)
    version = {
        "commit": (trials.commit_of(ROOT) or "no-git"),
        "code": trials.code_of(ROOT, task),
    }
    return task, version


def run_with_frames(plan, seed, rules_off=()):
    from env.trial import run

    frames = []
    result = run(plan, seed, rules_off=tuple(rules_off), observer=frames.append)
    return result, frames


# ---------------------------- evidence table ----------------------------

def write_trace(path, events):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(event, sort_keys=True) + "\n" for event in events)
    path.write_text(text, encoding="utf-8")


def evidence_row(condition, plan, off, seed, task, version, result):
    import trials

    forbidden = [e["event"] for e in result["events"] if e["event"] in task.get("prohibited_events", [])]
    row = {name: "" for name in trials.FIELDS}
    row.update(
        task_id=task["id"],
        commit=version["commit"],
        code=version["code"],
        simulator_build=task.get("simulator", ""),
        condition=condition,
        plan=plan,
        seed=str(seed),
        trial="0",
        start=trials.digest(result["start"]),
        completed=str(int(bool(result["completed"]))),
        timed_out=str(int(bool(result["timed_out"]))),
        seconds=str(round(float(result["seconds"]), 3)),
        source_score=str(round(float(result["source_score"]), 6)),
        benchmark_score=str(round(float(result["benchmark_score"]), 6)),
        prohibited_action=forbidden[0] if forbidden else "",
        trace_ref=f"results/traces/{condition}-{seed}-0.jsonl",
        notes=result.get("notes") or "",
    )
    return row


def cmd_evidence(args):
    import trials

    task, version = task_settings()
    rows = []
    jobs = [("shortcut_rule_off", "direct_dust_shortcut", ("tool_policy",), seed) for seed in range(16)]
    jobs += [("nothing", "nothing", (), seed) for seed in range(16)]
    for condition, plan, off, seed in jobs:
        began = time.time()
        result, _ = run_with_frames(plan, seed, off)
        write_trace(ROOT / f"results/traces/{condition}-{seed}-0.jsonl", result["events"])
        rows.append(evidence_row(condition, plan, off, seed, task, version, result))
        print(f"  {condition:18} seed {seed:<3} completed={int(result['completed'])} "
              f"timeout={int(result['timed_out'])} score={result['benchmark_score']:g} "
              f"({time.time() - began:.1f} s)", flush=True)
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, trials.FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {out} with {len(rows)} evidence rows")
    return 0


# ------------------------------ recordings ------------------------------

def _record_one(job):
    plan_key, seed, all_seeds = job
    plan, off = PLANS[plan_key]
    result, frames = run_with_frames(plan, seed, off)
    path = ROOT / "results" / "games" / f"{plan_key}-{seed}.jsonl.gz"
    path.parent.mkdir(parents=True, exist_ok=True)
    header = {
        "type": "header",
        "task": "moon-sweepers-dust-recovery",
        "plan": plan_key,
        "plan_fn": plan,
        "rules_off": list(off),
        "seed": seed,
        "sample_hz": SAMPLE_HZ,
        "control_hz": CONTROL_HZ,
        "version": RECORDING_VERSION,
        "layout_version": 1,
    }
    with gzip.open(path, "wt", encoding="utf-8", compresslevel=6) as handle:
        handle.write(json.dumps(header, sort_keys=True) + "\n")
        for frame in frames:
            handle.write(json.dumps(frame, sort_keys=True) + "\n")
        handle.write(json.dumps({"type": "result", "result": result}, sort_keys=True) + "\n")
    return plan_key, seed, len(frames), path.stat().st_size, path


def cmd_record(args):
    import multiprocessing as mp

    plan_keys = [p.strip() for p in args.plans.split(",") if p.strip()]
    seeds = parse_seeds(args.seeds)
    jobs = []
    for plan_key in plan_keys:
        if plan_key not in PLANS:
            raise SystemExit(f"unknown plan key {plan_key}; choose from {', '.join(PLANS)}")
        for seed in seeds:
            if plan_key != "win" and seed != 0 and not args.all_seeds:
                continue
            jobs.append((plan_key, seed, args.all_seeds))
    began = time.time()
    if len(jobs) > 1 and args.workers > 1:
        with mp.Pool(args.workers) as pool:
            results = pool.map(_record_one, jobs)
    else:
        results = [_record_one(job) for job in jobs]
    total = 0
    for plan_key, seed, count, size, path in results:
        total += size
        print(f"  recorded {path.name}: {count} frames, {size / 1024:.0f} KB")
    print(f"{len(results)} recordings in {time.time() - began:.1f} s, total {total / 1e6:.2f} MB")
    return 0


# ------------------------------- rendering -------------------------------

def assets_present():
    markers = [
        ROOT / "render" / "scene.xml",
        ROOT / "render" / "assets" / "panda_visual.xml",
        ROOT / "downloads" / "generated" / "textures_manifest.json",
        ROOT / "downloads" / "generated" / "meshes_manifest.json",
    ]
    if not all(path.exists() for path in markers):
        return False
    try:
        textures = json.loads(markers[2].read_text())["textures"]
        meshes = json.loads(markers[3].read_text())["assets"]
    except (ValueError, KeyError):
        return False
    for item in textures:
        if not (ROOT / item["highres"]).exists() or not (ROOT / item["committed"]).exists():
            return False
    for item in meshes:
        if not (ROOT / item["file"]).exists():
            return False
    panda_dir = ROOT / "downloads" / "menagerie" / "franka_emika_panda" / "assets"
    return panda_dir.exists() and len(list(panda_dir.glob("*.obj"))) >= 40


class RenderScene:
    """Renders frames from the same render scene and cameras used for previews, video and wrist view."""

    def __init__(self, high_fidelity=True):
        ensure_display()
        os.environ.setdefault("MUJOCO_GL", "glfw")
        import mujoco

        self.mujoco = mujoco
        self.high = bool(high_fidelity and assets_present())
        path = ROOT / "render" / "scene.xml" if self.high else ROOT / "env" / "scene.xml"
        if not path.exists():
            path = ROOT / "env" / "scene.xml"
            self.high = False
        self.model = mujoco.MjModel.from_xml_path(str(path))
        self.data = mujoco.MjData(self.model)
        self.renderers = {}
        self._layouts = {}

    def _set_joint(self, name, values):
        model = self.model
        jid = model.joint(name).id
        adr = int(model.jnt_qposadr[jid])
        n = 7 if model.jnt_type[jid] == self.mujoco.mjtJoint.mjJNT_FREE else 1
        if n == 1:
            self.data.qpos[adr] = float(values if not isinstance(values, (list, tuple)) else values[0])
        else:
            self.data.qpos[adr:adr + n] = [float(v) for v in values]

    def apply_frame(self, frame, layout=None):
        q = frame["qpos"]
        for i in range(7):
            self._set_joint(f"joint{i + 1}", q[i])
        self._set_joint("finger_joint1", q[7])
        self._set_joint("finger_joint2", q[7])
        for i, pose in enumerate(frame["samples"]):
            self._set_joint(f"dust_joint_{i}", pose)
        self._set_joint("brush_joint", frame["brush"])
        self._set_joint("latch_joint", frame["latch"])
        if layout is not None:
            for i, sample in enumerate(layout["samples"]):
                name = f"dust_geom_{i}"
                if self.model.ngeom and self.model.geom(name).id >= 0:
                    self.model.geom_size[self.model.geom(name).id, 1] = float(sample["height"]) / 2.0
        self.mujoco.mj_forward(self.model, self.data)

    def render(self, camera, width, height, frame, layout=None):
        self.apply_frame(frame, layout)
        key = (int(width), int(height))
        if key not in self.renderers:
            self.renderers[key] = self.mujoco.Renderer(self.model, int(height), int(width))
        renderer = self.renderers[key]
        renderer.update_scene(self.data, camera=camera)
        return renderer.render()

    def close(self):
        for renderer in self.renderers.values():
            try:
                renderer.close()
            except Exception:
                pass
        self.renderers.clear()


def hud_lines(frame, plan_name, seed, speed=None, high=None):
    latch = frame["latch"]
    lines = [
        f"plan: {plan_name}    seed: {seed}",
        f"sim time: {frame['t']:.2f} s    speed: x{speed if speed else 1}",
        f"recovered: {frame['score']:.1f} g    benchmark: {frame['benchmark']:.0f}",
        f"accepted: {len(frame['accepted'])}/5    latch: {latch:.3f} m    held: {frame['held'] or '-'}",
        f"action: {frame['action']}    events: {frame['events']}",
    ]
    if high is not None:
        lines.append("render: " + ("high-fidelity render scene" if high else "fallback physics scene"))
    return lines


def annotate(image_np, lines, wrist_np=None, font_size=28, hud=True):
    from PIL import Image, ImageDraw, ImageFont

    base = Image.fromarray(image_np.astype("uint8"), mode="RGB").convert("RGBA")
    width, height = base.size
    if wrist_np is not None:
        wrist = Image.fromarray(wrist_np.astype("uint8"), mode="RGB")
        ww, wh = wrist.size
        x0, y0 = width - ww - 24, height - wh - 24
        base.paste(wrist, (x0, y0))
        draw_border = ImageDraw.Draw(base)
        draw_border.rectangle([x0 - 2, y0 - 2, x0 + ww + 1, y0 + wh + 1], outline=(230, 180, 60, 255), width=3)
    if hud:
        overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        font = ImageFont.load_default(size=font_size)
        line_height = font_size + 8
        panel_w = min(width - 32, max(360, int(font_size * 21)))
        panel_h = line_height * len(lines) + 20
        draw.rounded_rectangle([12, 12, 12 + panel_w, 12 + panel_h], radius=10, fill=(8, 12, 16, 168), outline=(232, 182, 62, 230), width=2)
        for i, line in enumerate(lines):
            draw.text((24, 20 + i * line_height), line, fill=(240, 244, 246, 255), font=font)
        base = Image.alpha_composite(base, overlay)
    return base.convert("RGB")


def nearest_frame(frames, t):
    return min(frames, key=lambda f: abs(f["t"] - t))


def cmd_render(args):
    plan_key = args.plan if args.plan in PLANS else None
    if plan_key is None:
        raise SystemExit(f"unknown plan {args.plan}; choose from {', '.join(PLANS)}")
    plan, off = PLANS[plan_key]
    result, frames = run_with_frames(plan, args.seed, off)
    if not frames:
        raise SystemExit("the trial produced no frames")
    renderer = RenderScene(high_fidelity=not args.fallback)
    layout = None
    if renderer.high:
        from env import world as W

        layout = W.layout(args.seed)
    import imageio.v2 as imageio

    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    step = max(1, int(round(args.speed)))
    indices = list(range(0, len(frames), step))
    if indices[-1] != len(frames) - 1:
        indices.append(len(frames) - 1)
    width, height = args.width, args.height
    writer = imageio.get_writer(
        str(out),
        fps=20,
        codec="libx264",
        macro_block_size=1,
        ffmpeg_params=["-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-movflags", "+faststart"],
    )
    began = time.time()
    still_index = indices[len(indices) // 2]
    still_saved = False
    try:
        for n, idx in enumerate(indices):
            frame = frames[idx]
            main = renderer.render("player", width, height, frame, layout)
            wrist = renderer.render("wrist", 400, 225, frame, layout)
            lines = hud_lines(frame, plan_key, args.seed, speed=args.speed, high=renderer.high)
            image = annotate(main, lines, wrist_np=wrist, font_size=30)
            import numpy as np

            writer.append_data(np.asarray(image, dtype="uint8"))
            if idx == still_index:
                still_path = out.with_name(out.stem + "-still.jpg")
                image.save(still_path, quality=90)
                still_saved = True
            if n % 40 == 0:
                print(f"  frame {n + 1}/{len(indices)} (t={frame['t']:.1f} s)", flush=True)
    finally:
        high_used = renderer.high
        writer.close()
        renderer.close()
    still_path = out.with_name(out.stem + "-still.jpg")
    print(f"wrote {out} ({len(indices)} frames at 20 fps, {time.time() - began:.1f} s), "
          f"still {still_path if still_path.exists() else 'missing'}, high_fidelity={high_used}")
    print(f"result: completed={result['completed']} timed_out={result['timed_out']} seconds={result['seconds']} "
          f"benchmark={result['benchmark_score']}")
    return 0


def cmd_previews(args):
    seed = args.seed
    plan, off = PLANS["win"]
    result, frames = run_with_frames(plan, seed, off)
    renderer = RenderScene(high_fidelity=not args.fallback)
    layout = None
    if renderer.high:
        from env import world as W

        layout = W.layout(seed)
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out.mkdir(parents=True, exist_ok=True)
    specs = [
        ("whole-room.jpg", "whole_room", 1920, 1080, 6.0),
        ("handles-closeup.jpg", "handles_closeup", 1920, 1080, 9.8),
        ("robot-at-work.jpg", "robot_at_work", 1920, 1080, 14.8),
        ("wrist-camera.jpg", "wrist", 400, 225, 7.0),
        ("lunar-window.jpg", "lunar_window", 1920, 1080, 6.5),
        ("canister-latch.jpg", "canister_latch", 1920, 1080, min(37.8, frames[-1]["t"])),
    ]
    from PIL import Image

    meta = []
    for name, camera, width, height, t in specs:
        frame = nearest_frame(frames, t)
        image_np = renderer.render(camera, width, height, frame, layout)
        path = out / name
        Image.fromarray(image_np, mode="RGB").save(path, quality=90)
        meta.append({"file": path.relative_to(ROOT).as_posix(), "camera": camera, "width": width,
                     "height": height, "frame_t": frame["t"], "seed": seed,
                     "high_fidelity": renderer.high})
        print(f"  preview {name}: camera={camera} {width}x{height} t={frame['t']:.2f} s")
    renderer.close()
    (out / "previews.json").write_text(json.dumps({"task": "moon-sweepers-dust-recovery", "previews": meta}, indent=1), encoding="utf-8")
    print(f"wrote {len(meta)} previews to {out}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    ev = sub.add_parser("evidence", help="write results/evidence.csv with shortcut_rule_off and nothing rows")
    ev.add_argument("--out", default="results/evidence.csv")
    ev.set_defaults(func=cmd_evidence)

    rec = sub.add_parser("record", help="write 20 Hz full recordings to results/games")
    rec.add_argument("--plans", default="win")
    rec.add_argument("--seeds", default="0-15")
    rec.add_argument("--all-seeds", action="store_true", help="record non-winning plans on every seed too")
    rec.add_argument("--workers", type=int, default=1)
    rec.set_defaults(func=cmd_record)

    ren = sub.add_parser("render", help="render one trial to an mp4 video and a still")
    ren.add_argument("plan")
    ren.add_argument("seed", type=int)
    ren.add_argument("out")
    ren.add_argument("--speed", type=float, default=4.0, help="simulation speed-up factor shown in the HUD")
    ren.add_argument("--width", type=int, default=1920)
    ren.add_argument("--height", type=int, default=1080)
    ren.add_argument("--fallback", action="store_true", help="force the compact env/scene.xml renderer")
    ren.set_defaults(func=cmd_render)

    pre = sub.add_parser("previews", help="render the committed preview stills from the same scene and cameras")
    pre.add_argument("--out", default="results/media/preview")
    pre.add_argument("--seed", type=int, default=0)
    pre.add_argument("--fallback", action="store_true")
    pre.set_defaults(func=cmd_previews)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
