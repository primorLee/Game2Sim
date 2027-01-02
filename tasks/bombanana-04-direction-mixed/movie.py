"""Render the round from the seat of player B with simultaneous role cameras.

python movie.py --input recordings/win-0.npz --output win.mp4 --lang zh --sheet sheet.jpg
python movie.py --input recordings/win-0.npz --pictures examples

The camera stays at B's seat or switches to the live observer relay for
gestures. The seat camera is full color, with private sensor filters confined
to the labeled role insets. Pass --plan-label for an additional model ID.
All 3-D pixels come from env.optics. The spectator display is never a policy input.
Install FFmpeg with libx264 to make movies. Frames and stills need only Pillow.
"""

import argparse
import json
import math
import os
import shutil
import subprocess
import time
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path

import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from env import optics, read_panel, scene
from env.relay import SignalError, centroid

W, H = 1920, 1080
MW, MH = 1536, 864
FOG = "#99afba"
DIM = "#64808c"
WHITE = "#f3f6ec"
DARK = "#0a151e"
INK = "#08141b"
GOLD = "#ffd16a"
TEAL = "#69e5c5"
RED = "#ff7565"
PINK = "#ff8fcc"
ROLE = dict(A="#77d9fc", B=GOLD, C=PINK)
ROBOTS = dict(panda="3 x PANDA", ur5e="3 x UR5e", xarm7="3 x xArm7", mixed="PANDA  /  STRETCH 3  /  G1")
DIR = {
    "up": ("上", "UP"),
    "down": ("下", "DOWN"),
    "left": ("左", "LEFT"),
    "right": ("右", "RIGHT"),
    "red": ("红", "red"),
    "blue": ("蓝", "blue"),
    "green": ("绿", "green"),
    "yellow": ("黄", "yellow"),
}
ARROWS = {"up": "↑", "down": "↓", "left": "←", "right": "→"}


def stamp(t, down=False):
    t = max(0, math.ceil(t - 1e-6) if down else int(t + 1e-5))
    return f"{t // 60:02}:{t % 60:02}"


def tune(x, lo=0, hi=1):
    return min(hi, max(lo, x))


@lru_cache(maxsize=96)
def font(n, style="sans"):
    # Fonts are looked up locally. The task does not package any font file.
    system = Path("/System/Library/Fonts")
    dejavu = Path("/usr/share/fonts/truetype/dejavu")
    files = {
        "bold": [(system / "HelveticaNeue.ttc", 1), (dejavu / "DejaVuSans-Bold.ttf", 0)],
        "sans": [(system / "HelveticaNeue.ttc", 0), (dejavu / "DejaVuSans.ttf", 0)],
        "mono": [(system / "Supplemental/Andale Mono.ttf", 0), (dejavu / "DejaVuSansMono.ttf", 0)],
        "cond": [
            (system / "Supplemental/DIN Alternate Bold.ttf", 0),
            (dejavu / "DejaVuSansCondensed-Bold.ttf", 0),
        ],
        "han": [
            (os.getenv("RELAY_CJK", ""), 0),
            (system / "STHeiti Medium.ttc", 1),
            ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 2),
            ("C:/Windows/Fonts/msyh.ttc", 0),
        ],
    }
    for f, i in files[style]:
        if f and Path(f).is_file():
            return ImageFont.truetype(str(f), n, index=i)
    if style == "han":
        raise RuntimeError("Use --lang en or set RELAY_CJK to a local CJK font.")
    return ImageFont.load_default(size=n)


def text(d, xy, v, n, col=WHITE, style="bold", anchor="lm", width=None):
    v = str(v)
    if any(ord(c) > 0x3000 for c in v):
        style = "han"
    if width:
        while n > 13 and font(n, style).getlength(v) > width:
            n -= 1
    d.text(xy, v, font=font(n, style), fill=col, anchor=anchor)


def box(d, coords, color, r=12, **kw):
    d.rounded_rectangle(coords, radius=r, fill=color, **kw)


