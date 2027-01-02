"""Fetch the exact upstream MIT-licensed TidyBot meshes; verify every byte."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib,json,urllib.request
TASK=Path(__file__).resolve().parents[1]
MANIFEST=json.loads((Path(__file__).resolve().parent/'robot_assets.json').read_text())
ROOT=TASK/'downloads/tidybot/assets'
def fetch(item):
 name,sha=item;p=ROOT/name
 if p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==sha:return
 url=f"https://raw.githubusercontent.com/{MANIFEST['repository']}/{MANIFEST['commit']}/{MANIFEST['path']}/{name}"
 q=urllib.request.Request(url,headers={"User-Agent":"Game2Sim-asset-reproducibility"})
 b=urllib.request.urlopen(q,timeout=60).read()
 if hashlib.sha256(b).hexdigest()!=sha:raise ValueError("mesh hash mismatch: "+name)
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
def main():
 with ThreadPoolExecutor(max_workers=6) as pool:list(pool.map(fetch,MANIFEST["files"].items()))
 print("Verified",len(MANIFEST["files"]),"native TidyBot meshes.")
if __name__=="__main__":main()

from functools import lru_cache
@lru_cache(maxsize=1)
def verify_local():
 for name,sha in MANIFEST['files'].items():
  p=ROOT/name
  if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=sha:raise ValueError('Missing or mismatched native robot mesh: '+name+'; run env/fetch_robot.py')
 return True
