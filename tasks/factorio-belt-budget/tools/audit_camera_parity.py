"""Independent causal camera audit with actual contacts and image mutations."""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image, ImageChops

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.factory import Factory
from env.layout import HOVER
from policies.plans import configure,find
from tools.replay_media import H,W,renderer


SEED=41
PLAN="reserve_plates"
VIEWS={"overview":(32,116,768,480),"wrist":(832,116,416,260)}


def sha(value):
    return hashlib.sha256(value).hexdigest()


def rgb(value):
    return Image.open(io.BytesIO(value)).convert("RGB")


def pane_from(api, view):
    return rgb(base64.b64decode(api[view]))


def verify(expected, marked_camera, given_tick, given_source, composite, rect):
    expected_tick, expected_camera, expected_source=expected
    assert (given_tick,marked_camera)==(expected_tick,expected_camera)
    assert given_source==expected_source
    native=rgb(given_source)
    x,y,w,h=rect
    assert native.size[0]*h==native.size[1]*w
    assert composite.crop((x,y,x+w,y+h)).tobytes()==native.resize((w,h),Image.Resampling.LANCZOS).tobytes()


class TestEncoder:
    def __init__(self,*args,**kwargs):
        self.stdin=self
        self.frame=None
    def write(self,value):
        if self.frame is None:
            self.frame=Image.frombytes("RGB",(W,H),value)
        return len(value)
    def close(self):
        pass
    def wait(self):
        return 0


def make_state(sim):
    return {"t":round(sim.steps/240,4),"events":[],"action":sim.action,
            "benchmark_score":sim.game.score,"source_score":sim.game.produced["belt"]}


def frame_and_source(sim, temp, frame, body):
    out=TestEncoder()
    expected=sim.observe()["images_jpeg_base64"]
    observed=[]
    observe=sim.observe
    def tracked_api():
        result=observe()
        observed.append((sim.steps,result["images_jpeg_base64"]))
        return result
    timing=Path(temp)/f"{frame}.jsonl"
    with patch("tools.replay_media.subprocess.Popen",return_value=out), patch.object(sim,"observe",side_effect=tracked_api):
        paint, finish=renderer(Path(temp)/"dummy.mp4",SEED,PLAN,timing)
        paint(sim,make_state(sim))
        finish()
    row=json.loads(timing.read_text())
    assert row["sim_tick_240hz"]==sim.steps and row["seed"]==SEED and row["plan"]==PLAN
    assert observed==[(sim.steps,expected)]
    for view,rect in VIEWS.items():
        source=base64.b64decode(expected[view])
        assert row["panes"][view]["api_jpeg_sha256"]==sha(source)
        assert row["panes"][view]["decoded_rgb_sha256"]==sha(rgb(source).tobytes())
        verify((sim.steps,view,source),view,sim.steps,source,out.frame,rect)
    return {"row":row,"held":body in sim._contacts()[1],"api":expected,"composite":out.frame}


def grasp_positions(sim):
    configure(sim)
    body=find(sim,"ore","ore3",False)
    x,y,z=sim.pos(body)
    sim.move(x,y,HOVER)
    sim.move(x,y,z)
    return body


def first_grasp_tick():
    from env.panda import CLOSED
    sim=Factory(SEED)
    try:
        body=grasp_positions(sim)
        sim._set_jaws(CLOSED)
        for _ in range(110):
            sim._step(1)
            if body in sim._contacts()[1]:
                return sim.steps
        raise AssertionError("actual bilateral grasp never occurred")
    finally:
        sim.close()


def causal_frames():
    from env.panda import CLOSED
    target=first_grasp_tick()
    sim=Factory(SEED)
    try:
        body=grasp_positions(sim)
        sim.action={"tool":"grasp"}
        sim._set_jaws(CLOSED)
        selected={}
        with TemporaryDirectory(prefix="camera-parity-") as temp:
            while sim.steps<target:
                sim._step(1)
                if sim.steps in (target-1,target):
                    selected[sim.steps]=frame_and_source(sim,temp,sim.steps,body)
        previous,current=selected[target-1],selected[target]
        assert not previous["held"] and current["held"]
        wanted=base64.b64decode(current["api"]["wrist"])
        wrong_view=base64.b64decode(current["api"]["overview"])
        wrong_tick=base64.b64decode(previous["api"]["wrist"])
        bad_size=current["composite"].copy()
        x,y,w,h=VIEWS["wrist"]
        bad_size.paste(rgb(wanted).resize((w,h-1),Image.Resampling.LANCZOS),(x,y))
        expected=target,"wrist",wanted
        controls={"swapped_camera":("overview",target,wrong_view,current["composite"]),
                  "preceding_tick":("wrist",target-1,wrong_tick,previous["composite"]),
                  "nonuniform_resize":("wrist",target,wanted,bad_size)}
        for label,args in controls.items():
            try:
                verify(expected,*args,VIEWS["wrist"])
            except AssertionError:
                continue
            raise AssertionError(f"camera gate accepted {label}")
        return {"exact_pixel_panes":4,"frames":[previous["row"],current["row"]],
                "negative_controls_rejected":list(controls),
                "adjacent_wrist_jpeg_differs":wrong_tick!=wanted}
    finally:
        sim.close()


