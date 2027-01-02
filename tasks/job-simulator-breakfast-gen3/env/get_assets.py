"""Downloads what the scene needs and does not build: the robot and four scanned surfaces.

    python env/get_assets.py        from the task folder. It writes downloads/, about 19 MB

From MuJoCo Menagerie, at a fixed commit: the Kinova Gen3 arm with 7 joints, and the Allegro Hand V3 of Wonik
Robotics, right hand, the files that gen3.xml and right_hand.xml use, and their licenses.
Four colour maps of 1024 x 1024 from Poly Haven, CC0. Every file is checked against its SHA-256, and a file
that is there already with the right sum is kept. Needs Python 3.9 or later and nothing else.
"""

import hashlib
import sys
import urllib.request
from pathlib import Path

COMMIT = "75baad4273c9baa79bbafd158a96098831a96b3a"  # google-deepmind/mujoco_menagerie
SOURCE = f"https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{COMMIT}/"
INTO = Path(__file__).resolve().parent.parent / "downloads"

FILES = {
    "kinova_gen3/gen3.xml": "79153ac32eb26640f714e2c918a14cf2d96dfa402ea8449bed775ce1c5e43517",
    "kinova_gen3/LICENSE": "50ee431dbfbfcc53d976d3a5a2918e2fff4236f7f3c492d405e98a3f72106736",
    "kinova_gen3/assets/base_link.stl": "3e38517e653d58f4160cfdcee34c9dea983d8b3ecb8f2c147444f58235335260",
    "kinova_gen3/assets/bracelet_with_vision_link.stl": "8bb05e420a88532b4eee3948a0047fb8e7f341c3e5cc971d54e97e2aaffcf878",
    "kinova_gen3/assets/forearm_link.stl": "a00d96d2c7ec37e9fe4c5fb6d3fa2b4386dfd48fea5ac25632f4cb83b3505105",
    "kinova_gen3/assets/half_arm_1_link.stl": "8df461a71780d8e2d09104a507584424279d85173adf14867e359f7e58b3bba7",
    "kinova_gen3/assets/half_arm_2_link.stl": "8a9f38de21648804b3ab7076ec73726031f2ade7c95eb2541d070553e025407b",
    "kinova_gen3/assets/shoulder_link.stl": "a98e232e5197f09e9cd520e7a450c21bcec74bc49e2a19ce7cf86c5dc25f2e18",
    "kinova_gen3/assets/spherical_wrist_1_link.stl": "0b97a5e3b2de535344f8e8d4176d77f0cdb3455b235f35430fa0413208856e66",
    "kinova_gen3/assets/spherical_wrist_2_link.stl": "12271fb7d0ee78fb5642424cf5078be20f0476061e74203db964b674031ce879",
    "wonik_allegro/right_hand.xml": "cec3efe34be49c8220c23afdae0cfacbce10164a5bc7c34075b6668ee0a862a6",
    "wonik_allegro/LICENSE": "09c187439ecece8b00330e71eb988d3d30f29373c580dc31ab54200d0aa4deb4",
    "wonik_allegro/assets/base_link.stl": "4060e1ae52bca21367e15a1dfab16bc7c2e81849566631b7f55e2cf376b7bc85",
    "wonik_allegro/assets/link_0.0.stl": "32b90a6744d472a6ffaee02cbf32eb8a5600b1da0944e86aeb9f53503a9f8ac9",
    "wonik_allegro/assets/link_1.0.stl": "e3dfb35b6682f62f18ca6ed0b39cb94ff627b68e0e3373cf7212390574604680",
    "wonik_allegro/assets/link_2.0.stl": "9c98477c65b45f5a3de1df0e1b54281da2385f4eafd057d103ab40893771c2d0",
    "wonik_allegro/assets/link_3.0.stl": "fe333088176395aa7d8a913aa953d3cd649c4c77753224239b78b2c99e3e314c",
    "wonik_allegro/assets/link_3.0_tip.stl": "9c3fa04fea0dfa1257c8a1b02d2b7d982b0d985c1ddda1edf148827944835f39",
    "wonik_allegro/assets/link_12.0_right.stl": "c5418fc127311eefee1d8ee69dfcfde2157d038286900bee91608d2701b00f13",
    "wonik_allegro/assets/link_13.0.stl": "e906896afc078a12c9c377e3a2b07f375583d3b869581f9962030cabc888be29",
    "wonik_allegro/assets/link_14.0.stl": "a9e4983e4bff7fc7d868b4965c9865edb2669b946434095703766202b5de01ff",
    "wonik_allegro/assets/link_15.0.stl": "bf963adb775b79b27649f4f5dff4ced58ef676ce86cc677de49d3810382d11e0",
    "wonik_allegro/assets/link_15.0_tip.stl": "a7147c765d4b6d2eb16fa14bba2e8eceec4a750bc346260893ca02aca1fd7a63",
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
