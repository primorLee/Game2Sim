"""Records 20 Hz trials to jsonl.gz and renders 720p PiP videos plus 24-frame contact sheets.

Run from the task folder:
    MUJOCO_GL=osmesa python capture.py interleaved_grill 0 --record results/games/win-0.jsonl.gz \
        --video results/media/win.mp4 --sheet /path/to/sheet.png
"""

import argparse
import gzip
import json
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

TASK_DIR = Path(__file__).resolve().parent
if str(TASK_DIR) not in sys.path:
    sys.path.insert(0, str(TASK_DIR))

from env.world import BurgeriaWorld  # noqa: E402
from policies import plans  # noqa: E402


def _load_font(size: int):
    for candidate in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def _compose_frame(
    main_rgb: np.ndarray,
    head_rgb: np.ndarray,
    plan_label: str,
    seed: int,
    world: BurgeriaWorld,
    speed_x: int,
    font_lg,
    font_sm,
) -> np.ndarray:
    img = Image.fromarray(main_rgb)
    draw = ImageDraw.Draw(img, "RGBA")

    # Top HUD bar
    draw.rectangle([0, 0, 1280, 44], fill=(22, 22, 26, 220))
    deadline = world.game.number["order_deadline"]
    deadline_str = "OFF" if "order_deadline" in world.game.off else f"{deadline:.0f}s"
    status = (
        "COMPLETED"
        if world.game.completed
        else ("TIMEOUT" if world.game.timed_out else ("FAILED" if world.game.over else "RUNNING"))
    )
    hud_left = (
        f"Plan: {plan_label}   Seed: {seed}   "
        f"Tickets: {len(world.game.served_tickets)}/3   "
        f"Patties: {len(world.game.cooked_patties)}/3   "
        f"Time: {world.game.seconds:5.1f}s / {deadline_str}   "
        f"Speed: {speed_x}x"
    )
    draw.text((16, 11), hud_left, fill=(246, 244, 238, 255), font=font_lg)

    badge_color = (
        (46, 160, 67, 255)
        if world.game.completed
        else ((210, 64, 52, 255) if world.game.over else (58, 120, 200, 255))
    )
    draw.rounded_rectangle([1118, 8, 1264, 36], radius=6, fill=badge_color)
    draw.text((1134, 13), status, fill=(255, 255, 255, 255), font=font_sm)

    # Bottom ticket legend bar
    draw.rectangle([0, 686, 1280, 720], fill=(22, 22, 26, 210))
    tt = world.layout["ticket_toppings"]
    cook_parts = []
    for i in range(1, 4):
        tr = world.cook_trackers[f"patty_{i}"]
        state = "BURN" if tr.burned else ("COOK" if tr.cooked else f"{tr.side_b_s:.0f}/{tr.side_a_s:.0f}s")
        cook_parts.append(f"P{i}:{state}")
    footer = (
        f"Tickets  T1:{tt[1]}  T2:{tt[2]}  T3:{tt[3]}    |    "
        f"Grill {'  '.join(cook_parts)}    |    "
        f"Action: {world.active_action}"
    )
    draw.text((16, 694), footer, fill=(230, 228, 222, 255), font=font_sm)

    # Robot head camera PiP inset in top-right
    pip_w, pip_h = 288, 216
    pip = Image.fromarray(head_rgb).resize((pip_w, pip_h), Image.BILINEAR)
    px0, py0 = 1280 - pip_w - 16, 56
    draw.rectangle([px0 - 3, py0 - 3, px0 + pip_w + 3, py0 + pip_h + 3], fill=(242, 240, 235, 240))
    img.paste(pip, (px0, py0))
    draw.rectangle([px0, py0, px0 + 118, py0 + 22], fill=(22, 22, 26, 200))
    draw.text((px0 + 8, py0 + 4), "Robot camera", fill=(245, 245, 245, 255), font=font_sm)

    return np.asarray(img, dtype=np.uint8)


