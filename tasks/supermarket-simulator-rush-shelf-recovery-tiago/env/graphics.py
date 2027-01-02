"""Original procedurally drawn grocery labels, finishes and signage."""
from functools import lru_cache
from io import BytesIO
import random
from PIL import Image, ImageDraw, ImageFont

BRAND=("RED CEDAR","FIELD PANTRY","SUN SQUARE","GARDEN STOCK","BLUE HARBOR","PURPLE MILL")
GOODS=("TOMATO SOUP","OAT FLAKES","PASTA CUTS","GREEN TEA","SEA SALT","COCOA MIX")
INK=((156,35,42),(173,85,26),(160,113,12),(42,113,69),(40,102,149),(105,62,133))


def png(img):
    stream=BytesIO()
    img.save(stream,format="PNG",compress_level=3)
    return stream.getvalue()


def font(size):
    return ImageFont.load_default(size=size)


def textcenter(draw,xy,content,size,color):
    draw.text(xy,content,font=font(size),fill=color,anchor="mm",stroke_width=0)


def food_face(i):
    ink=INK[i]
    cream=(247,239,218)
    img=Image.new("RGB",(160,160),cream)
    d=ImageDraw.Draw(img)
    d.rectangle((0,0,159,40),fill=ink)
    d.rectangle((0,125,159,159),fill=ink)
    d.rectangle((4,46,155,48),fill=ink)
    d.rectangle((4,119,155,121),fill=ink)
    textcenter(d,(80,19),BRAND[i],18,cream)
    textcenter(d,(80,65),GOODS[i],18,(38,45,47))
    d.ellipse((59,77,101,117),outline=ink,width=3)
    for j in range(4):
        xx=68+(j%2)*14
        yy=84+(j//2)*13
        d.ellipse((xx,yy,xx+9,yy+8),fill=ink)
    textcenter(d,(80,140),"PANTRY    95 g",15,cream)
    return img


def label(i):
    img=Image.new("RGB",(160,160),INK[i])
    d=ImageDraw.Draw(img)
    d.rounded_rectangle((5,5,154,154),radius=8,fill=(247,244,229))
    d.rectangle((10,10,149,40),fill=INK[i])
    textcenter(d,(80,25),f"SKU {i+1:02d}",18,(255,255,250))
    textcenter(d,(80,66),GOODS[i],17,(24,35,38))
    textcenter(d,(80,96),f"{3+(i%3)}.{99-i*3:02d}",23,(24,35,38))
    for k in range(i+1):
        d.rectangle((36+15*k,125,42+15*k,143),fill=INK[i])
    return img


def sign(title, subtitle, tone=(24,67,71)):
    img=Image.new("RGB",(160,160),tone)
    d=ImageDraw.Draw(img)
    d.rectangle((5,5,154,154),outline=(200,221,214),width=3)
    textcenter(d,(80,63),title,21,(246,250,242))
    textcenter(d,(80,99),subtitle,13,(213,226,217))
    return img


def ascii_cube(img):
    out=Image.new("RGB",(480,320))
    for j in range(6):
        out.paste(img,(160*(j%3),160*(j//3)))
    return png(out)


def tile_texture():
    img=Image.new("RGB",(256,256),(145,149,142))
    d=ImageDraw.Draw(img)
    rng=random.Random(79)
    for tile in range(4):
        x,y=(tile%2)*128,(tile//2)*128
        base=(172+2*tile,171+tile,158+2*tile)
        d.rectangle((x+2,y+2,x+125,y+125),fill=base)
        for _ in range(570):
            loc=(x+rng.randint(4,123),y+rng.randint(4,123))
            tone=rng.randint(-17,15)
            d.point(loc,fill=tuple(v+tone for v in base))
        for _ in range(5):
            sx,sy=(x+rng.randint(12,112),y+rng.randint(8,119))
            d.line((sx,sy,sx+rng.randint(2,11),sy+rng.randint(-2,2)),
                   fill=tuple(v-12 for v in base))
    return png(img)


def finish(name):
    """Seeded, original textured laminate/wall/metal; neither scanned nor PBR."""
    tones={"laminate":(76,95,89),"painted_wall":(188,187,173),
           "powder_coat":(94,109,104),"rubber_mat":(43,50,47)}
    base=tones[name]
    rng=random.Random(name)
    im=Image.new("RGB",(256,256),base); d=ImageDraw.Draw(im)
    for _ in range(8100):
        x,y=rng.randrange(256),rng.randrange(256)
        v=rng.randint(-14,13)
        d.point((x,y),fill=tuple(max(0,min(255,n+v)) for n in base))
    if name in ("laminate","powder_coat"):
        for _ in range(80):
            x,y=rng.randrange(248),rng.randrange(256); n=rng.randint(4,14)
            d.line((x,y,min(x+rng.randint(2,21),255),y),fill=tuple(nc+n for nc in base))
    if name=="rubber_mat":
        for y in range(4,256,14):
            for x in range(3,256,19):
                off=(7 if y%28==4 else 0)
                d.rounded_rectangle((x+off,y,x+off+9,y+3),radius=1,
                                    fill=tuple(n+13 for n in base))
    return png(im)


@lru_cache(maxsize=1)
def scene_assets():
    specs={**{f"product_{i}":food_face(i) for i in range(6)},**{f"tag_{i}":label(i) for i in range(6)},
           "sign_stock":sign("PANTRY","AISLE 01  /  DRY GOODS"),
           "sign_receive":sign("RECEIVING","STAFF STOCK AREA",tone=(83,67,44)),
           "sign_register":sign("CHECKOUT","REGISTER 01"),
           "sign_lcd":sign("READY","SCAN ITEM",tone=(15,39,36)),
           "sign_pay":sign("CARD PAY","PRESS GREEN",tone=(15,39,36))}
    assets={"shop_tiles.png":tile_texture()}
    mjcf=['<texture name="shop_tiles" type="2d" file="shop_tiles.png"/><material name="tiles" texture="shop_tiles" texrepeat="9 9" reflectance=".015" specular=".15" shininess=".17"/>']
    mjcf.append('<material name="luminaire_lens" emission=".68" rgba=".86 .89 .82 1" specular=".15"/>')
    for name in ("laminate","painted_wall","powder_coat","rubber_mat"):
        assets[name+".png"]=finish(name)
        mjcf.append(f'<texture name="{name}_tex" type="2d" file="{name}.png"/>'
                    f'<material name="{name}" texture="{name}_tex" texrepeat="2 2" specular=".12" shininess=".18"/>')
    for key,img in specs.items():
        assets[key+".png"]=ascii_cube(img)
        mjcf.append(f'<texture name="{key}_tex" type="cube" file="{key}.png" gridsize="2 3" gridlayout="RLUDFB"/>'
                    f'<material name="{key}" texture="{key}_tex" specular=".22" shininess=".28" rgba="1 1 1 1"/>')
    return "".join(mjcf),assets
