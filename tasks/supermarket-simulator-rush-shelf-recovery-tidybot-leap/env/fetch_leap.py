"""Fetch only named MIT-licensed Menagerie robot assets at the pinned revision."""
from pathlib import Path
import subprocess
import tempfile
import shutil
COMMIT="75baad4273c9baa79bbafd158a96098831a96b3a"
ROOT=Path(__file__).resolve().parents[1] / "downloads"
MODELS={"stanford_tidybot":("tidybot","tidybot.xml"),"leap_hand":("leap","right_hand.xml")}
if __name__=="__main__":
    missing=[model for model,(dest,xml) in MODELS.items() if not (ROOT / dest / xml).is_file()]
    if missing:
        ROOT.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory() as directory:
            def git(*args):
                subprocess.run(["git","-C",directory,*args],check=True)
            git("init","-q")
            git("remote","add","origin","https://github.com/google-deepmind/mujoco_menagerie.git")
            git("sparse-checkout","set","--cone",*missing)
            git("fetch","--depth=1","--filter=blob:none","origin",COMMIT)
            git("checkout","--quiet","--detach","FETCH_HEAD")
            for model in missing:
                shutil.copytree(Path(directory)/model,ROOT/MODELS[model][0])