def published_start(mp4):
    manifest=mp4.with_suffix(".camera.jsonl")
    lines=[json.loads(line) for line in manifest.read_text().splitlines()]
    first=lines[0]
    from tools.replay_media import event_windows
    condition={"reserve_plates":"win","all_gears":"lose"}[first["plan"]]
    windows=event_windows(condition,SEED)
    for left,right in windows:
        assert any(abs(k["sim_s"]-left)<1e-4 and k["time_scale"]==1 for k in lines)
        assert all(k["time_scale"]==1 for k in lines if left<=k["sim_s"]<=right)
    assert first["seed"]==SEED and first["sim_tick_240hz"]==0
    for left,right in zip(lines,lines[1:]):
        assert left["video_start_frame"]+left["video_frames"]==right["video_start_frame"]
        assert left["sim_tick_240hz"]<right["sim_tick_240hz"]
        assert left["sim_span_end_s"]==right["sim_s"]
        assert right["sim_s"]-left["sim_s"]<=4.0001
        ideal_duration=first["fps"]*(right["sim_s"]-left["sim_s"])/left["time_scale"]
        assert abs(left["ideal_video_end_frame"]-left["ideal_video_start_frame"]-ideal_duration)<1e-9
        assert abs(right["video_start_frame"]-right["ideal_video_start_frame"])<=1
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0",
                      "-show_entries","stream=width,height,nb_frames,r_frame_rate","-of","json",str(mp4)]))
    stream=probe["streams"][0]
    assert (stream["width"],stream["height"],stream["r_frame_rate"])==(W,H,"24/1")
    assert int(stream["nb_frames"])==lines[-1]["video_start_frame"]+lines[-1]["video_frames"]
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(mp4),"-frames:v","1","-threads","1",
                                 "-f","image2pipe","-vcodec","png","-"])
    video=rgb(raw)
    sim=Factory(SEED)
    try:
        api=sim.observe()["images_jpeg_base64"]
    finally:
        sim.close()
    error={}
    for view,rect in VIEWS.items():
        x,y,w,h=rect
        assert first["panes"][view]["api_jpeg_sha256"]==sha(base64.b64decode(api[view]))
        exact=pane_from(api,view).resize((w,h),Image.Resampling.LANCZOS)
        diff=ImageChops.difference(video.crop((x,y,x+w,y+h)),exact)
        counts=diff.histogram()
        mean=sum((i%256)*n for i,n in enumerate(counts))/sum(counts)
        assert mean<12,mean
        error[view]=round(mean,3)
    assert lines[-1]["terminal"] and lines[-1]["sim_span_end_s"]==lines[-1]["sim_s"]
    return {"camera_samples":len(lines),"clip_frames":int(stream["nb_frames"]),"size":[W,H],
            "max_sim_seconds_between_rendered_samples":max(b["sim_s"]-a["sim_s"] for a,b in zip(lines,lines[1:])),
            "stage":"first exact sim tick aligns with first encoded frame and full manifest timings are contiguous",
            "lossy_h264_mean_absolute_rgb_error":error}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--video",type=Path)
    parser.add_argument("--encoded-only",action="store_true",
                        help="check the chosen native video without repeating the separate live causal test")
    args=parser.parse_args()
    if args.encoded_only and not args.video:
        parser.error("--encoded-only requires --video")
    audit={} if args.encoded_only else {"live_grasp":causal_frames()}
    if args.video:
        audit["encoded_mp4"]=published_start(args.video)
    print(json.dumps(audit,indent=2))


if __name__=="__main__":
    main()
