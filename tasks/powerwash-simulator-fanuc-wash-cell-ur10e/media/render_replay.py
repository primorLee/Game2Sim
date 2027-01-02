"""Render a recorded physics trial (never simulates new actions). Silent video."""
import argparse,gzip,json,pathlib,subprocess
import mujoco as mj
from PIL import Image,ImageDraw,ImageFont
from env import workcell as w

def run(path,output):
    with gzip.open(path,'rt') as f:rec=json.load(f)
    m,d=w.build(rec['seed'])
    opt=mj.MjvOption();opt.geomgroup[3]=0;opt.sitegroup[:]=0
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',20)
    bold=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',23)
    process=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','10','-i','-','-c:v','libx264','-preset','fast','-crf','22','-pix_fmt','yuv420p',str(output)],stdin=subprocess.PIPE)
    frames=rec['frames']
    try:
        with mj.Renderer(m,height=720,width=1280) as main,mj.Renderer(m,height=202,width=360) as wrist:
            # 20 Hz recorded; 5 Hz source sampling played at 10 fps = 2x. Hold final actual recorded frame for 2 s.
            for f in frames[::4]+[frames[-1]]*21:
                d.qpos[:]=f['qpos'];d.qvel[:]=f['qvel'];d.ctrl[:]=f['ctrl'];d.time=f['time'];mj.mj_forward(m,d)
                for s in f['cleaned']:m.geom_rgba[m.geom(s).id,3]=0
                main.update_scene(d,camera='overview',scene_option=opt)
                im=Image.fromarray(main.render())
                wrist.update_scene(d,camera='wrist_cam',scene_option=opt)
                small=Image.fromarray(wrist.render())
                im.paste(small,(901,495));dr=ImageDraw.Draw(im);dr.rectangle((898,467,1264,496),fill='#14282e');dr.text((910,471),'WRIST CAMERA',font=font,fill='white')
                dr.rectangle((0,0,1280,72),fill='#14282e')
                dr.text((20,8),'Universal Robots UR10e  |  OCCLUSION-AWARE WASH CELL',font=bold,fill='white')
                dr.text((20,39),f"PLAN {rec['plan'].upper()}  |  SEED {rec['seed']}  |  {f['time']:05.2f} s  |  2× replay  |  {f['action'].upper()}",font=font,fill='#9ce1d4')
                dr.rectangle((20,90,380,210),fill='#14282e');dr.text((30,98),f"CLEAN ALL SIX REGIONS  |  {len(f['cleaned'])}/54",font=font,fill='white')
                dr.text((30,127),f"Nozzle held: {'yes' if f['held'] else 'no'}",font=font,fill='white')
                dr.text((30,155),f"Washer enabled: {'yes' if f['washer_enabled'] else 'no'}",font=font,fill='white')
                dr.text((30,180),f"Score {len(f['cleaned'])/54*100:.1f}%  |  {'LEVEL COMPLETE' if len(f['cleaned'])==54 else 'LEVEL INCOMPLETE' if f is frames[-1] else 'IN PROGRESS'}",font=font,fill='#9ce1d4')
                process.stdin.write(im.tobytes())
    finally:
        process.stdin.close()
        if process.wait():raise RuntimeError('ffmpeg failed')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('record');p.add_argument('output');a=p.parse_args();run(a.record,a.output)
