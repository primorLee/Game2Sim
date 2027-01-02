"""Render silent annotated replays from actual Bullet trials; record 20 Hz state."""
import argparse
import base64
import io
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

# Allow invocation with python tools/replay_media.py from the task folder.
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.trial import run

W,H = 1280,720

def renderer(output,seed,plan,camera_manifest=None,mode="full",windows=()):
    from PIL import Image,ImageDraw,ImageFont
    fonts={}
    for size in (14,16,18,20,23,27,32):
        fonts[size]=ImageFont.load_default(size)
    out=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo",
                        "-pixel_format","rgb24","-video_size",f"{W}x{H}","-framerate","24","-i","-",
                        "-an","-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-preset","fast",
                        "-crf","23","-movflags","+faststart",str(output)],stdin=subprocess.PIPE)
    last_paint=[-1.0]
    seen_products=set()
    emitted_frames=0
    ideal_frames=0.0
    manifest=camera_manifest.open('w') if camera_manifest else None
    pending=None

    def flush(until=None):
        nonlocal pending,emitted_frames,ideal_frames
        if pending is None:
            return
        last,pixels,tempo,terminal,panes,tick=pending
        ideal_start=ideal_frames
        ideal_frames+=36 if until is None else 24*(until-last)/tempo
        repeats=max(1,round(ideal_frames)-emitted_frames)
        if manifest:
            print(json.dumps({"seed":seed,"plan":plan,"mode":mode,"sim_tick_240hz":tick,
                              "sim_s":last,"sim_span_end_s":last if until is None else until,
                              "time_scale":tempo,"terminal":terminal,"video_start_frame":emitted_frames,
                              "ideal_video_start_frame":ideal_start,"ideal_video_end_frame":ideal_frames,
                              "video_frames":repeats,"fps":24,"panes":panes},
                              separators=(",",":")),file=manifest)
        for _ in range(repeats):
            out.stdin.write(pixels)
        emitted_frames+=repeats
        pending=None

    def render(sim,state):
        nonlocal pending
        if plan=="reserve_plates":
            for body,obj in list(sim.items.items()):
                kind=obj["kind"]
                if kind not in ("plate","gear","belt") or kind in seen_products or body in sim._contacts()[1]:
                    continue
                x,y,z=sim.pos(body)
                # A native camera screenshot of this actual output body
                # on its recipe tray, not a separately staged material set.
                ww,hh=1280,720
                eye=(x+.25,y-.26,z+.30);target=(x,y,z)
                rgb=sim.render_rgb(ww,hh,eye,target,43,up=(0,0,1))
                Image.frombytes("RGBA",(ww,hh),rgb).convert("RGB").save(output.parent/f"factorio-xarm6-product-{kind}.png")
                seen_products.add(kind)
        terminal=any(x["event"]=="trial_end" for x in state["events"])
        t=state["t"]
        near_event=any(lo<=t<=hi for lo,hi in windows)
        cadence=(.10 if near_event else (.25 if mode=="full" else 4))
        if not terminal and last_paint[0]>=0 and t-last_paint[0]<cadence-1e-5:
            return
        if pending is not None and t>pending[0]:
            flush(t)
        last_paint[0]=t
        im=Image.new("RGB",(W,H),(16,25,35))
        dr=ImageDraw.Draw(im)
        dr.text((32,18),"GAME2SIM / FACTORIO",font=fonts[16],fill=(108,229,202))
        dr.text((32,42),"Finite-batch belt line",font=fonts[32],fill=(243,247,250))
        dr.text((690,26),("RESERVE TWO PLATES" if plan=="reserve_plates"
                          else "SPEND ALL SIX PLATES ON GEARS"),font=fonts[20],fill=(246,196,92))
        tempo=1 if terminal or near_event else (8 if mode=="compact" else 3)
        time_label="finished" if terminal else f"playback ×{tempo}"
        dr.text((690,54),f"Seed {seed}   |   simulated {t:.2f} s   |   {time_label}",font=fonts[18],fill=(209,220,230))
        z=float(state["source_score"])
        # Decode the exact two JPEGs the model receives, retaining native aspect.
        # No viewport-only labels or lighting can obscure or change the input.
        observations=sim.observe()["images_jpeg_base64"]
        panes={}
        for x,y,w,h,view,label in ((32,116,768,480,"overview","FIXED OVERVIEW · MODEL INPUT"),
                                   (832,116,416,260,"wrist","WRIST INSET · MODEL INPUT")):
            dr.text((x,90),label,font=fonts[16],fill=(108,229,202))
            source=base64.b64decode(observations[view])
            jpeg=Image.open(io.BytesIO(source)).convert("RGB")
            inset=jpeg.resize((w,h),Image.Resampling.LANCZOS)
            im.paste(inset,(x,y))
            if manifest:
                panes[view]={"rect_xywh":[x,y,w,h],"source_wh":list(jpeg.size),
                             "api_jpeg_sha256":hashlib.sha256(source).hexdigest(),
                             "decoded_rgb_sha256":hashlib.sha256(jpeg.tobytes()).hexdigest(),
                             "inset_rgb_sha256":hashlib.sha256(inset.tobytes()).hexdigest()}
        dr=ImageDraw.Draw(im)
        for index,line in enumerate(("INPUTS","Ore and coal in carriers","OUTPUTS","Plate, gear and yellow-sided belt")):
            dr.text((832,402+30*index),line,font=fonts[16 if index%2==0 else 20],
                    fill=(108,229,202) if index%2==0 else (209,220,230))
        if mode=="compact":
            dr.text((32,607),"Continuous timeline: native 10 Hz views around key events, sparse sampling during acceleration.",
                    font=fonts[16],fill=(158,177,196))
        action=state["action"]
        a=action["tool"] if isinstance(action,dict) else action
        dr.text((32,642),f"PLATES {sim.game.produced['plate']}  /  GEARS {sim.game.produced['gear']}  /  BELTS CRAFTED {int(z)}",font=fonts[20],fill=(217,227,237))
        dr.text((32,671),f"TOOL {a.upper()}  |  ACTIVE RECIPE(S) {', '.join(sorted(sim.game.busy)) or 'NONE'}",font=fonts[16],fill=(136,169,186))
        dr.text((777,642),f"DELIVERED {sim.game.delivered}/4   SCORE {state['benchmark_score']:.0f}/100",font=fonts[23],fill=(108,229,202))
        budget = [entry for entry in sim.game.events if entry["event"]=="budget_exhausted"]
        if terminal:
            dr.text((777,674),"COMPLETE" if sim.game.completed else "STOP: NO DIRECT IRON PLATE LEFT",font=fonts[18],
                    fill=(105,223,169) if sim.game.completed else (248,171,109))
        elif budget:
            dr.text((777,674),"NO DIRECT IRON PLATE LEFT",font=fonts[18],fill=(248,171,109))
        pending=(t,im.tobytes(),tempo,terminal,panes,sim.steps)
    def finish():
        flush()
        if manifest:
            manifest.close()
        out.stdin.close()
        if out.wait()!=0:
            raise RuntimeError("video encoder failed")
    render.capture_stride=24  # 10 native views per simulated second near key events.
    return render,finish

