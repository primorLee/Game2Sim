"""Fetch official PAL TIAGo native model files at pinned Menagerie revision."""
from pathlib import Path
import hashlib
import urllib.request
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/"downloads/tiago"
REV="75baad4273c9baa79bbafd158a96098831a96b3a"
for line in (ROOT/"ROBOT-ASSETS-SHA256SUMS.txt").read_text().splitlines():
    digest,name=line.split(maxsplit=1); name=name.strip().lstrip("./"); p=DEST/name
    if p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==digest: continue
    p.parent.mkdir(parents=True,exist_ok=True)
    data=urllib.request.urlopen(f"https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{REV}/pal_tiago/{name}",timeout=60).read()
    if hashlib.sha256(data).hexdigest()!=digest:raise RuntimeError(f"Wrong digest: {name}")
    p.write_bytes(data)
