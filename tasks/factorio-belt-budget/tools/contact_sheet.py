"""Export the 24 evenly sampled encoded frames required for clip QC."""
import argparse
import json
from pathlib import Path
import subprocess

from PIL import Image,ImageDraw


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("video",type=Path)
    cli.add_argument("output",type=Path)
    once=cli.parse_args()
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0",
                      "-show_entries","stream=nb_frames,r_frame_rate","-of","json",str(once.video)]))
    info=probe["streams"][0]
    assert info["r_frame_rate"]=="24/1"
    n=int(info["nb_frames"])
    selected=[round(i*(n-1)/23) for i in range(24)]
    width,height=320,180
    filtration="+".join(f"eq(n\\,{f})" for f in selected)
    all_bytes=subprocess.check_output(["ffmpeg","-hide_banner","-loglevel","error","-threads","1",
                       "-i",str(once.video),"-vf",f"select={filtration},scale={width}:{height}","-fps_mode","passthrough",
                       "-threads","1","-pix_fmt","rgb24","-f","rawvideo","-"])
    count=width*height*3
    assert len(all_bytes)==24*count
    grid=Image.new("RGB",(4*width,6*(height+16)),(13,18,26))
    labels=ImageDraw.Draw(grid)
    for i,frame in enumerate(selected):
        x=(i%4)*width; y=(i//4)*(height+16)
        grid.paste(Image.frombytes("RGB",(width,height),all_bytes[i*count:(i+1)*count]),(x,y))
        labels.text((x+6,y+height+1),f"frame {frame}, video t={frame/24:.2f}s",fill=(220,230,238))
    grid.save(once.output)


if __name__=="__main__":
    main()
