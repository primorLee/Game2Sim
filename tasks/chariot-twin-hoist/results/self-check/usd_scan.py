"""Inspect composed geometry with no render products. Run in one task directory."""
from pathlib import Path
import sys, tempfile, runpy
dest = Path(sys.argv[1])
del sys.argv[1:]
sys.path.insert(0, str(Path.cwd()))
from env.kit import boot
boot()
from scene_probe import dump
from env.layout import layout
source = Path("cameras.py").read_text()
source = source.replace('import omni.usd', 'from pxr import Usd').replace('import omni.replicator.core as rep', '')
source = source.replace('Path(__file__).resolve().parent / "assets"', 'Path.cwd() / "assets"')
source = source[:source.index('        ctx = omni.usd.get_context()')] + '        s = self.s = Usd.Stage.CreateInMemory()\n' + source[source.index('        cache = Path(self.tmp.name)'):]
source = source[:source.index('        for _ in range(14):')] + '\n' + source[source.index('    def arrange('):source.index('    def draw(')]
with tempfile.TemporaryDirectory() as d:
    entry = Path(d) / "geometry.py"
    entry.write_text(source)
    cam = runpy.run_path(str(entry))['Cameras'](None, {})
    cam.arrange(layout(52000))
    dump(cam.s, "camera", dest)
    cam.tmp.cleanup()
