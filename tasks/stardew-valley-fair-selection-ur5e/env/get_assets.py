"""Downloads what the scene needs and does not build: the robot and four scanned surfaces.

    python env/get_assets.py        from the task folder. It writes downloads/, about 47 MB

From MuJoCo Menagerie, at a fixed commit: the Universal Robots UR5e and the Robotiq 2F-85 gripper, the files
that ur5e.xml and 2f85.xml use, and their licenses. Four colour maps of 1024 x 1024 from Poly Haven, CC0.
Every file is checked against its SHA-256, and a file that is there already with the right sum is kept.
Needs Python 3.9 or later and nothing else.
"""

import hashlib
import sys
import urllib.request
from pathlib import Path

COMMIT = "75baad4273c9baa79bbafd158a96098831a96b3a"  # google-deepmind/mujoco_menagerie
SOURCE = f"https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{COMMIT}/"
INTO = Path(__file__).resolve().parent.parent / "downloads"

FILES = {
    "universal_robots_ur5e/ur5e.xml": "2311486b7d013caa5db76d0abe46b5b235642c7baf3b91fbb7dbd93048774fa5",
    "universal_robots_ur5e/LICENSE": "5ec71ccf66c8d03261448f2441a586765b97f2248c860a1ae19689fb1c45cee6",
    "universal_robots_ur5e/assets/base_0.obj": "9a3b21f1524baef6af8a52d7af90b6e94b79f7e3c2b04a0f6581f74d22291b0b",
    "universal_robots_ur5e/assets/base_1.obj": "cf7d54691a2c1eeda280955ebd6bd83c2dbecfc46fb53c10198f05d107511b50",
    "universal_robots_ur5e/assets/forearm_0.obj": "64c049a55149c2ab355594d52302b53d3e34da3677ceaa1917c427cde7743146",
    "universal_robots_ur5e/assets/forearm_1.obj": "a96fe203015cf532b193f414cd01268c7c36795e51a837dd33afd122334f81f2",
    "universal_robots_ur5e/assets/forearm_2.obj": "05b436505fc595aeab26675590c2b56b88a65b2d52d6352096fed9f07cb4c4ca",
    "universal_robots_ur5e/assets/forearm_3.obj": "fa31af19cfad7a765b62e8a2d5931cb014b88de84195a7850b4e5ee902112e9a",
    "universal_robots_ur5e/assets/shoulder_0.obj": "477387a7e7312782a6040484a3c2c2fcee33f40109f419076e31b6f6e1692c68",
    "universal_robots_ur5e/assets/shoulder_1.obj": "8537bba02804640ddf6e260f79fe66e895b3229ed3d44298a95e8e027eb5d435",
    "universal_robots_ur5e/assets/shoulder_2.obj": "291714518416bb8f0bafbf123867db011ecbf5146a05245ca5893ee8c57d4e21",
    "universal_robots_ur5e/assets/upperarm_0.obj": "14143d4f1175a7dbacc8e2f2f98f1cac5a2b2e238cd46cd03654d31f2610eb53",
    "universal_robots_ur5e/assets/upperarm_1.obj": "272899e927f4a32b7c25e34560ec70654c0346cc8ed1c616c0555f3f53b32d14",
    "universal_robots_ur5e/assets/upperarm_2.obj": "86c05350d60eb0e7e28a81b544267478b7db997baba41cef19088ebbeffecfa1",
    "universal_robots_ur5e/assets/upperarm_3.obj": "b257dab441e6fab64ea03b4b87029d8a96554ad1a513cce944d56acba0ad948a",
    "universal_robots_ur5e/assets/wrist1_0.obj": "7ef0c59b5c5d56a9902435c9a058b27d2a38c85fe2bae02d00a9284dd1f4d519",
    "universal_robots_ur5e/assets/wrist1_1.obj": "ee6d5c562e6becef94109b0543329080d285d1aef521a01ed98e18a5bf1e8684",
    "universal_robots_ur5e/assets/wrist1_2.obj": "88c66dc64f15391287147d50add37729a3f41dadd80b1f859cf2cb6d45daf32a",
    "universal_robots_ur5e/assets/wrist2_0.obj": "2ac2e2e39d8f7005bc3b3ab26cd61634be2e14930074615da5318b9ee7c569a8",
    "universal_robots_ur5e/assets/wrist2_1.obj": "a721d06dc61d3b3a8ec58c035c9e3358ed30d6991a72e077d8abf3c3c203b633",
    "universal_robots_ur5e/assets/wrist2_2.obj": "6df4335c8bd5e881fda2c224f770115ffe9ddd0cd321ebe3c0a4a310796f0987",
    "universal_robots_ur5e/assets/wrist3.obj": "0e51748f9c93bd66604360a5cf7e2e8a6e754550be64076333ff4fc19ec90c61",
    "robotiq_2f85/2f85.xml": "d48aca5f9151798ffd38111ce4e8b2081f3ec2d4f525161b33643451580010de",
    "robotiq_2f85/LICENSE": "3d5edd18d1e22a17666e9bb84270171ed5ac90b192d24e0177fd171708ea2316",
    "robotiq_2f85/assets/base.stl": "1c7b9f2bd92d705fc4e897c94e905973a3c05f406845e942229433deb7041453",
    "robotiq_2f85/assets/base_mount.stl": "87971dfdd6e5311b5a723e7b73c4701ebf5c2364df671500f30dfc1c53c8e61a",
    "robotiq_2f85/assets/coupler.stl": "d5ee95e62f8415bf5b6e503c831a958f5fc1990bf9b2865329ec38a28932727c",
    "robotiq_2f85/assets/driver.stl": "bbd6e868b1778bead60d2516c7ede581d7ad4e431744b1828757d6ea5129c112",
    "robotiq_2f85/assets/follower.stl": "633793332c081641ce200df27a40643cc293b29956e3cb5cb29cb811c33ef1c7",
    "robotiq_2f85/assets/pad.stl": "4af1fa8d9bb285abecbf5dfc88e74cb30f059a7a074c2030dc35e9ee4316019d",
    "robotiq_2f85/assets/silicone_pad.stl": "ca20c0fa61e6d3ce7b04bed25360e048e31dfd88ace04187aa6d9e8f4ca3fd0f",
    "robotiq_2f85/assets/spring_link.stl": "4fb74a8a0d76c0e471cf19fd48bc676fd5b19123798e7a39eb6aa56869354283",
}


