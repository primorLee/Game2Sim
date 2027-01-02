"""Copies what the scene needs of the TidyBot from a checkout of MuJoCo Menagerie: python pilot/pack_tidybot.py <menagerie folder>

Shapes, weights, joints and limits stay as published. Only the folders of the meshes are flattened, so that the
files can be handed to the simulator as bytes.
"""
import re
import shutil
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(__file__).resolve().parent.parent / "env" / "tidybot"
out.mkdir(exist_ok=True)
text = (src / "stanford_tidybot" / "tidybot.xml").read_text(encoding="utf-8")


def flat(m):
    line, folder, name = m.group(0), m.group(1), m.group(2)
    shutil.copy(src / "stanford_tidybot" / "assets" / folder / f"{name}.stl", out / f"{folder}_{name}.stl")
    line = line.replace(f"{folder}/{name}.stl", f"{folder}_{name}.stl")
    return line if "name=" in line else line.replace("<mesh ", f'<mesh name="{name}" ')


text = re.sub(r'<mesh [^>]*file="(\w+)/(\w+)\.stl"/>', flat, text)
(out / "tidybot.xml").write_text(text, encoding="utf-8", newline="\n")
for folder in ("stanford_tidybot", "kinova_gen3", "robotiq_2f85"):
    shutil.copy(src / folder / "LICENSE", out / f"LICENSE-{folder}")
print(sum(p.stat().st_size for p in out.iterdir()) / 1e6, "MB")