def _save_contact_sheet(frames: List[np.ndarray], path: Path, cols: int = 6, rows: int = 4) -> None:
    if not frames:
        return
    total = cols * rows
    idxs = np.linspace(0, len(frames) - 1, total).round().astype(int)
    tw, th = 320, 180
    sheet = Image.new("RGB", (cols * tw, rows * th), (18, 18, 20))
    for k, idx in enumerate(idxs):
        tile = Image.fromarray(frames[int(idx)]).resize((tw, th), Image.BILINEAR)
        sheet.paste(tile, ((k % cols) * tw, (k // cols) * th))
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)


def capture(
    plan_name: str,
    seed: int,
    rules_off: Tuple[str, ...] = (),
    record_path: Optional[Path] = None,
    video_path: Optional[Path] = None,
    sheet_path: Optional[Path] = None,
    plan_label: Optional[str] = None,
    fast_speed: int = 3,
    fps: int = 20,
) -> dict:
    label = plan_label or plan_name
    records: List[dict] = []
    sheet_frames: List[np.ndarray] = []

    font_lg = _load_font(19)
    font_sm = _load_font(14)

    ffmpeg_proc = None
    if video_path is not None:
        video_path.parent.mkdir(parents=True, exist_ok=True)
        ffmpeg_proc = subprocess.Popen(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-f", "rawvideo", "-vcodec", "rawvideo",
                "-s", "1280x720", "-pix_fmt", "rgb24", "-r", str(fps),
                "-i", "-",
                "-c:v", "libx264", "-crf", "26", "-preset", "medium",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(video_path),
            ],
            stdin=subprocess.PIPE,
        )

    # First-pass simulation to collect 20 Hz records and identify slow-down windows around key events.
    event_times: List[float] = []
    frame_idx = 0
    step_count = 0

    world = BurgeriaWorld(seed=seed, rules_off=rules_off, recorder=None)
    r_main = None
    r_head = None
    if ffmpeg_proc is not None or sheet_path is not None:
        import mujoco
        r_main = mujoco.Renderer(world.model, 720, 1280)
        r_head = mujoco.Renderer(world.model, 320, 240)

    def render_pair(w: BurgeriaWorld) -> Tuple[np.ndarray, np.ndarray]:
        r_main.update_scene(w.data, camera="overview_cam")
        main_img = r_main.render().copy()
        r_head.update_scene(w.data, camera="d435i_camera_rgb")
        head_img = np.rot90(r_head.render().copy(), k=1)
        return main_img, head_img

    def on_record(w: BurgeriaWorld) -> None:
        nonlocal frame_idx, step_count
        snap = w.snapshot_20hz()
        if record_path is not None:
            records.append(snap)
        if r_main is None:
            return
        key_action = w.active_action.startswith(("flip:", "press_bell"))
        if w.game.events and w.game.events[-1]["t"] > (event_times[-1] if event_times else -1.0):
            event_times.append(w.game.events[-1]["t"])
        slow = key_action or any(abs(w.game.seconds - t_ev) <= 1.0 for t_ev in event_times[-3:])
        speed_x = 1 if slow else fast_speed
        step_count += 1
        if (step_count - 1) % speed_x != 0 and not w.game.over:
            return
        main, head = render_pair(w)
        comp = _compose_frame(main, head, label, seed, w, speed_x, font_lg, font_sm)
        if ffmpeg_proc is not None and ffmpeg_proc.stdin is not None:
            ffmpeg_proc.stdin.write(comp.tobytes())
        if sheet_path is not None:
            sheet_frames.append(np.asarray(Image.fromarray(comp).resize((320, 180), Image.BILINEAR)))
        frame_idx += 1

    world.recorder = on_record
    try:
        # Record t=0 state explicitly.
        on_record(world)
        moves = getattr(plans, plan_name)(world)
        finished = False
        while not world.game.over and world.game.seconds < 360.0:
            if not finished:
                try:
                    next(moves)
                except StopIteration:
                    finished = True
            if finished and not world.game.over:
                world.active_action = "idle"
                cur = world.ctrl_cmd
                world.step_ctrl(cur[0], cur[1], cur[2], cur[3] + 0.115, cur[4], cur[5], cur[6])
        # Hold final frame for 1 s in video.
        if r_main is not None:
            main, head = render_pair(world)
            comp = _compose_frame(main, head, label, seed, world, 1, font_lg, font_sm)
            if ffmpeg_proc is not None and ffmpeg_proc.stdin is not None:
                for _ in range(fps):
                    ffmpeg_proc.stdin.write(comp.tobytes())
            if sheet_path is not None:
                sheet_frames.append(np.asarray(Image.fromarray(comp).resize((320, 180), Image.BILINEAR)))
        result = {
            "completed": world.game.completed,
            "timed_out": world.game.timed_out,
            "seconds": round(world.game.seconds, 3),
            "source_score": world.game.score,
            "benchmark_score": world.game.benchmark_score,
            "events": world.game.events,
            "records": len(records),
            "video_frames": frame_idx,
        }
    finally:
        if r_main is not None:
            r_main.close()
        if r_head is not None:
            r_head.close()
        world.close()
        if ffmpeg_proc is not None:
            if ffmpeg_proc.stdin is not None:
                ffmpeg_proc.stdin.close()
            ffmpeg_proc.wait()

    if record_path is not None:
        record_path.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(record_path, "wt", encoding="utf-8") as fh:
            for row in records:
                fh.write(json.dumps(row) + "\n")
    if sheet_path is not None:
        _save_contact_sheet(sheet_frames, sheet_path)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan")
    parser.add_argument("seed", type=int)
    parser.add_argument("--off", action="append", default=[])
    parser.add_argument("--record", type=Path)
    parser.add_argument("--video", type=Path)
    parser.add_argument("--sheet", type=Path)
    parser.add_argument("--label")
    parser.add_argument("--speed", type=int, default=3)
    args = parser.parse_args()

    out = capture(
        args.plan,
        args.seed,
        rules_off=tuple(args.off),
        record_path=args.record,
        video_path=args.video,
        sheet_path=args.sheet,
        plan_label=args.label,
        fast_speed=args.speed,
    )
    print(json.dumps({k: v for k, v in out.items() if k != "events"}, indent=2))
    print("last event:", out["events"][-1]["event"] if out["events"] else "none")


if __name__ == "__main__":
    main()
