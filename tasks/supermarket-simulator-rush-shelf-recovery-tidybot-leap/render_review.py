"""Stream final native MJCF state recordings into a 720p review video."""
import argparse,gzip,hashlib,json,subprocess,fcntl,tempfile,gc
import numpy as np
from pathlib import Path
from PIL import Image,ImageFont
from env.market import Market
from env.render import draw_dashboard,event_caption,WIDTH,HEIGHT,IN_W,IN_H,FPS

def _select_rows(path, plan):
    """Return the exact model-backed pose rows selected for review playback."""
    critical_times=set(); mandatory=set(); last_action_ix=0; last_action=None
    with gzip.open(path,'rt') as src:
        for ix,line in enumerate(src):
            r=json.loads(line)
            # Include every changed action and transit thirds even when a
            # generic speed-up stride would skip a short manipulation.
            if r["act"]!=last_action or any(e["event"]=="action" for e in r["events"]):
                mandatory.add(ix)
                if last_action=="drive" and ix-last_action_ix>4:
                    mandatory.update(last_action_ix+((ix-last_action_ix)*k)//3 for k in (1,2))
                last_action_ix=ix; last_action=r["act"]
            for e in r["events"]:
                event=e["event"]
                if event=="grip_contact":
                    mandatory.update((max(0,ix-1),ix))
                    critical_times.add(e["t"])
                if event=="action" and e.get("action")=="grasp":
                    critical_times.add(e["t"] + .85)
                if event=="shelf_stocked":
                    critical_times.add(e["t"])
                    mandatory.add(ix)
                if event in ("checkout_scanned","card_terminal_pressed","checkout_paid","day_sign_physically_pressed","store_opened","customer_arrived","customer_exited","store_closed","day_ledger","day_complete","day_closed_incomplete","urgent_customer_left"):
                    critical_times.add(e["t"])
                    mandatory.add(ix)
    last_caption="Replenish, then use the register"
    next_idx=0
    with gzip.open(path,'rt') as src:
        for idx,line in enumerate(src):
            row=json.loads(line); terminal=None
            for event in row["events"]:
                caption=event_caption(event)
                if caption:
                    last_caption=caption
                    if event["event"] in ("day_complete","day_closed_incomplete","harness_time_limit","policy_stopped_without_completion"):
                        terminal=caption
            # Every fourth native sample near each important event, and explicit
            # measured contact/stock/payment/terminal snapshots. Full raw
            # trajectory is retained; HUD discloses each playback speed.
            near_event=any(t-1.30<=row["t"]<=t+.21 for t in critical_times)
            near_stride=4
            if idx not in mandatory and not terminal and (idx % near_stride != 0 if near_event else idx < next_idx):
                continue
            speed=near_stride if near_event else 55
            hold=2 if plan=="bulk_first" and speed==55 else 1
            yield row,0 if terminal else speed,hold,last_caption,terminal
            if terminal:
                return
            next_idx=idx+speed*hold


def playback_rows(path, plan):
    # One-row lookahead derives exact visible speed from the next recorded
    # simulator timestamp and the number of encoded frames, not from a guess.
    prior=None
    for item in _select_rows(path,plan):
        if prior is not None:
            row,_,hold,caption,terminal=prior
            rate=round((item[0]["t"]-row["t"])/(.048*hold),2)
            yield row,rate,hold,caption,terminal
        prior=item
    if prior is not None:
        row,_,hold,caption,terminal=prior
        yield row,0,hold,caption,terminal

def restore(m,row):
    m.data.qpos[:]=row["qpos"]
    m.data.qvel[:]=row["qvel"]
    m.data.ctrl[:]=row["ctrl"]
    m.mj.mj_forward(m.model,m.data)


def letterbox(native):
    """Scale all 640x480 API pixels without cropping or aspect distortion."""
    import numpy as np
    src=Image.fromarray(native)
    if src.size!=(640,480):
        raise ValueError(f"expected an exact 640x480 wrist frame, got {src.size}")
    inset=Image.new("RGB",(IN_W,IN_H),(17,30,31))
    fitted=src.resize((240,180),Image.Resampling.BILINEAR)
    inset.paste(fitted,((IN_W-240)//2,0))
    return np.asarray(inset).copy()


MODEL_DISPLAY='KINOVA GEN3 + LEAP · DEXTEROUS HAND'

def draw_exact_review_panel(im,row,terminal,Font):
    """Game-style status from native state only; no invented store budget or loss."""
    from PIL import ImageDraw
    from env.rules import URGENT_DEADLINE,PRICES,MIN_STOCKED
    d=ImageDraw.Draw(im)
    x,y=WIDTH-415,19
    back=(17,30,31); edge=(82,103,102); accent=(184,211,204)
    def msg(dx,dy,title,size=17,color=(242,246,242)):
        d.text((x+dx,y+dy),title,fill=color,font=Font.load_default(size=size))
    d.rounded_rectangle((x,y,WIDTH-27,y+128),radius=12,fill=back,outline=edge,width=2)
    msg(12,9,MODEL_DISPLAY,15,accent)
    receipt=row['score_cents'];max_receipt=sum(PRICES.values())
    pending=max_receipt-receipt
    msg(12,36,f"Receipt target ${max_receipt/100:.2f}  |  Unpaid ${pending/100:.2f}")
    msg(12,60,f"Stocked {len(row['stocked'])}/{MIN_STOCKED} needed  |  Key {row.get('card_button_travel_m',0.)*1000:.1f} mm")
    day=row["day_state"]
    remaining=max(0.,URGENT_DEADLINE-day["day_elapsed_s"])
    status='RED PAID' if 0 in row['paid'] else ('RED LEFT' if 0 in day['customer_departed'] else f'RED WAITING: {remaining:.1f} s left')
    if terminal and ('LOSS' in terminal or 'FAIL' in terminal):status='DAY CLOSED INCOMPLETE'
    elif terminal and 'PASS' in terminal:status='DAY COMPLETE'
    color=(161,224,177) if 0 in row['paid'] else (230,177,158)
    if day.get("ledger") is not None:
        status=f"DAILY NET USD {day['ledger']['net_cents']/100:.2f} | CLOSED"
    msg(12,88,status,20,color)
    return im

def play(m,path,out,plan,seed):
    # Stream decoded states instead of holding the selected trajectory as a list.
    # Write RGB insets to a temporary disk file: no export changing either view.
    selections=[]; cursor=0
    tmp_dir=Path(out).parent
    with tempfile.TemporaryFile(dir=tmp_dir) as inset_file:
        for row,rate,hold,_,terminal in playback_rows(path,plan):
            restore(m,row)
            native=m.camera_rgb("wrist")
            inset=letterbox(native)
            inset_bytes=inset.tobytes()
            inset_file.write(inset_bytes)
            keep=hold+(42 if terminal else 0)
            selections.append({"video_first_frame":cursor,"frame_count":keep,"t":row["t"],"seed":seed,"plan":plan,
                               "camera":"wrist","physics_step":round(row["t"]/.008),"playback_speed":rate,"events":[e["event"] for e in row["events"]],
                               "source_rgb_sha256":hashlib.sha256(native.tobytes()).hexdigest(),
                               "pre_encode_inset_rgb_sha256":hashlib.sha256(inset_bytes).hexdigest()})
            cursor+=keep
            if len(selections)%25==0:
                print(plan,"native inset",len(selections),"time",row["t"],flush=True)
        if not selections or not terminal:
            raise RuntimeError("missing terminal event")
        m.close()
        gc.collect()
        inset_file.seek(0)
        cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size",f"{WIDTH}x{HEIGHT}","-framerate",FPS,"-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","24","-pix_fmt","yuv420p","-threads","1","-movflags","+faststart",str(out)]
        writer=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        try:
            for n,(row,speed,hold,latest,terminal) in enumerate(playback_rows(path,plan),1):
                payload=inset_file.read(IN_W*IN_H*3)
                if len(payload)!=IN_W*IN_H*3:
                    raise RuntimeError("inset spool stopped early")
                inset=np.frombuffer(payload,dtype=np.uint8).reshape(IN_H,IN_W,3)
                restore(m,row)
                # Supermarket Simulator is experienced in first-person. The main
                # game-style view uses this robot's head camera in 16:9, while the
                # embedded unmodified 4:3 wrist camera uses the actual agent API.
                scene=m.image("head",WIDTH,HEIGHT)
                selections[n-1].update({"main_camera":"head","main_resolution":[WIDTH,HEIGHT],
                                         "main_pre_hud_rgb_sha256":hashlib.sha256(scene.tobytes()).hexdigest()})
                im=draw_dashboard(scene,inset,row,plan,seed,speed,latest,terminal,ImageFont)
                im=draw_exact_review_panel(im,row,terminal,ImageFont)
                blob=im.tobytes()
                for _ in range(hold+(42 if terminal else 0)):
                    writer.stdin.write(blob)
                if n%10==0:
                    print(plan,n,"time",row["t"],flush=True)
        finally:
            writer.stdin.close();rc=writer.wait()
            m.close()
        if rc:
            raise RuntimeError("render failed")
    Path(out).with_suffix(".frames.json").write_text(json.dumps(selections,indent=2)+"\n")
    print(out,"frames",n,"terminal",terminal,flush=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument("--recordings",required=True);ap.add_argument("--out",required=True);ap.add_argument("--condition",choices=("win","lose","both"),default="both");ap.add_argument("--head",action="store_true")
    a=ap.parse_args(); root=Path(a.recordings); out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    # A per-output lock enables parallel, nonduplicated win/loss rendering.
    # A completed marker is tied to the input recording and this renderer.
    for condition,plan in (("win","urgent_first"),("lose","bulk_first")):
        if a.condition not in ("both",condition): continue
        recording=root/f"{condition}-00.jsonl.gz"
        video=out/f"market-{condition if condition=='win' else 'loss'}.mp4"
        lock=video.with_suffix(".render.lock")
        marker=video.with_suffix(".render.done")
        def sha(path):
            h=hashlib.sha256()
            with Path(path).open("rb") as source:
                for b in iter(lambda:source.read(2**20),b""): h.update(b)
            return h.hexdigest()
        identity=sha(recording)+" "+sha(__file__)
        with lock.open("a") as fd:
            fcntl.flock(fd,fcntl.LOCK_EX)
            if marker.is_file() and marker.read_text().strip()==identity and video.is_file() and video.with_suffix(".frames.json").is_file():
                print("Already encoded this exact recording and renderer",video,flush=True)
                continue
            m=Market(0)
            try:
                play(m,recording,video,plan,0)
            finally:m.close()
            marker.write_text(identity+"\n")
    if a.head:
        m=Market(0)
        try:
            import base64
            from env.agent import call
            with gzip.open(root/"win-00.jsonl.gz","rt") as src:
                for line in src:
                    row=json.loads(line)
                    if row["t"]>=18.: break
            restore(m,row)
            native=call(m,{"tool":"observe","args":{"camera":"head"}})
            (out/"market-native-head-camera.png").write_bytes(base64.b64decode(native["png_b64"]))
        finally:m.close()
if __name__=='__main__':main()