def event_windows(condition,seed):
    """Densify mechanically meaningful parts of the locked official replay."""
    path=Path(__file__).resolve().parents[1]/"results"/"traces"/f"{condition}-{seed}-0.jsonl"
    events=[json.loads(line) for line in path.read_text().splitlines()]
    wanted=[next(e["t"] for e in events if e["event"]=="selector_pressed")]
    wanted.append(next(e["t"] for e in events if e["event"]=="loaded" and e["material"]=="ore"))
    if condition=="win":
        wanted.append(next(e["t"] for e in events if e["event"]=="recipe_finished" and e["material"]=="belt"))
    wanted.append(events[-1]["t"])
    return [(max(0,math.floor((t-2)*10)/10),t+.5) for t in wanted]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed",type=int,required=True)
    ap.add_argument("--condition",choices=("win","lose"),required=True)
    ap.add_argument("--video",type=Path)
    ap.add_argument("--mode",choices=("full","compact"),default="full",
                    help="compact preserves the entire timeline with up to four seconds between native frames")
    ap.add_argument("--trajectory",type=Path,required=True)
    a=ap.parse_args()
    plan={"win":"reserve_plates","lose":"all_gears"}[a.condition]
    timing=a.video.with_suffix(".camera.jsonl") if a.video else None
    windows=event_windows(a.condition,a.seed) if a.video else ()
    sink,end=(None,lambda:None) if not a.video else renderer(a.video,a.seed,plan,timing,a.mode,windows)
    try:
        result=run(plan,a.seed,recording=a.trajectory,frame_sink=sink)
    finally:
        end()
    assert result["completed"] == (a.condition=="win"), result["notes"]
    print(json.dumps({k:result[k] for k in ("completed","timed_out","seconds","source_score",
                                            "benchmark_score","notes")}))

if __name__=="__main__":
    main()
