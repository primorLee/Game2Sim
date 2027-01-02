"""Renders 1280x720 inspection PNGs and PiP+HUD MP4 videos from `.npz` trial recordings.

Uses the exact same live MuJoCo renderer (`mujoco.Renderer`) that `ApothecaryAgentSession` uses
for the model's camera observations (`references/scene.md` & `references/report.md`).
"""

import argparse
import json
import subprocess
from pathlib import Path

import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from env.layout import WORKBENCH_Z, plan_layout
from env.scene_builder import MAP_M_PER_UNIT, build_mj_model


def _load_font(size):
    for candidate in (
        "/System/Library/Fonts/Supplemental/Menlo.ttc",
        "/System/Library/Fonts/Menlo.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if Path(candidate).is_file():
            try:
                return ImageFont.truetype(candidate, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def _apply_recorded_frame(model, data, rec, idx):
    data.qpos[:] = rec["qpos"][idx]
    data.qvel[:] = rec["qvel"][idx]
    data.ctrl[:] = rec["ctrl"][idx]
    mujoco.mj_forward(model, data)

    px, py = float(rec["potion_xy"][idx, 0]), float(rec["potion_xy"][idx, 1])
    health = float(rec["health"][idx])
    heat = float(rec["coal_heat"][idx])
    action = str(rec["action_name"][idx])
    score = float(rec["source_score"][idx])

    pin_gid = model.geom("chart_pin_flask").id
    if health <= 0.001:
        model.geom_rgba[pin_gid] = [0.88, 0.14, 0.12, 0.98]
    elif score > 0.0 and heat >= 0.99:
        model.geom_rgba[pin_gid] = [1.00, 0.84, 0.18, 1.00]
    else:
        hs = max(0.0, min(1.0, health))
        model.geom_rgba[pin_gid] = [1.0 - 0.8 * hs, 0.20 + 0.74 * hs, 0.78 * hs, 0.98]

    hl_id = model.light("hearth_ember_light").id
    boost = 1.0 + 0.85 * heat
    model.light_diffuse[hl_id] = [0.48 * boost, 0.22 * boost, 0.07 * boost]

    pour_mid = int(model.body_mocapid[model.body("water_pour_fx").id])
    if "pour_water" in action:
        spout_xyz = data.site("ewer_spout").xpos
        data.mocap_pos[pour_mid] = [spout_xyz[0], spout_xyz[1], spout_xyz[2]]
    else:
        data.mocap_pos[pour_mid] = [0.0, 0.0, -1.0]
    mujoco.mj_forward(model, data)


def _compose_hud_and_pip(
    main_rgb,
    pip_rgb,
    *,
    plan_label,
    seed,
    t_s,
    speed_factor,
    effect,
    potion_xy,
    health,
    coal_heat,
    source_score,
    benchmark_score,
    action_name,
    wrist_label,
    last_event="",
):
    frame = Image.fromarray(main_rgb).convert("RGBA")
    overlay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font_title = _load_font(20)
    font_body = _load_font(16)
    font_small = _load_font(14)

    # Top-left apothecary HUD panel (semi-transparent dark walnut card)
    draw.rounded_rectangle([20, 18, 520, 174], radius=10, fill=(24, 18, 14, 204), outline=(188, 148, 84, 230), width=2)
    draw.text(
        (34, 26),
        f"Potion Craft  |  Order: Tier III {effect}",
        fill=(248, 226, 176, 255),
        font=font_title,
    )
    draw.text(
        (34, 54),
        f"Plan: {plan_label}   Seed: {seed}   Speed: {speed_factor:g}x   t = {t_s:5.1f} s",
        fill=(232, 224, 210, 255),
        font=font_body,
    )
    draw.text(
        (34, 80),
        f"Game score: {source_score:g} gold   Benchmark: {benchmark_score:.0f}/100",
        fill=(146, 240, 194, 255),
        font=font_body,
    )
    draw.text(
        (34, 106),
        f"Map XY: ({potion_xy[0]:+4.2f}, {potion_xy[1]:+4.2f})   Action: {action_name}",
        fill=(214, 206, 192, 255),
        font=font_small,
    )

    # Visible bottle-health & coal-heat gauges (nothing invisible counts!)
    draw.text((34, 134), "Bottle health", fill=(224, 214, 198, 255), font=font_small)
    draw.rectangle([142, 136, 282, 152], fill=(58, 46, 42, 230), outline=(150, 128, 96, 220))
    hw = int(round(136 * max(0.0, min(1.0, health))))
    h_col = (68, 214, 152, 245) if health > 0.45 else (232, 74, 58, 245)
    if hw > 0:
        draw.rectangle([144, 138, 144 + hw, 150], fill=h_col)

    draw.text((298, 134), "Coal heat", fill=(224, 214, 198, 255), font=font_small)
    draw.rectangle([380, 136, 504, 152], fill=(58, 46, 42, 230), outline=(150, 128, 96, 220))
    cw = int(round(120 * max(0.0, min(1.0, coal_heat))))
    if cw > 0:
        draw.rectangle([382, 138, 382 + cw, 150], fill=(246, 146, 42, 245))

    if last_event:
        draw.rounded_rectangle([20, 666, 560, 702], radius=8, fill=(24, 18, 14, 196), outline=(188, 148, 84, 200), width=1)
        draw.text((32, 675), f"Last event: {last_event}", fill=(246, 222, 166, 255), font=font_small)

    # Bottom-right Picture-in-Picture (PiP) from the robot's onboard camera
    pip_w, pip_h = 352, 198
    px0, py0 = 1280 - pip_w - 22, 720 - pip_h - 20
    draw.rounded_rectangle(
        [px0 - 4, py0 - 26, px0 + pip_w + 4, py0 + pip_h + 4],
        radius=8,
        fill=(24, 18, 14, 218),
        outline=(188, 148, 84, 235),
        width=2,
    )
    draw.text((px0 + 6, py0 - 22), wrist_label, fill=(244, 224, 180, 255), font=font_small)

    out = Image.alpha_composite(frame, overlay).convert("RGB")
    pip_img = Image.fromarray(pip_rgb).resize((pip_w, pip_h), Image.Resampling.BILINEAR)
    out.paste(pip_img, (px0, py0))
    return np.asarray(out, dtype=np.uint8)


def render_inspection_pngs(recording_npz, out_dir):
    """Render the 4 required 1280x720 PNGs from one real played trial recording."""
    rec = np.load(recording_npz, allow_pickle=False)
    layout = json.loads(str(rec["layout_json"]))
    robot_kind = str(rec["robot_kind"])
    model, data = build_mj_model(layout)
    renderer = mujoco.Renderer(model, height=720, width=1280)
    wrist_cam = "robot_d405_rgb" if robot_kind == "stretch3" else "robot_wrist_cam"
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    actions = [str(a) for a in rec["action_name"]]
    pour_indices = [idx for idx, act in enumerate(actions) if "pour_water" in act]
    if pour_indices:
        work_idx = pour_indices[len(pour_indices) // 2]
    else:
        work_idx = len(actions) // 2
        for idx, act in enumerate(actions):
            if "grind_plunge" in act:
                work_idx = idx
                break
    grasp_idx = 0
    for idx, act in enumerate(actions):
        if act.startswith("grasp_"):
            grasp_idx = max(0, idx - 2)
            break

    try:
        # 1. Whole scene at t=0
        _apply_recorded_frame(model, data, rec, 0)
        renderer.update_scene(data, camera="whole_scene_cam")
        Image.fromarray(renderer.render()).save(out_dir / "whole_scene.png")

        # 2. Close-up of workbench objects & herbs at t=0
        renderer.update_scene(data, camera="closeup_cam")
        Image.fromarray(renderer.render()).save(out_dir / "closeup_objects.png")

        # 3. Robot at work during active manipulation (pouring/grinding)
        _apply_recorded_frame(model, data, rec, work_idx)
        renderer.update_scene(data, camera="player_cam")
        Image.fromarray(renderer.render()).save(out_dir / "robot_at_work.png")

        # 4. What the model sees through the robot's onboard wrist camera right before grasping
        _apply_recorded_frame(model, data, rec, grasp_idx)
        renderer.update_scene(data, camera=wrist_cam)
        Image.fromarray(renderer.render()).save(out_dir / "model_camera_view.png")
    finally:
        renderer.close()


def render_video_mp4(recording_npz, out_mp4, plan_label, speed_factor=2.0, fps=20):
    """Render a 1280x720 MP4 video with player_cam main view, wrist_cam PiP, and live HUD."""
    import imageio_ffmpeg

    rec = np.load(recording_npz, allow_pickle=False)
    layout = json.loads(str(rec["layout_json"]))
    events = json.loads(str(rec["events_json"]))
    robot_kind = str(rec["robot_kind"])
    seed = int(rec["seed"])

    model, data = build_mj_model(layout)
    renderer = mujoco.Renderer(model, height=720, width=1280)
    wrist_cam = "robot_d405_rgb" if robot_kind == "stretch3" else "robot_wrist_cam"
    wrist_title = {
        "panda": "Panda Wrist Camera",
        "xarm7": "xArm7 Wrist Camera",
        "stretch3": "Stretch 3 D405 Gripper Camera",
    }.get(robot_kind, "Robot Wrist Camera")

    times = rec["t"]
    total_sim_s = float(times[-1])
    dt_video = float(speed_factor) / float(fps)
    sample_ts = np.arange(0.0, total_sim_s + 1e-6, dt_video)
    if sample_ts[-1] < total_sim_s:
        sample_ts = np.append(sample_ts, total_sim_s)
    # Hold final outcome frame for 1.2 s of video so viewer clearly reads the final score & event
    hold_frames = int(round(1.2 * fps))

    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg_exe,
        "-y",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-s",
        "1280x720",
        "-pix_fmt",
        "rgb24",
        "-r",
        str(fps),
        "-i",
        "-",
        "-an",
        "-vcodec",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "20",
        "-preset",
        "fast",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    last_composed = None
    try:
        for t_query in sample_ts:
            idx = int(np.searchsorted(times, t_query, side="right") - 1)
            idx = max(0, min(len(times) - 1, idx))
            _apply_recorded_frame(model, data, rec, idx)
            renderer.update_scene(data, camera="player_cam")
            main_rgb = renderer.render().copy()
            renderer.update_scene(data, camera=wrist_cam)
            pip_rgb = renderer.render().copy()

            t_now = float(times[idx])
            past_evs = [e["event"] for e in events if float(e["t"]) <= t_now + 1e-3]
            last_ev = past_evs[-1] if past_evs else "started"

            composed = _compose_hud_and_pip(
                main_rgb,
                pip_rgb,
                plan_label=plan_label,
                seed=seed,
                t_s=t_now,
                speed_factor=speed_factor,
                effect=layout["effect"],
                potion_xy=rec["potion_xy"][idx],
                health=float(rec["health"][idx]),
                coal_heat=float(rec["coal_heat"][idx]),
                source_score=float(rec["source_score"][idx]),
                benchmark_score=float(rec["benchmark_score"][idx]),
                action_name=str(rec["action_name"][idx]),
                wrist_label=wrist_title,
                last_event=last_ev,
            )
            proc.stdin.write(composed.tobytes())
            last_composed = composed

        if last_composed is not None:
            for _ in range(hold_frames):
                proc.stdin.write(last_composed.tobytes())
        proc.stdin.close()
        stderr_bytes = proc.stderr.read()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"ffmpeg exited with {ret}: {stderr_bytes.decode('utf-8', 'replace')}")
    finally:
        renderer.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path, help="Path to a recorded .npz trial")
    parser.add_argument("--png-dir", type=Path, help="Output folder for the 4 inspection PNGs")
    parser.add_argument("--mp4", type=Path, help="Output path for the 1280x720 MP4 video")
    parser.add_argument("--plan-label", default="win", help="Plan name shown on the HUD")
    parser.add_argument("--speed", type=float, default=2.0, help="Playback speed factor written on screen")
    args = parser.parse_args()

    if args.png_dir:
        render_inspection_pngs(args.recording, args.png_dir)
    if args.mp4:
        render_video_mp4(args.recording, args.mp4, plan_label=args.plan_label, speed_factor=args.speed)


if __name__ == "__main__":
    main()
