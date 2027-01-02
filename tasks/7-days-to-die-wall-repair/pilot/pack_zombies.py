"""Writes env/zombies from the files of MakeHuman, all CC0: the base mesh, its targets, rig, weights, and the pack of system assets.

    python -I pilot/pack_zombies.py <folder with base.obj, default.mhskel, default_weights.mhw, targets/, and the unpacked assets>

A zombie is a person of MakeHuman of some age and build, in clothes of MakeHuman, with skin and cloth stained by this code.
The places are in meters, x ahead, y to the left, z up, and the feet on the ground.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

FROM, TO = Path(sys.argv[1]), Path(__file__).resolve().parent.parent / "env" / "zombies"
BONES = ("pelvis", "chest", "head", "upperarm.L", "lowerarm.L", "hand.L", "upperarm.R", "lowerarm.R", "hand.R", "thigh.L", "shin.L", "foot.L", "thigh.R", "shin.R", "foot.R")
MAP = {"root": "pelvis", "spine05": "pelvis", "pelvis.": "pelvis", "spine04": "chest", "spine03": "chest", "spine02": "chest", "spine01": "chest", "breast.": "chest", "clavicle.": "chest", "shoulder01.": "chest",
       "upperarm01.": "upperarm.", "upperarm02.": "upperarm.", "lowerarm01.": "lowerarm.", "lowerarm02.": "lowerarm.", "wrist.": "hand.", "metacarpal": "hand.", "finger": "hand.",
       "upperleg01.": "thigh.", "upperleg02.": "thigh.", "lowerleg01.": "shin.", "lowerleg02.": "shin.", "foot.": "foot.", "toe": "foot."}
# name: targets with weights, skin, clothes, hair, strength of the stains
M, E = "macrodetails/", "expression/units/caucasian/"
GAUNT = {"cheek/l-cheek-volume-decr": .9, "cheek/r-cheek-volume-decr": .9, "cheek/l-cheek-inner-decr": .6, "cheek/r-cheek-inner-decr": .6, E + "mouth-open": .75, E + "eyebrows-left-down": .8, E + "eyebrows-right-down": .8, E + "mouth-retraction": .4}
KINDS = {
    "worker": ({M + "caucasian-male-old": 1, M + "universal-male-old-averagemuscle-minweight": 1, **GAUNT}, "old_caucasian_male", ("male_worksuit01", "shoes02"), "short02", 1.0),
    "woman": ({M + "caucasian-female-old": .6, M + "caucasian-female-young": .4, M + "universal-female-old-minmuscle-minweight": .6, M + "universal-female-young-minmuscle-minweight": .4, **GAUNT}, "old_caucasian_female", ("female_casualsuit01", "shoes04"), "bob02", 1.0),
    "heavy": ({M + "caucasian-male-young": .5, M + "caucasian-male-old": .5, M + "universal-male-old-averagemuscle-maxweight": .5, M + "universal-male-young-averagemuscle-maxweight": .5, **GAUNT}, "middleage_caucasian_male", ("male_casualsuit04", "shoes05"), None, 1.0),
    "thin": ({M + "african-male-old": .5, M + "african-male-young": .5, M + "universal-male-old-minmuscle-minweight": .5, M + "universal-male-young-minmuscle-minweight": .5, **GAUNT}, "old_african_male", ("male_casualsuit02", "shoes01"), "short04", 1.0),
}


def obj(path):
    """Places, places in the picture, and faces as triples of (vertex, picture vertex), with the group of each face."""
    v, t, f, g, group = [], [], [], [], ""
    for line in open(path, encoding="utf-8", errors="replace"):
        w = line.split()
        if not w:
            continue
        if w[0] == "v":
            v.append([float(q) for q in w[1:4]])
        elif w[0] == "vt":
            t.append([float(q) for q in w[1:3]])
        elif w[0] == "g":
            group = w[1] if len(w) > 1 else ""
        elif w[0] == "f":
            c = [(int(q.split("/")[0]) - 1, int(q.split("/")[1]) - 1 if "/" in q and q.split("/")[1] else 0) for q in w[1:]]
            for k in range(1, len(c) - 1):
                f.append((c[0], c[k], c[k + 1]))
                g.append(group)
    return np.array(v), np.array(t) if t else np.zeros((1, 2)), np.array(f), np.array(g)


def proxy(path):
    """How a piece of clothing hangs on the body: three vertices of the body, their weights, an offset for every vertex, and which vertices of the body it hides."""
    near, weight, off, scale, hide, part = [], [], [], {}, set(), ""
    for line in open(path, encoding="utf-8", errors="replace"):
        w = line.split("#")[0].split()
        if not w:
            continue
        if w[0] in ("x_scale", "y_scale", "z_scale"):
            scale[w[0][0]] = (int(w[1]), int(w[2]), float(w[3]))
        elif w[0] in ("verts", "delete_verts", "weights"):
            part = w[0]
        elif part == "verts" and re.match(r"^\d+$", w[0]):
            if len(w) == 1:
                near.append([int(w[0])] * 3); weight.append([1, 0, 0]); off.append([0, 0, 0])
            else:
                near.append([int(q) for q in w[:3]]); weight.append([float(q) for q in w[3:6]]); off.append([float(q) for q in w[6:9]] if len(w) > 8 else [0, 0, 0])
        elif part == "delete_verts":
            q, k = [x for x in w], 0
            while k < len(q):
                if k + 2 < len(q) and q[k + 1] == "-":
                    hide.update(range(int(q[k]), int(q[k + 2]) + 1)); k += 3
                else:
                    hide.add(int(q[k])); k += 1
    return np.array(near), np.array(weight), np.array(off), scale, hide


def target(name):
    rows = [line.split() for line in open(FROM / "targets" / (name.replace("/", "_") + ".target"), encoding="utf-8") if line.strip() and line[0] != "#"]
    return np.array([int(r[0]) for r in rows]), np.array([[float(q) for q in r[1:4]] for r in rows])


def noise(size, cells, rng, octaves=4):
    out, total = np.zeros((size, size)), 0
    for o in range(octaves):
        n = cells * 2 ** o
        small = Image.fromarray((rng.random((n, n)) * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)
        out += np.asarray(small, float) / 255 / 2 ** o
        total += 1 / 2 ** o
    return out / total


def stained(path, size, rng, flesh, wounds=()):
    """A picture of skin or cloth, dirty and old. `wounds` are places in the picture where old blood is."""
    a = np.asarray(Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS), float) / 255
    grey = a @ np.array([.3, .59, .11])
    patch, fine, dirt = noise(size, 6, rng), noise(size, 40, rng), noise(size, 22, rng, 6)
    if flesh:
        a = .42 * a + .58 * grey[..., None] * np.array([.86, 1.0, .82])  # grey and green, little blood in it
        a *= (.50 + .50 * patch)[..., None]
        veins = np.exp(-((noise(size, 14, rng, 3) - .5) / .012) ** 2)
        a = a * (1 - .35 * veins[..., None]) + .35 * veins[..., None] * np.array([.16, .17, .20])
    else:
        a = .40 * a + .60 * grey[..., None] * np.array([1.05, 1.0, .88])
        a = .95 * a / (.60 + a)  # no cloth is white any more
        a *= (.62 + .34 * noise(size, 150, rng, 2) + .16 * (fine - .5))[..., None]
    mud = np.clip((dirt - .52) * 4, 0, 1)[..., None] * (.35 if flesh else .50)
    a = a * (1 - mud) + mud * np.array([.17, .125, .08]) * (.6 + .8 * fine[..., None])
    blood = np.clip((noise(size, 16, rng, 6) - .735) * 30, 0, 1)
    yy, xx = np.mgrid[0:size, 0:size] / size
    for u, v, r in wounds:
        far = np.hypot(xx - u, yy - (1 - v)) / r + 1.1 * (fine - .5)
        blood = np.maximum(blood, np.clip((1.0 - far) * 3, 0, 1))
    blood = blood[..., None] * .70
    a = a * (1 - blood) + blood * np.array([.15, .022, .016]) * (.5 + fine[..., None])
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def main():
    base, tex, faces, groups = obj(FROM / "base.obj")
    rig = json.loads((FROM / "default.mhskel").read_text(encoding="utf-8"))
    given = json.loads((FROM / "default_weights.mhw").read_text(encoding="utf-8"))["weights"]
    weight = np.zeros((len(base), len(BONES)))
    for bone, pairs in given.items():
        to = next((b + bone[-1] if b.endswith(".") else b for a, b in MAP.items() if bone.startswith(a)), "head")
        for k, w in pairs:
            weight[int(k), BONES.index(to)] += w
    weight[weight.sum(1) < 1e-6, 0] = 1
    weight /= weight.sum(1, keepdims=True)
    joint = {"pelvis": "root", "chest": "spine04", "head": "neck01", **{f"{a}.{s}": f"{b}.{s}" for s in "LR" for a, b in
             (("upperarm", "upperarm01"), ("lowerarm", "lowerarm01"), ("hand", "wrist"), ("thigh", "upperleg01"), ("shin", "lowerleg01"), ("foot", "foot"))}}
    TO.mkdir(exist_ok=True)
    about = {}
    for name, (targets, skin, clothes, hair, _) in KINDS.items():
        rng, v = np.random.default_rng(len(name) * 7 + 3), base.copy()
        for t, w in targets.items():
            k, move = target(t)
            v[k] += w * move
        floor = v[faces[groups == "body"].reshape(-1, 2)[:, 0], 1].min()
        meters = lambda p: np.stack([p[..., 2], p[..., 0], p[..., 1] - floor], -1) * .1
        where = {b: meters(np.mean(v[rig["joints"][rig["bones"][joint[b]]["head"]]], 0)) for b in BONES}
        ends = {f"{a}.{s}": meters(np.mean(v[rig["joints"][rig["bones"][f"{b}.{s}"]["tail"]]], 0)) for s in "LR" for a, b in (("hand", "finger3-3"), ("foot", "toe2-1"))}
        hidden, parts, low = set(), {}, 0.0

        def part(key, p, t, f, w):
            """Splits the vertices where the picture has a seam, and keeps what is used."""
            pair, back = np.unique(f.reshape(-1, 2), axis=0, return_inverse=True)
            parts[key] = {"v": meters(p[pair[:, 0]]).astype(np.float32), "t": np.stack([t[pair[:, 1], 0], t[pair[:, 1], 1]], 1).astype(np.float32), "f": back.reshape(-1, 3).astype(np.int32), "w": w[pair[:, 0]].astype(np.float32)}

        hung = [("clothes", c) for c in clothes] + ([("hair", hair)] if hair else []) + [("teeth", "teeth_base")]
        for folder, item in hung:
            path = FROM / folder / item
            near, share, off, scale, hide = proxy(next(path.glob("*.mhclo")))
            cv, ct, cf, _ = obj(next(path.glob("*.obj")))
            size = np.array([abs(v[scale[q][0], i] - v[scale[q][1], i]) / scale[q][2] if q in scale else 1 for i, q in enumerate("xyz")])
            p = (v[near] * share[..., None]).sum(1) + off * size
            if folder == "clothes":
                hidden |= hide
            w = (weight[near] * share[..., None]).sum(1)
            w = np.clip(w, 0, None)
            part(item, p, ct, cf, w / w.sum(1, keepdims=True))
            look = [q for q in path.glob("*.png") if not q.stem.endswith(("_normal", "_ao"))]
            if folder == "clothes":
                c = ct[rng.integers(len(ct), size=5)]
                stained(look[0], 1024, rng, False, [(a, b, rng.uniform(.03, .08)) for a, b in c]).save(TO / f"{name}_{item}.jpg", quality=88)
                bump = [q for q in path.glob("*_normal.png")]
                if bump:
                    Image.open(bump[0]).convert("RGB").resize((1024, 1024), Image.LANCZOS).save(TO / f"{name}_{item}_normal.jpg", quality=85)
            elif folder == "hair":
                a = np.asarray(Image.open(look[0]).convert("RGBA").resize((512, 512), Image.LANCZOS), float)
                grey = a[..., :3].mean(-1, keepdims=True)
                solid = a[..., 3:] / 255
                Image.fromarray(np.clip((.4 * a[..., :3] + .6 * grey) * (70 / max(float(grey[a[..., 3] > 128].mean()), 70)) * (.55 + .35 * solid) + 4, 0, 255).astype(np.uint8)).save(TO / f"{name}_{item}.jpg", quality=88)
                q = parts[item]  # locks that are mostly air in the picture are left out, since a skin here has no transparency
                u = np.clip((q["t"][q["f"]].mean(1) % 1 * 512).astype(int), 0, 511)
                corner = np.clip((q["t"][q["f"]] % 1 * 512).astype(int), 0, 511)
                full = (a[511 - u[:, 1], u[:, 0], 3] + a[511 - corner[..., 1], corner[..., 0], 3].sum(1)) / 4
                q["f"] = q["f"][full > 120]
            else:
                a = np.asarray(Image.open(look[0]).convert("RGB").resize((256, 256), Image.LANCZOS), float) * np.array([.62, .50, .34])
                Image.fromarray(a.astype(np.uint8)).save(TO / f"{name}_{item}.jpg", quality=88)
        keep = (groups == "body") & ~np.isin(faces[:, :, 0], list(hidden)).all(1)
        part("skin", v, tex, faces[keep], weight)
        for side in "lr":  # the eyes are balls in the base mesh
            part(f"eye_{side}", v, tex, faces[groups == f"helper-{side}-eye"], weight)
        mouth = np.array([v[k] for k in rig["joints"][rig["bones"]["jaw"]["tail"]]]).mean(0)
        body = np.unique(faces[groups == "body"].reshape(-1, 2), axis=0)
        close = body[np.argsort(((v[body[:, 0]] - mouth) ** 2).sum(1))[:60]]
        u = np.median(tex[close[:, 1]], 0)
        hand = [np.median(tex[body[np.argsort(((v[body[:, 0]] - np.mean(v[rig["joints"][rig["bones"][f"finger3-1.{s}"]["head"]]], 0)) ** 2).sum(1))[:20]][:, 1]], 0) for s in "LR"]
        stained(next((FROM / "skins" / skin).glob("*.png")), 1024, rng, True, [(*u, .05), (*hand[0], .05), (*hand[1], .05)]).save(TO / f"{name}_skin.jpg", quality=90)
        np.savez_compressed(TO / f"{name}.npz", **{f"{key}:{k}": a for key, q in parts.items() for k, a in q.items()})
        about[name] = {"joints": {b: where[b].round(4).tolist() for b in BONES}, "ends": {b: p.round(4).tolist() for b, p in ends.items()}, "parts": list(parts), "high": round(float(meters(v[faces[keep].reshape(-1, 2)[:, 0]])[:, 2].max()), 3),
                       "sole": round(float(min(q["v"][:, 2].min() for q in parts.values())), 4)}
        print(name, about[name]["high"], about[name]["sole"], {k: len(q["v"]) for k, q in parts.items()}, where["upperarm.L"].round(2), where["hand.L"].round(2), where["thigh.L"].round(2), where["foot.L"].round(2), ends["foot.L"].round(2))
    (TO / "zombies.json").write_text(json.dumps(about, indent=1), encoding="utf-8")


main()
