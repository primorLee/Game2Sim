import hashlib
from pathlib import Path


def verify():
    assets = Path(__file__).resolve().parent / "assets"
    for line in (assets / "manifest.tsv").read_text().splitlines():
        name, expected, _ = line.split()
        dest = assets / "meshes" / name
        data = dest.read_bytes()
        if hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() != expected:
            raise ValueError(name)
    print("21 H1 meshes checked")


if __name__ == "__main__":
    verify()
