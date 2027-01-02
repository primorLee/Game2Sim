"""From a task folder, render a seed-zero player recording with its actual plan label.
python results/models/render.py playA /path/to/playA-0.npz /path/to/output
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
import film
tag,source,target=sys.argv[1:]
assert tag in ('playA','playB')
film.out=Path(target)
film.out.mkdir(parents=True,exist_ok=True)
original=film.label
def title(im,x,y,text,*args,**kw):
    if text.startswith('HUSKY   /'):
        text='HUSKY   /   PINE HOMESTEAD   /   '+tag.upper()
    if text=='Checking the structure' and ended[0]=='incomplete':text='Inspection failed'
    original(im,x,y,text,*args,**kw)
ended=['']
meter=film.meter
def readout(events):
    ended[0]=events[-1]['event'] if events else ''
    return meter(events)
film.meter=readout
film.label=title
film.make(tag,source=source)