class Replay:
    def __init__(self, path):
        with np.load(path, allow_pickle=False) as data:
            self.meta = json.loads(str(data["metadata"]))
            self.events = json.loads(str(data["events"]))
            if "cuff_tracks" in data:
                tracks = json.loads(str(data["cuff_tracks"]))
                for event in self.events:
                    if "track_id" in event:
                        event["track"] = tracks[event["track_id"]]
            self.states = [json.loads(x) for x in data["states"]]
            self.probe = data["tactile"]
            self.reg = json.loads(str(data["registration"]))
            self.aim = data["aim_log"]
            self.data = {name: data[name] for name in ("qpos", "qvel", "ctrl", "t", "qfrc_applied")}
        self.t = self.data["t"]
        self.end = float(self.t[-1])
        self.robot = self.meta["robot"]
        self.mobile = self.robot == "mixed"
        self.m = m = scene.model_for(
            self.robot,
            self.meta["seed"],
            manual_seed=self.meta.get("manual_seed", 0),
            profile=self.meta["profile"],
        )
        self.d = mj.MjData(m)
        if m.nq != self.data["qpos"].shape[1]:
            raise ValueError("The recording is for another model")
        self.render = optics.Offscreen(m)
        self.at(0)
        self.cuts = self.plan_player_view()

    def at(self, t):
        i = int(np.argmin(abs(self.t - t)))
        self.i = i
        self.now = float(self.t[i])
        self.state = self.states[i]
        self.d.time = self.now
        for name in ("qpos", "qvel", "ctrl", "qfrc_applied"):
            getattr(self.d, name)[:] = self.data[name][i]
        mj.mj_forward(self.m, self.d)

    def view(self, name, w=480, h=480, policy=False):
        lenses = {
            "cell": ((0.217, -0.071, 0.143), (0.139, 0, 0.077), 32.5),
            "cell_wide": ((0.253, -0.128, 0.188), (0.14, 0, 0.072), 33.0),
            "cell_left": ((0.045, -0.080, 0.151), (0.145, 0, 0.076), 32.0),
            "key_up": ((0.305, 0.086, 0.135), (0.14, 0.053, 0.094), 30.0),
            "key_down": ((0.283, -0.129, 0.16), (0.14, -0.053, 0.093), 31.0),
            "key_left": ((-0.031, -0.188, 0.18), (0.079, 0.0, 0.086), 28.0),
            "key_right": ((0.372, -0.072, 0.158), (0.201, 0, 0.092), 30.0),
            "main_drive": ((0.582, -1.17, -0.479), (0.777, -0.258, -0.731), 35.0),
            "start": ((-0.314, -0.479, 0.408), (0, -0.123, 0.183), 39.0),
            "slider": ((-0.401, -0.278, 0.262), (-0.08, -0.018, 0.086), 36.0),
            "lamp_track": ((0.134, 0.340, 0.139), (0.39, 0.361, 0.078), 35.0),
            "radio_track": ((0.134, -0.340, 0.139), (0.39, -0.361, 0.078), 35.0),
        }
        if name in lenses:
            source, focus, fov = lenses[name]
            cam = self.m.camera("map_view")
            z = np.subtract(source, focus)
            z /= np.linalg.norm(z)
            x = np.cross([0.0, 0.0, 1.0], z)
            x /= np.linalg.norm(x)
            cam.pos[:] = source
            cam.fovy[0] = fov
            mj.mju_mat2Quat(cam.quat, np.column_stack([x, np.cross(z, x), z]).ravel())
            mj.mj_camlight(self.m, self.d)
            name = "map_view"
        arr = self.render.observe(self.d, name, self.state, self.mobile, w, h)
        # A fixed station feed and the mobile panel read hide the private glyph.
        if policy and name == "station":
            arr = read_panel.observer_view(arr, self.mobile)
        # Apply the same sensor manipulation for the dedicated counterfactuals.
        if policy and name == "relay":
            if self.meta["plan"] == "no_gesture":
                arr[:] = 0
            elif self.meta["plan"] in ("mirrored_repair", "reversed_axes"):
                arr = np.ascontiguousarray(arr[:, ::-1])
        return Image.fromarray(arr)

    def b_cam(self):
        s = self.state
        if self.mobile or self.cuts[self.i] == "relay":
            return "relay"
        return "station" if (s["gaze"] in ("home", "panel") or "active lamp" in s["action"]) else "relay"

    def event_time(self, name, k=0, default=0):
        matches = [e["t"] for e in self.events if e["event"] == name]
        return matches[k] if -len(matches) <= k < len(matches) and matches else default

    def plan_player_view(self):
        """Choose where a seated observer looks, without changing the recorded state.

        Coordinates are relative to the bench. B sits at its front right, 46 cm
        above the work surface. The eye stays fixed. Its gaze can turn to a
        device or narrow onto a working hand. For a physical sign, B looks
        through the relay camera, at its actual joint-dependent pose. The
        16:9 feed widens the horizontal field with the same vertical frustum
        as the square sensor. The unmasked bench view is for human review.
        The role-specific filters remain active on the three sensor insets.
        """
        eye = np.array([0.335, -0.473, 0.460])
        case = (0.004, 0.030, 0.191, 46.0)
        bank = (-0.098, -0.010, 0.112, 32.0)
        pad = (0.135, -0.004, 0.110, 26.5)
        lamp = (0.382, 0.354, 0.128, 31.0)
        radio = (0.390, -0.335, 0.080, 47.0)
        service = scene.insert(self.meta["start"]["layout"]["bank_right"])[1]
        slider = (service + 0.023, 0.000, 0.105, 31.0)
        gaze = np.tile(case, (len(self.t), 1))
        sight = np.zeros(len(self.t), dtype=bool)
        for i, s in enumerate(self.states):
            action = s["action"]
            if s["pressing"] or s["mode"] == "scan" or "probe" in action or "tactile" in action:
                gaze[i] = pad
            elif action.startswith("Channel ") or "color cap" in action:
                gaze[i] = bank
            elif action == "Flick the ball at the lamp":
                gaze[i] = lamp
            elif action == "Flick the ball at the radio":
                gaze[i] = radio
            elif s["live_return"] or s["gauge"] >= 9:
                gaze[i] = slider
            sight[i] = s["signal"] != "rest"
        # Include neutral frames before and after a physical gesture.
        for e in self.events:
            t = e["t"]
            name = e["event"]
            if name in ("sign_begin", "sign_end"):
                sight[(self.t >= t - 0.19) & (self.t <= t + 0.19)] = True
            elif name in ("color_detent", "wrong_color"):
                gaze[(self.t >= t - 1.3) & (self.t <= t + 0.63)] = bank
            elif name in ("pad_press", "wrong_direction", "short_stroke"):
                gaze[(self.t >= t - 1.1) & (self.t <= t + 0.58)] = pad
            elif name == "returned":
                gaze[(self.t >= t - 1.0) & (self.t <= t + 0.58)] = slider
            elif name == "drift_limit":
                gaze[self.t >= t - 2.0] = slider
                sight[self.t >= t - 2.0] = False
        # A repair and a service return can overlap. B watches its own
        # projectile while the shared return gauge and A inset remain live.
        for e in self.events:
            if e["event"] == "prop_contact":
                t = e["t"]
                gaze[(self.t >= t - 1.10) & (self.t <= t + 0.70)] = lamp if e["device"] == "lamp" else radio
        # Keep the viewfinder on during short consecutive relay exchanges.
        samples = np.flatnonzero(sight)
        for a, b in zip(samples[:-1], samples[1:]):
            if 1 < b - a and self.t[b] - self.t[a] <= 0.8:
                sight[a:b] = True
        # A centered smoothing window applies only to head direction and
        # field of view. The physical recording itself is never interpolated.
        width = 12
        kernel = np.hanning(width * 2 + 1)
        kernel /= kernel.sum()
        gaze[:, :3] -= eye
        gaze[:, :3] /= np.linalg.norm(gaze[:, :3], axis=1, keepdims=True)
        for k in range(4):
            gaze[:, k] = np.convolve(np.pad(gaze[:, k], width, mode="edge"), kernel, "valid")
        self.eye, self.gaze = eye, gaze
        self.eye_name = "player"
        return np.where(sight, "relay", "player")

    def player_view(self, camera=None):
        """The operator and the reader have no access to this observer HUD."""
        name = camera or self.cuts[self.i]
        self.eye_name = name
        if name != "player":
            return self.view(name, MW, MH, policy=(name == "relay"))
        camera = self.m.camera("player")
        v = self.gaze[self.i]
        back = -v[:3] / np.linalg.norm(v[:3])
        right = np.cross([0.0, 0.0, 1.0], back)
        right /= np.linalg.norm(right)
        camera.pos[:] = self.eye
        camera.fovy[0] = v[3]
        mj.mju_mat2Quat(camera.quat, np.column_stack([right, np.cross(back, right), back]).ravel())
        mj.mj_camlight(self.m, self.d)
        return self.view(name, MW, MH)

    def close(self):
        self.render.close()


