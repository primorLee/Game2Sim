import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
rng = np.random.default_rng(7)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "tex")
os.makedirs(OUT, exist_ok=True)
def save(name, arr):
    Image.fromarray(np.clip(arr,0,255).astype(np.uint8)).save(os.path.join(OUT, name))
def noise(h, w, s): return rng.normal(0, s, (h, w, 1))
S = 512
# asphalt
a = np.full((S,S,3), (48,48,52), float) + noise(S,S,7)
a += (rng.random((S,S,1)) > 0.985) * rng.integers(20, 45, (S,S,1))
a = np.array(Image.fromarray(np.clip(a,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)), float) + noise(S,S,3)
save("asphalt.png", a)
# concrete wall
c = np.full((S,S,3), (146,143,136), float) + noise(S,S,5)
for _ in range(14):
    x = rng.integers(0,S); w = rng.integers(3,14); c[:, max(0,x-w):x+w] -= rng.uniform(6,16)
c = np.array(Image.fromarray(np.clip(c,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0)), float)
save("concrete.png", c)
# brick
b = np.full((S,S,3), (168,160,148), float)
rows, cols = 8, 4
bh, bw = S//rows, S//cols
for r in range(rows):
    off = (bw//2) if r % 2 else 0
    for k in range(-1, cols+1):
        x0 = k*bw + off + 4; x1 = (k+1)*bw + off - 4
        y0 = r*bh + 4; y1 = (r+1)*bh - 4
        col = np.array([128,64,50]) + rng.integers(-16, 16, 3)
        xs, xe = max(0,x0), min(S,x1)
        if xe > xs: b[y0:y1, xs:xe] = col
b += noise(S,S,6)
save("brick.png", b)
# wood planks
w = np.full((S,S,3), (156,116,74), float) + noise(S,S,5)
for r in range(6):
    y0 = r*S//6
    w[y0:y0+4] -= 60
    for _ in range(6):
        y = y0 + rng.integers(8, S//6-8); w[y:y+2] -= 18
save("wood.png", w)
# metal (van paint)
m = np.full((S,S,3), (176,182,188), float) + noise(S,S,3)
for _ in range(30):
    y = rng.integers(0,S); x = rng.integers(0,S); m[y:y+1, x:x+rng.integers(30,140)] += 14
save("metal.png", m)
# sidewalk tiles
sw = np.full((S,S,3), (158,156,150), float) + noise(S,S,4)
for k in range(0, S, S//4):
    sw[k:k+3, :] -= 45; sw[:, k:k+3] -= 45
save("sidewalk.png", sw)
# crate wood slats
cr = np.full((S,S,3), (172,132,86), float) + noise(S,S,4)
for r in range(5):
    y0 = r*S//5
    cr[y0:y0+10] = (96,66,40)
    cr[y0+10:y0+16] += 12
cr[:14] = (110,76,46); cr[-14:] = (110,76,46); cr[:, :14] = (110,76,46); cr[:, -14:] = (110,76,46)
save("crate.png", cr)
# sign: LUCKY MART
def sign(name, text, bg, fg, sub=None, w=512, h=128):
    im = Image.new("RGB", (w, h), bg); d = ImageDraw.Draw(im)
    try: f = ImageFont.truetype("arialbd.ttf", int(h*0.52)); fs = ImageFont.truetype("arialbd.ttf", int(h*0.22))
    except Exception: f = fs = ImageFont.load_default()
    tb = d.textbbox((0,0), text, font=f); d.text(((w-(tb[2]-tb[0]))/2, h*0.12), text, font=f, fill=fg)
    if sub:
        sb = d.textbbox((0,0), sub, font=fs); d.text(((w-(sb[2]-sb[0]))/2, h*0.70), sub, font=fs, fill=fg)
    d.rectangle([2,2,w-3,h-3], outline=fg, width=4)
    a = np.array(im, float) + noise(h, w, 4)
    save(name, a)
sign("sign_mart.png", "LUCKY MART", (16,64,44), (240,236,220), "OPEN 24H")
sign("sign_drop.png", "DROP-OFF", (222,176,28), (26,26,26), w=384, h=128)
print("textures:", sorted(os.listdir(OUT)))

