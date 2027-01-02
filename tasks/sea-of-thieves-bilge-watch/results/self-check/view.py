"""Compose the geometry for the first seed without opening render products.

Run on the trusted task checkout with Isaac Sim Python from a task folder.
Load the constructor's scene code using the same USD libraries. Use a fresh
stage and skip renderer startup. This inspects composition, not pixels.
"""
from pathlib import Path
import runpy
import sys
import tempfile

dest=Path(sys.argv[1]).resolve()
del sys.argv[1:]
sys.path.insert(0, str(Path.cwd()))
from env.kit import boot
boot()
from physics import dump
from env.rules import layout
src=Path("cameras.py").read_text()
src=src.replace("import omni.usd", "from pxr import Usd").replace("import omni.replicator.core as rep", "")
src=src.replace('Path(__file__).resolve().parent / "assets"', 'Path.cwd() / "assets"')
src=(src[:src.index('        ctx = omni.usd.get_context()')]
     + '        s = self.stage = Usd.Stage.CreateInMemory()\n'
     + src.split('        s = ctx.get_stage()\n', 1)[1])
a=src.index('        for _ in range(14):')
src=src[:a]+ ('\n'+src[src.index("    def arrange("):src.index("    def draw(")] if '    def arrange(' in src else '')
with tempfile.TemporaryDirectory() as d:
    f=Path(d)/"geometry.py"
    f.write_text(src)
    view=runpy.run_path(str(f))['Cameras'](None,{})
    if hasattr(view, 'arrange'):
        view.arrange(layout(40000))
    dump(view.stage, "camera", dest)
