"""Fetch the Apache-2.0 official Stretch 3 asset tree at a pinned commit."""
from pathlib import Path
import subprocess
import tempfile
import shutil

COMMIT="75baad4273c9baa79bbafd158a96098831a96b3a"
dest=Path(__file__).resolve().parents[1]/"downloads"/"stretch3"
if not (dest/"stretch.xml").exists():
    with tempfile.TemporaryDirectory() as path:
        subprocess.run(["git","init",path],check=True)
        subprocess.run(["git","-C",path,"remote","add","origin","https://github.com/google-deepmind/mujoco_menagerie.git"],check=True)
        subprocess.run(["git","-C",path,"sparse-checkout","init","--cone"],check=True)
        subprocess.run(["git","-C",path,"sparse-checkout","set","hello_robot_stretch_3"],check=True)
        subprocess.run(["git","-C",path,"fetch","--depth=1","--filter=blob:none","origin",COMMIT],check=True)
        subprocess.run(["git","-C",path,"checkout","--detach","FETCH_HEAD"],check=True)
        shutil.copytree(Path(path)/"hello_robot_stretch_3",dest)