# Poly Haven, CC0 (https://polyhaven.com/license): the colour map of each surface, 1k, PNG
SURFACES = "https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/{0}/{0}_diff_1k.png"
TEXTURES = Path(__file__).resolve().parent.parent / "downloads" / "textures"
SCANS = {
    "kitchen_wood": "e8cd4c39c7a173eb8147a29b33eff879d01298102f4000da8ed1def504ecc716",
    "floor_tiles_06": "8837017e1bb1ede8aba5b3db83adcf96d7f73c2094ed2e31528f2aa4f1e12a28",
    "long_white_tiles": "258db3984486694ebd00db64f78fd380ab380259a4815763865b1fcb05dde2cf",
    "plastered_wall_04": "4642bb91e448e0653808a115f53702aa24d4894f07a3e84a7060b4e554a67b21",
}


def fetch(url, path, want):
    """Downloads url to path unless path holds the right file already. Returns 1 if it downloaded."""
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == want:
        return 0
    with urllib.request.urlopen(url, timeout=120) as answer:
        data = answer.read()
    got = hashlib.sha256(data).hexdigest()
    if got != want:
        sys.exit(f"{url}: SHA-256 is {got}, expected {want}. Nothing was written for it")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return 1


def main():
    fetched = sum(fetch(SOURCE + name, INTO / name, want) for name, want in FILES.items())
    fetched += sum(fetch(SURFACES.format(name), TEXTURES / f"{name}.png", want) for name, want in SCANS.items())
    print(f"{len(FILES) + len(SCANS)} files in downloads, {fetched} downloaded now")


if __name__ == "__main__":
    main()
