from .house import *
from PIL import Image, ImageDraw, ImageFont
import sys, subprocess

trace = np.load("parallel.npz")
width = float(trace.get("width", DEFAULT_WIDTH))
m = assemble(True, width)
d = mj.MjData(m)
q, pos, quat, phases, counts, times = [
    trace[k] for k in ("q", "pos", "quat", "phase", "count", "time")
]
import json

finish = json.loads(Path("parallel.json").read_text())["seconds"]
W, H = 1152, 720
font = lambda s: ImageFont.truetype(
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
    if Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf").exists()
    else "DejaVuSans-Bold.ttf",
    s,
)
big, small = font(24), font(17)


def frame(k, cam):
    d.qpos[:] = q[k]
    d.mocap_pos[:] = pos[k]
    d.mocap_quat[:] = quat[k]
    mj.mj_fwdPosition(m, d)
    r.update_scene(d, camera=cam)
    return Image.fromarray(r.render())


with mj.Renderer(m, H, W) as r:
    if "test" in sys.argv:
        for name, cam, t in [
            ("start", "overview", 0),
            ("pair", "team", 6),
            ("garden", "yard", 6),
            ("portal", "portal", 15.25),
            ("feet", "feet", 98.68),
            ("inside", "overview", 105),
            ("made", "bed", finish),
            ("final", "overview", finish),
        ]:
            im = frame(int(t * 25), cam)
            im.save(name + ".png")

    else:
        short = "bed" in sys.argv
        start = np.where(phases == "APPROACH BED")[0][0]
        proc = subprocess.Popen(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                "1152x720",
                "-r",
                "25",
                "-i",
                "-",
                "-c:v",
                "libx264",
                "-crf",
                "17",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                "Bedding.mp4" if short else "Moving-Day-Flex.mp4",
            ],
            stdin=subprocess.PIPE,
        )
        for k in range(start if short else 0, len(times), 1 if short else 2):
            t = times[k]
            cam = "overview"
            if 3 < t < 6:
                cam = "team"
            if 11.7 < t < 17.7:
                cam = "portal"
            if 58.8 < t < 64:
                cam = "cross"
            if 96.9 < t < 100.3:
                cam = "feet"
            if 123 < t < 129:
                cam = "portal"
            if width != DEFAULT_WIDTH:
                cam = {"PIVOT": "overview", "TANDEM": "portal",
                       "STEP OVER": "cross"}.get(phases[k], "overview")
            if k >= start:
                cam = "linen" if short else "bed"
                if short and t > finish - 0.8:
                    cam = "top"

            im = frame(k, cam)
            if short:
                if k == start:
                    im.save("folded.png")
                if abs(t - finish + 4.43) < 0.021:
                    im.save("unfolding.png")
                if k == len(times) - 1:
                    im.save("finished.png")
            p = ImageDraw.Draw(im, "RGBA")
            p.rectangle((0, 0, W, 51), (12, 35, 44, 235))
            p.rectangle((0, H - 49, W, H), (12, 35, 44, 235))
            p.text((22, 11), "MOVING DAY   /   H1 + H1", font=big, fill="#ffdc94")
            p.text(
                (W - 20, 14),
                f"{counts[k]} / 5   TABLES      {min(t, finish):05.2f} s",
                font=small,
                fill="white",
                anchor="ra",
            )
            p.text(
                (24, H - 35),
                "01    COURTYARD                         02    LIVING ROOM                         03    BED",
                font=small,
                fill="#b0dfd2",
            )
            p.text((W - 22, H - 37), phases[k], font=big, fill="#ffdc94", anchor="ra")
            proc.stdin.write(im.tobytes())
            if cam == "feet" or (
                short and phases[k] in ("LIFT CORNERS", "UNFOLD", "LOWER")
            ):
                proc.stdin.write(im.tobytes())
        for _ in range(45):
            proc.stdin.write(im.tobytes())
        proc.stdin.close()
        assert proc.wait() == 0