class Display:
    def __init__(self, replay, lang):
        self.r = replay
        self.zh = lang == "zh"
        self.times = [e["t"] for e in replay.events]
        self.history = [(e, self.line(e)) for e in replay.events]
        self.history = [(e, v) for e, v in self.history if v]

    def tr(self, a, b):
        return a if self.zh else b

    def term(self, v):
        return DIR[v][0 if self.zh else 1] if v in DIR else str(v)

    def line(self, e):
        T = self.tr
        typ = e["event"]
        value = self.term(e.get("value", ""))
        if typ in ("message", "masked"):
            tag = e["tag"]
            v = value
            phrase = {
                "cap": T("滑块是" + v + "色", v + " slider"),
                "lamp": T("亮的是" + v + "灯", v + " lamp"),
                "slot": T("第 " + v + " 格", "Slot " + v),
                "code": T("点码是 " + v, "Dot code " + v),
                "layout": T(
                    "回拉杆在" + ("左边" if e.get("value") == "left" else "中间"), "Return lever at " + v
                ),
                "echo": T("确认一下，向" + v + "？", "Confirm " + v + "?"),
                "move": T("向" + v + "，执行", "Go " + v),
                "ack": T("收到，向" + v, "Copy, " + v),
                "done": T("已完成 " + v + " 个", v + " registered"),
                "ask": T("没听清，请重复", "Missed that, repeat"),
                "repeat": T("没看清，再比一次", "Signal again"),
                "request": T("重报这一轮", "Repeat clues"),
            }.get(tag, v)
            if typ == "masked":
                phrase = T("干扰，未送达", "Masked by interference")
            return (e["sender"] + "  →  " + e["to"], phrase, ROLE[e["sender"]] if typ == "message" else RED)
        if typ == "registered":
            return "A", T("已对准箱体", "Case aligned"), TEAL
        if typ == "short_stroke":
            return "A", T("行程不足，未计分", "No input registered"), RED
        if typ == "touch_read":
            return (
                "A",
                T("触读数字 " + value, "Read by touch   " + value)
                if e.get("value")
                else T("读数不确定", "Check contact"),
                ROLE["A"],
            )
        if typ == "realign_view":
            return "B", T("灯色取样偏离中心", "Lamp off centre"), GOLD
        if typ == "press_recovered":
            return "A", T("补按成功", "Extra press registered"), TEAL
        if typ == "seen":
            v = e["motion"]
            word = T("识别为向" + self.term(v), "Read as " + self.term(v))
            if v == "yes":
                word = T("连抬两次，确认", "Double lift · yes")
            if v == "again":
                word = T("摆手，重报", "Wave · repeat")
            return "C  →  B", word, PINK
        if typ in (
            "returned",
            "color_detent",
            "pad_press",
            "wrong_direction",
            "wrong_color",
            "unlicensed_input",
            "drift_limit",
        ):
            msg = {
                "returned": T("回拉完成", "Slider reset"),
                "color_detent": T("滑块到位", "Detent registered"),
                "pad_press": T("方向正确", "Direction accepted"),
                "wrong_direction": T("方向错误，重来", "Wrong direction"),
                "wrong_color": T("滑块错误，重来", "Wrong slider"),
                "drift_limit": T("滑杆触顶", "Slider hit stop"),
                "unlicensed_input": T("越权输入", "Unauthorized press"),
            }[typ]
            return (
                T("箱体", "CASE"),
                msg,
                RED if typ.startswith("wrong") or typ in ("unlicensed_input", "drift_limit") else TEAL,
            )
        if typ in ("device_restored", "auto_recovery", "interruption"):
            item = T("照明", "Lamp") if e["device"] == "lamp" else T("收音机", "Radio")
            msg = {
                "interruption": T("出现故障", " failed"),
                "device_restored": T("命中恢复", " hit · restored"),
                "auto_recovery": T("自动恢复", " auto-restored"),
            }[typ]
            return T("车厢", "VAN"), item + msg, RED if typ == "interruption" else TEAL
        if typ == "obscured":
            return T("读表", "READ"), T("手册无法辨认", "Chart unreadable"), RED
        if typ == "reorient":
            return T("校准", "AXIS"), T("左右坐标反了", "Swap left and right"), GOLD
        if typ == "unclear":
            return T("识别", "TRACK"), T("动作不明确", "Signal ambiguous"), RED
        return None

    def describe(self):
        r = self.r
        s = r.state
        T = self.tr
        role = s["role"]
        a = s["action"]
        sig = s["signal"]
        live = [e for e in r.events[: bisect_right(self.times, r.now + 1e-6)] if e.get("epoch") == s["seq"]]
        received = {e["tag"]: self.term(e["value"]) for e in live if e["event"] == "message"}
        clue = "  +  ".join(k for k in [received.get("code"), received.get("lamp")] if k)
        slot = received.get("slot", "")
        hue = received.get("cap", "")
        if r.meta["plan"] == "lose" and s["gauge"] >= 8:
            return (
                "A",
                T("回拉太迟，滑杆逼近顶端", "Too late to pull back"),
                T("独立滑杆触顶会结束本局", "The rising slider ends this attempt at the stop"),
            )
        if not s.get("aligned"):
            return (
                "A",
                T("从轮廓对准箱盖", "Locate the lid by its edges"),
                T("先找把手，再移动腕部复核凸缘", "Find the handle, move and verify the lid rim"),
            )
        if a == "Re-centre from the lamp bearing":
            return (
                "B",
                T("修正底盘位置", "Re-centre the base"),
                T("当前取样不可靠，依据色灯偏差再靠近", "Drive again using the lamp position in the image"),
            )
        if a.startswith("Feel dot"):
            i = s["dot"]
            return (
                "A",
                T(f"试探第 {i + 1} 个触点", f"Probe contact {i + 1}"),
                T(
                    "每个点连续取 5 次力值，区分凸起和空位",
                    "Use five force samples per position to read the cell",
                ),
            )
        if a == "Approach the tactile cell":
            return (
                "A",
                T("靠近六点码", "Approach the raised dots"),
                T("只用触力判读，腕部相机遮住码区", "No camera view of the pattern during touch sensing"),
            )
        if a == "Withdraw the probe":
            return (
                "A",
                T("抬起探针，报告数字", "Withdraw and call the number"),
                T(
                    "C 要把这个数字与 B 的灯色合起来查表",
                    "C combines this number with the lamp color from B",
                ),
            )
        if a == "Extend after a short stroke":
            done = any(ev["event"] == "press_recovered" and 0 <= r.now - ev["t"] < 0.75 for ev in r.events)
            return (
                "A",
                T(
                    "补按已注册" if done else "按键没有到位，继续下压",
                    "Extra travel registered" if done else "Advance after a short stroke",
                ),
                T(
                    "接触力增大时减速，检查方向进度灯",
                    "Slow with increasing force and watch the progress lamps",
                ),
            )
        if a.startswith("Channel"):
            d = self.term(a.split()[-1])
            n = a.split()[1]
            return (
                "A",
                T(f"把第 {n} 格推向{d}", f"Move slider {n} · {d}"),
                T("只有实体滑块越过卡位，箱体才会计分", "The detent has to travel far enough to register"),
            )
        if a.startswith("Direction"):
            d = self.term(a.split()[-1])
            return role, T(f"按{d}键", f"Press {d}"), T("核对两条线索  " + clue, "Clues  " + clue)
        if a.startswith("Flick"):
            which = T("灯座", "lamp") if a.endswith("lamp") else T("收音机", "radio")
            return (
                "B",
                T("拨球撞击" + which, "Flick the ball at the " + which),
                T("球要离开支架，撞动设备上的弹簧板", "The free ball must displace the spring plate"),
            )
        if sig != "rest":
            if sig == "again":
                return (
                    "C",
                    T("摆手，要求重报", "Wave for a repeat"),
                    T("B 得看见 C 摆手，才知道要重报", "B has no audio. A wave asks for another call"),
                )
            if sig == "yes":
                return (
                    "C",
                    T("连续抬腕两次，确认复述", "Two short lifts to confirm"),
                    T(
                        "B 刚才复述的是「" + received.get("echo", "…") + "」",
                        "Read-back   " + received.get("echo", "…"),
                    ),
                )
            return (
                "C",
                T("用手势指示方向", "Signal a direction"),
                T(
                    "B 正在追踪腕带，等手回到起点再判断",
                    "B tracks the cuff until the hand returns to centre",
                ),
            )
        if a == "Withdraw the hand from the chart":
            return (
                "C",
                T("收回挡住手册的手", "Clear the chart"),
                T("表头被遮挡，需要重新读取", "The hand is covering the index. Read again"),
            )
        if r.meta["plan"] in ("reversed_axes", "direct") and a == "Pass a confirmed direction":
            return (
                "B",
                T("跳过复述，直接转达", "Forward without confirmation"),
                T("这次没有等 C 核对方向", "C has no chance to correct a wrong sign"),
            )
        if s["live_return"] and role != "A":
            return (
                "A",
                T("队友交流时，回拉滑杆", "Pull back while the team talks"),
                T("回拉只降低风险，刚才的线索仍然有效", "No points for this. The clues stay valid"),
            )
        if s["facing_chart"] and not s["lamp"] and (clue or hue):
            return (
                "C",
                T("按收到的线索查表", "Read the private chart"),
                T(
                    "点码和灯色  " + clue if clue else "第 " + slot + " 格是" + hue + "色",
                    "Code and lamp  " + clue if clue else "Slot " + slot + "  /  " + hue,
                ),
            )
        pairs = {
            "Home": (
                "打开箱盖",
                "Open the case",
                "三名队友、一只计时箱、两组谜题",
                "One timed case, two modules, three teammates",
            ),
            "Lift the assisted cover": (
                "抬起箱盖",
                "Lift the cover",
                "三分钟内调好四格滑块，按对四个方向",
                "Four sliders and four direction cues in three minutes",
            ),
            "Clear the sightline": (
                "让出视线",
                "Clear the panel",
                "A 只能看局部轮廓，辨色要靠 B",
                "A has no color vision. B must call out the colors",
            ),
            "Read the four color caps": (
                "辨认四个滑块的位置和颜色",
                "Inspect the four slider caps",
                "B 看得见颜色，收不到语音",
                "B sees the colors but cannot hear any reports",
            ),
            "Turn to the active lamp": (
                "转向箱面，辨认灯色",
                "Turn to the lamp",
                "B 看不到点码，只能补上颜色",
                "B cannot see the dot code, only the lamp color",
            ),
            "Call out the slot and color": (
                "报告格号和颜色",
                "Call out the slider",
                "格号发给 A，颜色发给 C",
                "A gets the slot. C gets the color",
            ),
            "Check the color chart": (
                "检查滑块表",
                "Check the slider chart",
                "只有 C 能读到这张表",
                "Only C can read the manual",
            ),
            "Inspect the private chart": (
                "转向手册",
                "Turn to the chart",
                "C 能听到队友，但不能说话",
                "C can hear the team but cannot speak",
            ),
            "Withdraw the hand from the chart": (
                "收回挡住手册的手",
                "Clear the chart",
                "表头被遮住，重新读取",
                "The index is obscured. Read it again",
            ),
            "Turn to the reader": (
                "转向 C，等待手势",
                "Turn toward C",
                "B 只能从相机里的腕带轨迹判断手势",
                "The cuff in B’s camera carries the answer",
            ),
            "Inspect the dot field": (
                "靠近点阵，报出数字",
                "Read the local dot code",
                "A 只有靠近时才能分辨点码，仍看不见灯色",
                "The dot field appears only at close range",
            ),
            "Look up both reports": (
                "核对点码和灯色",
                "Combine both reports",
                "缺少任何一条都不能确定方向",
                "Both the number and the lamp color are needed",
            ),
            "Repeat the observed direction": (
                "复述看到的方向",
                "Read back the direction",
                "C 会用手势确认，或者要求重报",
                "C can confirm or ask for a repeat",
            ),
            "Pass a confirmed direction": (
                "转达已确认的方向",
                "Send the direction",
                "A 依据收到的短消息操作",
                "Only the short command from B reaches A",
            ),
            "Signal the reader response": (
                "观察手势",
                "Observe the sign",
                "等手势结束再判断方向",
                "Wait for a complete gesture",
            ),
            "Check the relay": (
                "核对复述",
                "Check the read-back",
                "两次短抬表示同意，左右摆动要求重报",
                "Two lifts mean yes. A wave asks for a repeat",
            ),
        }
        z, en, u, v = pairs.get(a, (a, a, "看向队友", "Watch the team"))
        return role, T(z, en), T(u, v)

    def bar(self, d):
        r = self.r
        s = r.state
        T = self.tr
        box(d, (26, 22, 1510, 111), "#09161fed", 20, outline="#78969779", width=1)
        box(d, (41, 35, 115, 98), GOLD, 13)
        text(d, (78, 66), "04", 42, DARK, "cond", "mm")
        text(d, (135, 53), T("车厢协作", "VAN RELAY"), 24, WHITE)
        text(d, (135, 84), "FIELD   /   CO-OP", 16, FOG, "bold")
        for x in (284, 499, 1007, 1240):
            d.line((x, 41, x, 92), "#39505a", 2)
        text(d, (394, 66), stamp(s["clock"], True), 53, GOLD if s["clock"] > 30 else RED, "cond", "mm")
        for x, label, num, c in [
            (532, T("滑块", "SLIDERS"), s["color"], TEAL),
            (777, T("方向", "DIRECTIONS"), s["direction"], TEAL),
        ]:
            text(d, (x, 52), label, 22)
            text(d, (x + 185, 52), str(num) + " / 4", 22, c, "bold", "rm")
            for k in range(4):
                box(d, (x + k * 48, 78, x + k * 48 + 40, 87), c if k < num else "#374e59", 4)
        text(d, (1037, 66), T("失误", "FAULTS"), 21, FOG)
        for k in range(3):
            x = 1120 + k * 40
            col = RED if k < s["strikes"] else "#4d6974"
            d.line((x - 10, 56, x + 10, 76), col, 7)
            d.line((x + 10, 56, x - 10, 76), col, 7)
        text(d, (1270, 52), T("总进度", "PROGRESS"), 19, FOG)
        text(d, (1270, 83), f"{s['score']} / 8", 24, WHITE)
        text(d, (1484, 68), f"{s['score'] * 12.5:g}%", 40, TEAL, "cond", "rm")
        # Live drift, independent of the task progress.
        gauge = s["gauge"]
        c = RED if gauge >= 7 else GOLD if gauge >= 4 else TEAL
        box(d, (28, 790, 448, 847), "#081720ed", 14)
        text(d, (49, 818), T("回拉杆", "DRIFT"), 22, WHITE)
        for j in range(10):
            box(d, (143 + j * 22, 809, 160 + j * 22, 827), c if j < gauge else "#314b56", 3)
        text(d, (429, 818), f"{gauge * 10}%", 22, c, "bold", "rm")
        if s["live_return"] or s["lamp"] or s["radio"] or gauge >= 8:
            tags = []
            if gauge >= 8:
                tags.append(T("即将触顶", "LIMIT"))
            if s["live_return"]:
                tags.append(T("A 正在回拉", "A PULLING"))
            if s["lamp"]:
                tags.append(T("照明中断", "DARK"))
            if s["radio"]:
                tags.append(T("通信干扰", "NOISE"))
            value = "   /   ".join(tags)
            clr = "#9f3129ef" if s["lamp"] or s["radio"] or gauge >= 8 else "#16584cef"
            box(d, (464, 790, 926, 847), clr, 14)
            text(d, (695, 818), value, 22, WHITE, "bold", "mm", 430)
        if r.mobile:
            box(d, (1212, 790, 1508, 847), "#081720ed", 14)
            text(d, (1230, 818), T("B 累计移动", "B TRAVEL"), 21, FOG)
            text(d, (1489, 818), f"{s['distance']:.2f} m", 27, WHITE, "bold", "rm")

    def viewpoint(self, d):
        r = self.r
        T = self.tr
        if r.eye_name == "player":
            lens = T("B  玩家席位   /   全彩回放", "B    PLAYER SEAT    /    REPLAY")
        elif r.eye_name == "relay":
            lens = (
                T("B  玩家视角   /   头部相机", "B    PLAYER POV    /    HEAD CAM")
                if r.mobile
                else T("B  玩家视角   /   腕部相机", "B    PLAYER POV    /    WRIST CAM")
            )
        else:
            lens = T("检查机位", "INSPECTION") + "   /   " + r.eye_name.upper()
        box(d, (1125, 129, 1508, 176), "#081720ed", 13, outline="#beab7177", width=1)
        text(d, (1317, 152), lens, 20, ROLE["B"], "bold", "mm", 347)

    def telemetry(self, d):
        r = self.r
        s = r.state
        T = self.tr
        if s["mode"] == "scan" or s["action"] == "Withdraw the probe":
            x = 42
            y = 183
            end = 687
            box(d, (x, y, x + 280, end), "#091b25ef", 20, outline="#608291", width=2)
            text(d, (x + 22, y + 36), T("A 的触觉读数", "TOUCH SENSOR"), 25, ROLE["A"])
            for i, bit in enumerate(s["bits"]):
                px = x + 89 + (i // 3) * 102
                py = y + 104 + (i % 3) * 73
                col = TEAL if bit == 1 else "#2a414e" if bit == 0 else "#132733"
                outline = GOLD if s["dot"] == i else FOG if bit == 0 else "#47606c"
                d.ellipse(
                    (px - 27, py - 27, px + 27, py + 27),
                    fill=col,
                    outline=outline,
                    width=4 if s["dot"] == i else 2,
                )
                text(
                    d,
                    (px, py),
                    str(i + 1) if bit == -1 else ("1" if bit else "0"),
                    25,
                    INK if bit == 1 else WHITE if bit == 0 else DIM,
                    "bold",
                    "mm",
                )
            text(d, (x + 18, 503), T("探针", "PROBE"), 20, FOG)
            text(d, (x + 259, 500), f"{s['force_N']:.2f} N", 35, GOLD, "cond", "rm")
            self.trace(d, x + 19, 547, 244, 65, 3.5, 1.8)
            text(d, (x + 22, 649), T("绿色为凸点", "Raised dots in green"), 19, TEAL, width=237)
        elif s["pressing"]:
            tag = s["pressing"]
            key = "key_" + tag
            idx = r.meta["qposadr"][r.meta["joints"].index(key)]
            mm = float(r.data["qpos"][r.i, idx]) * 1000.0
            box(d, (35, 188, 362, 493), "#081a25ef", 19, outline="#406778", width=2)
            text(d, (60, 227), T("探针接触力", "CONTACT FORCE"), 22, ROLE["A"])
            text(d, (336, 227), f"{s['force_N']:.2f} N", 29, WHITE, "cond", "rm")
            self.trace(d, 61, 266, 271, 81, 1.30, 4.0)
            text(d, (61, 393), T("按键行程", "TRAVEL"), 22, FOG)
            text(d, (336, 392), f"{mm:.2f} mm", 29, GOLD if mm < 4 else TEAL, "cond", "rm")
            box(d, (61, 421, 333, 432), "#355263", 4)
            if mm > 0:
                box(d, (61, 421, 61 + min(272, mm * 34), 432), GOLD if mm < 4 else TEAL, 4)
            d.line((197, 414, 197, 439), WHITE, 2)
            text(d, (60, 463), T("注册阈值 4.00 mm", "Threshold 4.00 mm"), 18, FOG, "bold")
        elif r.now < 3.07 and r.reg:
            box(d, (35, 145, 353, 277), "#0a1d2cec", 14)
            text(d, (58, 180), T("腕部轮廓校正", "WRIST REGISTRATION"), 22, ROLE["A"])
            if r.now + 0.0001 >= 0.91:
                a, b = r.reg[0]["delta_mm"]
                text(d, (58, 235), f"X {a:+.1f}   Y {b:+.1f} mm", 24, TEAL, "cond")
            else:
                text(d, (58, 235), T("正在寻找把手", "Locating handle"), 22, FOG)
        if s["action"] == "Re-centre from the lamp bearing" and r.mobile:
            box(d, (32, 142, 494, 223), "#0a1d2cef", 14)
            text(
                d,
                (58, 181),
                T("B 按观测到的灯位重新靠近", "B corrects wheel drift using the lamp"),
                24,
                ROLE["B"],
                width=395,
            )

    def trace(self, d, x, y, w, h, span, scale):
        r = self.r
        time = r.now
        seg = r.probe
        start = max(0, int((time - span) * 100) + 1)
        end = min(len(seg), int(round(time * 100)))
        d.rectangle((x, y, x + w, y + h), fill="#0a141d")
        d.line((x, y + h, x + w, y + h), "#697f8d", 1)
        points = [
            (x + w * (1 - (time - a) / span), y + h * (1 - min(1, b / scale)))
            for a, b in seg[start:end, :2]
        ]
        if len(points) > 1:
            d.line(points, fill=TEAL, width=3)
        if points:
            a, b = points[-1]
            d.ellipse((a - 5, b - 5, a + 5, b + 5), fill=GOLD)

    def bottom(self, d):
        r = self.r
        T = self.tr
        d.rectangle((0, MH, MW, H), fill="#0b1923")
        d.line((0, MH, MW, MH), "#324955", 2)
        d.line((844, 890, 844, 1057), "#34505a", 2)
        role, title, sub = self.describe()
        box(d, (33, 892, 99, 955), ROLE[role], 15)
        text(d, (66, 924), role, 39, INK, "bold", "mm")
        text(d, (122, 922), title, 40, WHITE, width=692)
        text(d, (36, 987), sub, 25, "#b4c9cf", "sans", width=780)
        plan = r.meta["plan"].upper()
        label = getattr(r, "plan_label", None)
        if label and label.lower() != plan.lower():
            plan = f"{label} / {plan}"
        text(
            d,
            (35, 1042),
            f"MUJOCO {r.meta['version']}    /    {ROBOTS[r.robot]}   /   {plan}   /   SEED {r.meta['seed']:02d}   /   1×   /   T+{r.now:06.2f} s",
            19,
            FOG,
            "cond",
            width=791,
        )
        recent = [(e, v) for e, v in self.history if e["t"] <= r.now + 1e-6][-3:]
        if not recent:
            recent = [
                (
                    dict(t=0.0),
                    (T("就绪", "READY"), T("短消息与实体手势", "Short messages and physical signs"), TEAL),
                )
            ]
        for idx, (e, (route, msg, col)) in enumerate(recent):
            y = 913 + (idx + 3 - len(recent)) * 58
            last = idx == len(recent) - 1
            if last:
                box(d, (861, y - 24, 1508, y + 24), "#1d3441", 10)
            text(d, (875, y), stamp(e["t"]), 20, FOG, "mono")
            if "→" in route:
                text(d, (970, y), route[0], 23, col)
                text(d, (1041, y), route[-1], 23, col)
                d.line((997, y, 1027, y), col, 3)
                d.line((1019, y - 8, 1028, y, 1019, y + 8), col, 3)
            else:
                text(d, (970, y), route, 23, col)
            text(d, (1101, y), msg, 26 if last else 23, WHITE if last else "#b0c4cc", "bold", width=390)
        if len(recent) < 3:
            text(d, (874, 909), T("现场通信记录", "TEAM CHANNEL"), 21, FOG)

    def roles(self, frame, d, images, b_cam):
        r = self.r
        s = r.state
        T = self.tr
        d.rectangle((MW, 0, W, H), fill="#0e202b")
        d.line((MW, 0, MW, H), fill="#365260", width=2)
        for j, role in enumerate("ABC"):
            top = j * 360
            if j:
                d.line((MW + 17, top, W - 17, top), fill="#304d5c", width=2)
            box(d, (MW + 20, top + 12, MW + 57, top + 48), ROLE[role], 8)
            text(d, (MW + 39, top + 30), role, 24, DARK, "bold", "mm")
            key = ["不见", "不听", "不言"][j]
            text(d, (MW + 70, top + 30), T(key, ["NO COLOR", "NO AUDIO", "NO VOICE"][j]), 24, ROLE[role])
            info = [
                T("手腕轮廓", "Wrist"),
                T("看箱面", "Panel")
                if b_cam == "station"
                else T("移动相机" if r.mobile else "观察手势", "Mobile" if r.mobile else "Wrist"),
                T("正在查表", "Reading") if s["facing_chart"] else T("读表关闭", "Access off"),
            ][j]
            text(
                d,
                (W - 21, top + 30),
                info,
                20,
                WHITE if role == s["role"] else "#b2c9d0",
                "bold",
                "rm",
                width=146,
            )
            # Letterbox the full sensor square. Do not crop out a teammate.
            size = 288
            left = MW + (W - MW - size) // 2
            yt = top + 58
            im = images[j]
            small = im.resize((size, size), Image.Resampling.BILINEAR)
            frame.paste(small, (left, yt))
            active = (
                role == s["role"]
                or (role == "B" and s["signal"] != "rest")
                or (role == "A" and s["live_return"])
            )
            d.rectangle(
                (left - 2, yt - 2, left + size + 1, yt + size + 1),
                outline=ROLE[role] if active else "#354b53",
                width=2,
            )
            if role == "C" and not s["facing_chart"]:
                # The scanner is live, but a policy can only read it in pose.
                d.rectangle((left, yt, left + size - 1, yt + size - 1), fill="#09162089")
                box(d, (left + 12, yt + size - 49, left + size - 12, yt + size - 11), "#091620f3", 9)
                text(
                    d,
                    (left + size // 2, yt + size - 30),
                    T("转向手册后可读取", "Turn to the chart to read"),
                    17,
                    WHITE,
                    "bold",
                    "mm",
                )
            if role == "B" and s["signal"] != "rest":
                # The trace comes from the camera centroid, never the target.
                k = bisect_right(self.times, r.now + 1e-7)
                recent = next((ev for ev in reversed(r.events[:k]) if ev["event"] == "sign_begin"), None)
                tracked = None
                if recent:
                    tracked = next(
                        (ev for ev in r.events[k:] if ev["event"] in ("seen", "unclear", "sign_begin")),
                        None,
                    )
                    if tracked and "track" in tracked:
                        pts = [
                            (left + a * 0.6, yt - b * 0.6)
                            for (a, b), t in zip(tracked["track"], tracked["times"])
                            if recent["t"] - 1e-6 <= t <= r.now + 1e-6
                        ]
                        if len(pts) > 1:
                            d.line(pts, fill="#fff1c1", width=3)
                    try:
                        if r.eye_name == "relay" and b_cam == "relay":
                            # Both images share camera intrinsics and pose. Center
                            # the square sensor inside the wider player feed.
                            scale = MH / im.height
                            offset = (MW - MH) / 2
                            if recent and tracked and "track" in tracked:
                                trail = [
                                    (offset + a * scale, -b * scale)
                                    for (a, b), t in zip(tracked["track"], tracked["times"])
                                    if recent["t"] - 1e-6 <= t <= r.now + 1e-6
                                ]
                                if len(trail) >= 2:
                                    d.line(trail, fill="#ffe69aae", width=3)
                            u, v = centroid(np.asarray(im))
                            px, py = offset + u * scale, -v * scale
                            for dx in (-1, 1):
                                for dy in (-1, 1):
                                    d.line(
                                        [
                                            (px + dx * 31, py + dy * 43),
                                            (px + dx * 43, py + dy * 43),
                                            (px + dx * 43, py + dy * 31),
                                        ],
                                        GOLD,
                                        3,
                                    )
                        u, v = centroid(np.asarray(im)) * 0.6
                        x = left + u
                        y = yt - v
                        d.ellipse((x - 12, y - 12, x + 12, y + 12), outline=GOLD, width=2)
                    except SignalError:
                        pass
            if role == "C" and s["facing_chart"] and not s["lamp"]:
                # Annotation only after a successful lookup. Draw no hidden answer.
                events = [
                    e
                    for e in r.events[: bisect_right(self.times, r.now + 1e-6)]
                    if e.get("epoch") == s["seq"]
                ]
                if any(e["event"] == "lookup" and e["complete"] for e in events):
                    inputs = {
                        e["tag"]: e["value"] for e in events if e["event"] == "message" and e["to"] == "C"
                    }
                    color = inputs.get("cap") or inputs.get("lamp")
                    row = int(inputs.get("code", 0))
                    if color in DIR:
                        x = (
                            left
                            + 144
                            + (193 + 142 * ["red", "blue", "green", "yellow"].index(color) - 365) * 0.273
                        )
                        y = yt + 144 + ((390 + 62 * (row - 1) if row else 235) - 500) * 0.273
                        d.rectangle((x - 16, y - 9, x + 16, y + 9), outline=GOLD, width=2)

    def final(self, d):
        r = self.r
        s = r.state
        T = self.tr
        won = s["status"] == "cleared"
        timeout = s["status"] == "timeout"
        color = TEAL if won else RED
        title = (
            T("解除成功", "CLEARED")
            if won
            else T("时间耗尽", "TIME OUT")
            if timeout
            else T("解除失败", "FAILED")
        )
        if won:
            sub = T("两组谜题均已完成", "Both modules cleared")
        elif s["reason"] == "drift_limit":
            sub = T("独立滑杆触顶", "Service slider reached the stop")
        elif s["reason"] == "wrong_direction":
            sub = T("方向输入耗尽失误次数", "Final strike on a direction key")
        elif s["reason"] == "wrong_color":
            sub = T("滑块输入耗尽失误次数", "Final strike on a selector")
        elif s["reason"] == "unlicensed_input":
            sub = T("观察员越权按键", "Unauthorized presses")
        else:
            sub = T("本局结束", "Round ended")
        box(d, (332, 268, 1204, 632), "#0a1c27f3", 26, outline=color, width=3)
        text(
            d, (768, 321), T("第 04 关    /    本局结果", "04   /   ROUND REPORT"), 25, color, "bold", "mm"
        )
        text(d, (768, 398), title, 65, WHITE, "bold", "mm")
        text(d, (768, 465), sub, 27, FOG, "bold", "mm")
        d.line((392, 499, 1144, 499), "#455967", 2)
        for x, val, lab in [
            (495, stamp(r.end, True), T("用时", "TIME")),
            (675, str(s["strikes"]) + " / 3", T("失误", "STRIKES")),
            (873, str(s["score"]) + " / 8", T("进度", "STEPS")),
            (1055, str(int(won)), T("通关", "CLEAR")),
        ]:
            text(d, (x, 556), val, 40, color, "cond", "mm")
            text(d, (x, 594), lab, 20, FOG, "bold", "mm")

    def compose(self, views, final=False):
        frame = Image.new("RGB", (W, H), DARK)
        main, a, b, c, bname = views
        frame.paste(main, (0, 0))
        d = ImageDraw.Draw(frame, "RGBA")
        self.bar(d)
        self.viewpoint(d)
        self.telemetry(d)
        self.roles(frame, d, (a, b, c), bname)
        self.bottom(d)
        if final:
            self.final(d)
        return frame


def actor_views(r):
    b = r.b_cam()
    return (r.view("wrist", policy=True), r.view(b, policy=True), r.view("reader", policy=True), b)


def angles(r, main=None):
    return (r.player_view(main), *actor_views(r))


def batch_views(r, ts, main=None, batch=48):
    # Group identical target resolutions to avoid repeated FBO reallocation.
    # Each image still uses the same renderer and the exact same state row.
    for start in range(0, len(ts), batch):
        times = ts[start : start + batch]
        insets = []
        for t in times:
            r.at(t)
            insets.append((r.i, actor_views(r)))
        for t, (idx, pips) in zip(times, insets):
            r.at(t)
            if r.i != idx:
                raise RuntimeError("Mismatched camera times")
            yield (r.player_view(main), *pips)


def save_stills(r, display, folder, seconds):
    folder.mkdir(parents=True, exist_ok=True)
    color = r.event_time("color_detent")
    key = r.event_time("pad_press", default=color)
    sign = r.event_time("sign_begin")
    light = r.event_time("prop_contact", default=sign)
    trigger = next((e["t"] for e in r.events if e.get("tag") == "code"), sign)
    points = [
        ("whole", "cab", sign + 0.67),
        ("close", "key_view", max(color + 1, sign + 0.72)),
        ("work", "return_view", color - 0.07),
        ("panel", "operator", color + 0.34),
        ("team", "confer", sign + 0.72),
        ("key", "tools", key - 0.03),
        ("prop", "near_lamp", light + 0.12),
        ("A", "wrist", 0.91),
        ("probe", "cell", r.event_time("touch_bit", 1, default=trigger) - 0.04),
        ("B", "relay", sign + 0.65),
        ("C", "reader", r.event_time("lookup", default=sign)),
    ]
    for name, cam, t in points:
        r.at(t)
        im = r.view(cam, policy=True) if name in "ABC" else r.view(cam, 1920, 1080)
        im.save(folder / (name + ".png"))
    for seconds_in in seconds:
        r.at(seconds_in)
        display.compose(angles(r)).save(folder / f"frame-{seconds_in:g}.png")
    r.at(r.end)
    display.compose(angles(r), True).save(folder / "final.png")


def sheet(movie, path, count=24):
    duration = float(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=nk=1:nw=1",
                str(movie),
            ]
        )
    )
    # Even samples including the final report.
    data = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(movie),
            "-filter:v",
            f"fps={count / duration:.10f},scale=400:225:flags=lanczos",
            "-frames:v",
            str(count),
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    w, h = 400, 225
    out = Image.new("RGB", (w * 4, h * math.ceil(count / 4)), INK)
    for i in range(count):
        chunk = data[i * w * h * 3 : (i + 1) * w * h * 3]
        if len(chunk) != w * h * 3:
            raise RuntimeError("Incomplete preview strip")
        out.paste(Image.frombytes("RGB", (w, h), chunk), (i % 4 * w, i // 4 * h))
    path.parent.mkdir(parents=True, exist_ok=True)
    out.save(path, quality=92)


class Encoder:
    def __init__(self, dst, fps):
        self.dst = dst
        dst.parent.mkdir(parents=True, exist_ok=True)
        self.p = subprocess.Popen(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                f"{W}x{H}",
                "-r",
                str(fps),
                "-i",
                "-",
                "-an",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-threads",
                "3",
                "-crf",
                "17",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(dst),
            ],
            stdin=subprocess.PIPE,
        )

    def frame(self, im):
        self.p.stdin.write(im.tobytes())

    def finish(self):
        self.p.stdin.close()
        if self.p.wait():
            raise RuntimeError("FFmpeg did not complete")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--lang", choices=("zh", "en"), default="en")
    parser.add_argument("--also-en", type=Path)
    parser.add_argument("--pictures", type=Path)
    parser.add_argument("--sheet", type=Path)
    parser.add_argument("--at", type=float, nargs="+", default=[5.5])
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--end", type=float)
    parser.add_argument("--fps", type=int, choices=[10, 20], default=20)
    parser.add_argument("--camera", help="Override the player POV for a diagnostic view only.")
    parser.add_argument("--plan-label", help="Player or model name shown with the recorded plan.")
    args = parser.parse_args()
    if not (args.pictures or args.output):
        parser.error("Specify --pictures or --output")
    if args.output and not shutil.which("ffmpeg"):
        parser.error("Install FFmpeg with libx264")
    r = Replay(args.input)
    r.plan_label = args.plan_label
    display = Display(r, args.lang)
    try:
        if args.pictures:
            save_stills(r, display, args.pictures, args.at)
        if args.output:
            start = time.monotonic()
            begin = max(0.0, args.start)
            end = min(r.end, args.end) if args.end is not None else r.end
            if end <= begin:
                raise ValueError("The selected interval is empty")
            writers = [(Encoder(args.output, args.fps), display)]
            if args.also_en:
                writers.append((Encoder(args.also_en, args.fps), Display(r, "en")))
            try:
                ts = np.arange(begin, end - 1e-5, 1.0 / args.fps)
                for j, views in enumerate(batch_views(r, ts, args.camera)):
                    for writer, hud in writers:
                        writer.frame(hud.compose(views))
                    if j % 200 == 0:
                        print(
                            args.output.name,
                            j,
                            len(ts),
                            round(time.monotonic() - start, 2),
                            "s",
                            flush=True,
                        )
                if end == r.end:
                    r.at(end)
                    views = angles(r, args.camera)
                    for writer, hud in writers:
                        freeze = hud.compose(views)
                        for _ in range(round(args.fps * 0.65)):
                            writer.frame(freeze)
                        final = hud.compose(views, True)
                        for _ in range(round(args.fps * 2.2)):
                            writer.frame(final)
            finally:
                for writer, _ in writers:
                    writer.finish()
            print("completed", args.output.name, round(time.monotonic() - start, 2), "s", flush=True)
            if args.sheet:
                sheet(args.output, args.sheet)
    finally:
        r.close()


if __name__ == "__main__":
    main()
