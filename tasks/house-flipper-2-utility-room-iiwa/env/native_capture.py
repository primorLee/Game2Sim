"""Capture native model-camera frames while actual deformable physics runs."""
import base64,hashlib,io,json
from pathlib import Path
from env.rules import SIM_LIMIT,TIME_FACTOR
from PIL import Image,ImageDraw,ImageFont,ImageOps

def sha(data):return hashlib.sha256(data).hexdigest()

class Capture:
    def __init__(self,directory,plan,seed):
        self.root=Path(directory)/f'{plan}-{seed}'
        self.root.mkdir(parents=True,exist_ok=True)
        self.plan=plan;self.seed=seed;self.prior=None;self.held=();self.index=0
        self.manifest=self.root/'frames.jsonl'
        self.manifest.write_text('')
        self.fonts={i:ImageFont.load_default(i) for i in (16,20,25,30)}
    def __call__(self,room,state):
        t=state['t'];hold=tuple(sorted(state['held']))
        event_names={e['event'] for e in state['events'] if e['event']!='command'}
        terminal='trial_end' in event_names
        if not terminal and self.prior is not None and t-self.prior<.4999 and hold==self.held and not event_names:return
        if not terminal and self.prior==t:return
        raw={k:base64.b64decode(v) for k,v in room.observe()['images_jpeg_base64'].items()}
        composed=Image.new('RGB',(1280,720),(26,32,31));d=ImageDraw.Draw(composed)
        for view,box in {'overview':(24,85,1210,536),'wrist':(933,124,300,188)}.items():
            x,y,w,h=box;source=Image.open(io.BytesIO(raw[view])).convert('RGB')
            im=ImageOps.contain(source,(w,h),Image.Resampling.LANCZOS)
            composed.paste(im,(x+(w-im.width)//2,y+(h-im.height)//2))
        d=ImageDraw.Draw(composed)
        d.rectangle((926,94,1240,318),outline=(81,150,133),width=3)
        d.text((937,101),'NATIVE WRIST CAMERA',font=self.fonts[16],fill=(174,213,194))
        d.text((24,12),'GAME2SIM / HOUSE FLIPPER 2',font=self.fonts[16],fill=(151,219,178))
        d.text((24,37),'Utility-room maintenance',font=self.fonts[30],fill=(240,243,233))
        model='KUKA-IIWA14-R820'
        d.text((680,22),f'{model} | {self.plan.upper()} | SEED {self.seed}',font=self.fonts[20],fill=(229,232,237))
        d.text((680,48),f'PHYSICAL {t:.2f}s | LIMIT {SIM_LIMIT}s | GAME {t/TIME_FACTOR:.1f}s',font=self.fonts[20],fill=(229,232,237))
        d.text((24,638),f'RUBBISH {len(state["trash"])}/3   STAINS {len(state["stains"])}/3   PAINTED {len(state["paint"])}/4   DUST {int(state["vacuum_physical"]["dust_cleaned"])}/1',font=self.fonts[20],fill=(227,231,235))
        d.text((24,672),f'ACTIVE COMMAND {state["action"]["tool"].upper()}    CLIENT FINISH {room.game.request.upper()}    VACUUM {str(state["vacuum_physical"]["motor_on"]).upper()}',font=self.fonts[20],fill=(149,184,201))
        suffix=' ACCEPTED' if terminal and state['source_score'] else (' REJECTED' if terminal else '')
        d.text((923,644),f'SCORE {state["benchmark_score"]}/100'+suffix,font=self.fonts[20],fill=(151,219,178))
        file=self.root/f'{self.index:05d}.jpg';composed.save(file,quality=88)
        row={'frame':file.name,'simulation_t':t,'overview_model_jpeg_sha256':sha(raw['overview']),
             'wrist_model_jpeg_sha256':sha(raw['wrist']),'composed_sha256':sha(file.read_bytes()),
             'soft_mesh_sha256':sha(json.dumps(state['soft_nodes'],sort_keys=True).encode()),'score':state['benchmark_score'],
             'held':hold,'events':sorted(event_names),'dust_cleaned':bool(state['vacuum_physical']['dust_cleaned']),'vacuum_on':bool(state['vacuum_physical']['motor_on']),'completed':bool(state['source_score'])}
        with self.manifest.open('a') as f:f.write(json.dumps(row)+'\n')
        self.prior=t;self.held=hold;self.index+=1
