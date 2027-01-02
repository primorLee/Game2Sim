"""Fetch and verify the exact published Apache-2.0 PAL TIAGo asset tree."""
from pathlib import Path
import hashlib,urllib.request
ROOT=Path(__file__).resolve().parents[1]/"downloads"/"tiago"
COMMIT="75baad4273c9baa79bbafd158a96098831a96b3a"
MANIFEST=Path(__file__).with_name("tiago-sha256.txt")
def main():
 n=0
 for line in MANIFEST.read_text().splitlines():
  if not line.strip():continue
  expected,relative=line.split(maxsplit=1);relative=relative.removeprefix("./");p=ROOT/relative
  if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:
   url=f"https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{COMMIT}/pal_tiago/{relative}"
   data=urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Game2Sim reproducibility"}),timeout=60).read()
   if hashlib.sha256(data).hexdigest()!=expected:raise ValueError("native asset digest mismatch: "+relative)
   p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  n+=1
 print("Verified",n,"pinned PAL TIAGo assets")
if __name__=="__main__":main()
