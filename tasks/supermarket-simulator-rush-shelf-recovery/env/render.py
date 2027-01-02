"""Render real full-state trajectories to complete 1280×720 review clips."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess

from env.market import Market
from env.rules import URGENT_DEADLINE

WIDTH,HEIGHT=1280,720
IN_W,IN_H=320,180
FPS="125/6"  # one frame per 0.048 s at 1x


def load(path):
    # Select 5x frame states while preserving every logged event for accurate captions.
    out=[]; pending=[]
    with gzip.open(path,"rt",encoding="utf-8") as src:
        for idx,line in enumerate(src):
            row=json.loads(line); pending.extend(row["events"])
            if idx%5==0:
                row["events"]=pending; pending=[]; out.append(row)
        if row["t"]!=out[-1]["t"] or pending:
            row["events"]=pending; out.append(row)
    return out


def draw_dashboard(im, inset, frame, plan, seed, rate, latest, terminal, Font):
    from PIL import Image,ImageDraw
    im=Image.fromarray(im)
    ink=(242,246,242)
    d=ImageDraw.Draw(im)
    def msg(x,y,title,size=22,color=ink):
        d.text((x,y),title,fill=color,font=Font.load_default(size=size))
    d.rounded_rectangle((22,19,682,156),radius=12,fill=(17,30,31),outline=(82,103,102),width=2)
    msg(39,30,"SUPERMARKET  /  ONE BUSINESS DAY",25)
    playback="result held" if rate==0 else f"{rate}x playback"
    msg(39,67,f"Seed {seed:02d}  |  {plan.replace('_',' ')}  |  {playback}",22,(184,211,204))
    day=frame["day_state"]
    phase="CLOSED" if not day["open"] else "OPEN"
    msg(39,99,f"{day['day_clock']} {phase}  |  Receipts USD {frame['score_cents']/100:.2f}  |  Stock {len(frame['stocked'])}/6",23)
    red="PAID" if 0 in frame["paid"] else ("LEFT" if 0 in day["customer_departed"] else f"DUE {max(0.,URGENT_DEADLINE-day['day_elapsed_s']):.0f}s")
    purple="PAID" if 5 in frame["paid"] else ("LEFT" if 5 in day["customer_departed"] else "WAITING")
    pending=frame.get("pending_ticket")
    suffix="" if pending is None else f" | Card {'red' if pending==0 else 'purple'} pending"
    msg(39,126,f"Red {red}    |    Purple {purple}"+suffix,18,(230,177,158) if 0 not in frame["paid"] else (161,224,177))
    x,y=WIDTH-IN_W-27,HEIGHT-IN_H-35
    d.rounded_rectangle((x-5,y-22,x+IN_W+5,y+IN_H+5),radius=7,fill=(17,30,31))
    msg(x+8,y-20,"WRIST CAMERA",14,(184,211,204))
    im.paste(Image.fromarray(inset),(x,y))
    d.rounded_rectangle((22,HEIGHT-103,918,HEIGHT-28),radius=12,fill=(17,30,31))
    msg(38,HEIGHT-90,f"Motion: {frame['act'].replace('_',' ')}",18,(184,211,204))
    msg(38,HEIGHT-63,terminal or latest,22)
    return im


def event_caption(e):
    from env.scene import COLOR_NAMES
    names={"shelf_stocked": lambda: f"Supported shelf placement: {COLOR_NAMES[e['sku']]}",
           "checkout_scanned":lambda: f"Scanner read {COLOR_NAMES[e['sku']]} item; payment pending",
           "card_terminal_pressed":lambda: "Native finger pressed green card terminal",
           "checkout_paid": lambda: f"Reader accepted {COLOR_NAMES[e['sku']]} ticket  +${e['cents']/100:.2f}",
           "direct_scan_blocked":lambda:"Reader rejected direct-from-receiving scan",
           "urgent_customer_left":lambda:"Red customer left unpaid; business day continues",
           "store_opened":lambda:"Store physically opened at 08:00",
           "customer_arrived":lambda:f"Customer arrived at register ({COLOR_NAMES[e['sku']]})",
           "customer_exited":lambda:f"Customer physically exited ({COLOR_NAMES[e['sku']]})",
           "store_closed":lambda:"Store physically closed at 21:00",
           "day_ledger":lambda:f"Daily gross USD {e['gross_cents']/100:.2f}, net USD {e['net_cents']/100:.2f}",
           "day_complete":lambda:"PASS: whole business day closed; ledger complete",
           "day_closed_incomplete":lambda:"LOSS: business day closed with missing service",
           "harness_time_limit":lambda:"LOSS: day watchdog expired",
           "policy_stopped_without_completion":lambda:"LOSS: day ended without successful close"}
    return names[e["event"]]() if e["event"] in names else None


def render(recording,seed,plan,output):
    # Keep the documented older CLI and the review CLI on the exact same
    # recorded poses and model-visible camera/render path.
    from render_review import play
    output=Path(output)
    output.parent.mkdir(exist_ok=True,parents=True)
    m=Market(seed)
    try:
        play(m,recording,output,plan,seed)
    finally:
        m.close()


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--seed",type=int,required=True)
    a.add_argument("--plan",required=True)
    a.add_argument("--record",required=True)
    a.add_argument("--out",required=True)
    p=a.parse_args()
    render(p.record,p.seed,p.plan,p.out)


if __name__=="__main__":
    main()
