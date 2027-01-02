"""Truth-only UI band enrichment; no changes to native scene/camera rendering."""
import io,math
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont,ImageChops
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
@lru_cache(maxsize=16)
def font(n):return ImageFont.truetype(FONT,n)
def encode_hud(image,meta,deadline,factor,terminal):
    original=image.convert('RGB')
    im=original.copy();d=ImageDraw.Draw(im)
    t=meta['t'];left=max(0.,(deadline-t)/factor)
    held=', '.join(meta['held']) if meta['held'] else 'nothing'
    # Top band does not overlap actual overview/wrist camera (y starts 85).
    d.rectangle((680,70,1279,84),fill=(26,32,31))
    d.text((683,70),f'GAME TIME LEFT {left:.1f}s  |  VACUUM {str(meta["vacuum_on"]).upper()}  |  HELD {held.upper()}',font=font(12),fill=(225,233,227))
    if terminal:
        d.rectangle((0,622,1279,719),fill=(18,27,25))
        color=(131,224,167) if meta['completed'] else (250,180,91)
        d.text((22,628),'LEVEL WON' if meta['completed'] else 'LEVEL LOST',font=font(27),fill=color)
        d.text((785,630),f'SCORE {meta["score"]}/100  |  TIME {t/factor:.1f}s',font=font(21),fill=color)
        reason={
            'work_order_completed':'Requested finish and all required goals complete.',
            'wrong_finish_submission':'Submitted the wrong client finish.',
            'incomplete_submission':'Submitted with unfinished required goals.',
            'timeout':'Simulation time limit reached.',
        }.get(meta['terminal_reason'],meta['terminal_reason'].replace('_',' '))
        assert reason,'Actual source terminal reason required'
        d.text((24,670),reason,font=font(19),fill=(239,245,237))
        d.text((24,699),f'RUBBISH {meta["trash"]}/3  |  STAINS {meta["stains"]}/3  |  PAINTED {meta["paint"]}/4  |  DUST {int(meta["dust_cleaned"])}/1',font=font(14),fill=(225,233,227))
    else:
        d.rectangle((0,698,1279,719),fill=(26,32,31))
        d.text((24,700),f'HELD {held.upper()}  |  GAME TIME {t/factor:.1f}s  |  TIME LEFT {left:.1f}s  |  VACUUM {str(meta["vacuum_on"]).upper()}',font=font(13),fill=(174,213,194))
    assert ImageChops.difference(original.crop((0,85,1280,622)),im.crop((0,85,1280,622))).getbbox() is None
    dst=io.BytesIO();im.save(dst,'JPEG',quality=94,subsampling=0)
    return dst.getvalue()
def durations(captures,rate,fps=24):
    elapsed=0.;previous=0;counts=[]
    for i,row in enumerate(captures):
        dt=max(1/fps,(captures[i+1]['simulation_t']-row['simulation_t'])/rate) if i+1<len(captures) else 1.5
        elapsed+=dt;n=max(previous+1,round(elapsed*fps))
        counts.append(n-previous);previous=n
    return counts
