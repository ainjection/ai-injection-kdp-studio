#!/usr/bin/env python
"""
make_kdp_cover.py — generate a full KDP paperback wrap cover (back + spine + front)
as a single print-ready PDF, designed to match best-selling coloring-book covers.

Design (studied from top bold-and-easy bestsellers):
  * COLORED kawaii character art (not line art) — pass colored images on a plain white
    background via --characters; the script keys out the white and scatters them.
  * BIG chunky title with a thick contrasting STROKE (reads as a thumbnail).
  * Warm gradient + polka-dot background, soft title band, two complementary fonts.

KDP spec baked in (verified vs kdp.amazon.com):
  * Full-bleed, bleed 0.125" all outer edges.
  * Spine = pages * paper thickness (white .002252 / cream .0025 / color .002347);
    plain spine colour, no spine text at any page count.
  * Bottom-right of the BACK left white for KDP's auto barcode.
  * Full width = bleed+trimW+spine+trimW+bleed ; height = trimH+2*bleed ; 300 DPI.

Usage:
  python make_kdp_cover.py --out cover.pdf --pages 102 --title "CAPYBARA" \
     --subtitle "Bold & Easy Coloring Book" --author "Pen Name" \
     --tagline "50 Cute & Simple Designs" --audience "For Kids, Teens & Adults" \
     --blurb "back paragraph..." \
     --characters c1.jpg c2.jpg c3.jpg c4.jpg c5.jpg c6.jpg
"""
import argparse, os, textwrap
from PIL import Image, ImageDraw, ImageFont, ImageChops

PAPER = {"white":0.002252, "cream":0.0025, "color":0.002347}

def font(path, size):
    try: return ImageFont.truetype(path, size)
    except Exception: return ImageFont.load_default()

def lerp(a,b,t): return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))

def gradient(W,H,c1,c2):
    base=Image.new("RGB",(W,H),c1); top=Image.new("RGB",(W,H),c2)
    mask=Image.new("L",(W,H))
    md=mask.load()
    for y in range(H):
        v=int(255*y/max(1,H-1))
        for x in range(0,W,8):
            for xx in range(x,min(x+8,W)): md[xx,y]=v
    base.paste(top,(0,0),mask); return base

def dots(img, color, spacing, r):
    d=ImageDraw.Draw(img,"RGBA"); W,H=img.size; off=0
    for j,y in enumerate(range(0,H,spacing)):
        off = spacing//2 if j%2 else 0
        for x in range(off,W,spacing):
            d.ellipse([x-r,y-r,x+r,y+r], fill=color)
    return img

def cutout(path):
    """Colored art on white bg -> RGBA with exterior white removed, cropped tight."""
    im=Image.open(path).convert("RGB")
    seeds=[(1,1),(im.width-2,1),(1,im.height-2),(im.width-2,im.height-2),
           (im.width//2,1),(im.width//2,im.height-2),(1,im.height//2),(im.width-2,im.height//2)]
    for s in seeds:
        try: ImageDraw.floodfill(im,s,(255,0,255),thresh=42)
        except Exception: pass
    r,g,b=im.split()
    rm=r.point(lambda v:255 if v>248 else 0)
    gm=g.point(lambda v:255 if v<12 else 0)
    bm=b.point(lambda v:255 if v>248 else 0)
    magenta=ImageChops.multiply(ImageChops.multiply(rm,gm),bm)
    alpha=ImageChops.invert(magenta)
    # restore magenta pixels to white so no fringe
    im=Image.composite(im,Image.new("RGB",im.size,(255,255,255)),alpha)
    rgba=im.convert("RGBA"); rgba.putalpha(alpha)
    bbox=alpha.getbbox()
    return rgba.crop(bbox) if bbox else rgba

def place(base, art, cx, cy, target_w):
    w,h=art.size; scale=target_w/w
    a=art.resize((int(w*scale),int(h*scale)), Image.LANCZOS)
    base.alpha_composite(a,(int(cx-a.width/2),int(cy-a.height/2)))

def cover_fit(im, tw, th):
    iw,ih=im.size; s=max(tw/iw, th/ih)
    r=im.resize((max(1,int(iw*s)),max(1,int(ih*s))), Image.LANCZOS)
    x=(r.width-tw)//2; y=(r.height-th)//2
    return r.crop((x,y,x+tw,y+th))

def titled(draw, cx, cy, text, f, fill, stroke, sw):
    b=draw.textbbox((0,0),text,font=f,stroke_width=sw); w=b[2]-b[0]; h=b[3]-b[1]
    draw.text((cx-w/2-b[0], cy-h/2-b[1]), text, font=f, fill=fill,
              stroke_width=sw, stroke_fill=stroke)
    return h

def ctext(d,cx,y,t,f,fill,sw=0,sc=(255,255,255)):
    b=d.textbbox((0,0),t,font=f,stroke_width=sw); w=b[2]-b[0]
    d.text((cx-w/2,y),t,font=f,fill=fill,stroke_width=sw,stroke_fill=sc); return y+(b[3]-b[1])

def fit_font(path, text, max_w, start, min_size, sw=0):
    """Largest font (<=start, >=min_size) whose rendered width fits max_w."""
    s=int(start)
    while s>min_size:
        f=font(path,s)
        try: b=f.getbbox(text, stroke_width=sw)
        except TypeError: b=f.getbbox(text)
        if (b[2]-b[0])<=max_w: return f
        s-=4
    return font(path,int(min_size))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",required=True); ap.add_argument("--pages",type=int,required=True)
    ap.add_argument("--title",required=True); ap.add_argument("--subtitle",default="Bold & Easy Coloring Book")
    ap.add_argument("--author",default=""); ap.add_argument("--tagline",default="")
    ap.add_argument("--audience",default=""); ap.add_argument("--blurb",default="")
    ap.add_argument("--characters",nargs="*",default=[])
    ap.add_argument("--front-image",default=""); ap.add_argument("--back-image",default="")
    ap.add_argument("--back-color",default="")
    ap.add_argument("--trim",type=float,default=8.5); ap.add_argument("--dpi",type=int,default=300)
    ap.add_argument("--paper",choices=list(PAPER),default="white")
    ap.add_argument("--bg1",default="255,243,224"); ap.add_argument("--bg2",default="255,224,196")
    ap.add_argument("--band",default="255,214,120"); ap.add_argument("--ink",default="74,48,32")
    ap.add_argument("--dot",default="247,201,160")
    ap.add_argument("--title-font",default="fonts/Baloo2.ttf")
    ap.add_argument("--body-font",default="fonts/Baloo2.ttf")
    a=ap.parse_args()
    C=lambda s:tuple(int(x) for x in s.split(","))
    bg1,bg2,band,ink,dot=C(a.bg1),C(a.bg2),C(a.band),C(a.ink),C(a.dot)

    bleed=0.125; spine_in=a.pages*PAPER[a.paper]
    W=int(round((bleed+a.trim+spine_in+a.trim+bleed)*a.dpi)); H=int(round((a.trim+2*bleed)*a.dpi))
    px=lambda inch:int(round(inch*a.dpi))
    base=gradient(W,H,bg1,bg2).convert("RGBA"); dots(base,dot+(120,),px(0.5),px(0.05))
    d=ImageDraw.Draw(base)
    back_x0=px(bleed); back_x1=back_x0+px(a.trim)
    spine_x0=back_x1; spine_x1=spine_x0+px(spine_in); front_x0=spine_x1; front_x1=front_x0+px(a.trim)
    d.rectangle([spine_x0,0,spine_x1,H], fill=band)

    # ===== IMAGE-FRONT MODE: bold full-bleed AI illustration + clean title overlay =====
    if a.front_image and os.path.exists(a.front_image):
        T=px(a.trim); SAFE=px(0.5); fcx=(front_x0+front_x1)//2
        base.paste(cover_fit(Image.open(a.front_image).convert("RGB"), W-front_x0, H),(front_x0,0))
        if a.back_image and os.path.exists(a.back_image):
            base.paste(cover_fit(Image.open(a.back_image).convert("RGB"), back_x1, H),(0,0))
        else:
            d.rectangle([0,0,back_x1,H], fill=(C(a.back_color) if a.back_color else bg1))
        d.rectangle([spine_x0,0,spine_x1,H], fill=band)
        # FRONT title card (all text inside one safe card up top; art shows below)
        ct,cb=px(0.7),px(3.55)
        card=Image.new("RGBA",base.size,(0,0,0,0)); cdr=ImageDraw.Draw(card)
        cdr.rounded_rectangle([front_x0+SAFE,ct,front_x1-SAFE,cb],radius=px(0.3),fill=(255,255,255,235))
        base.alpha_composite(card); d=ImageDraw.Draw(base)
        ty=ct+px(0.30)
        _tsw=max(8,px(0.055))
        _tmaxw=(front_x1-SAFE)-(front_x0+SAFE)-px(0.15)
        _tf=fit_font(a.title_font,a.title.upper(),_tmaxw,px(1.0),px(0.45),_tsw)
        ty=ctext(d,fcx,ty,a.title.upper(),_tf,(255,255,255),_tsw,ink)
        ty=ctext(d,fcx,ty+px(0.06),a.subtitle,font(a.body_font,px(0.40)),ink)
        if a.tagline: ty=ctext(d,fcx,ty+px(0.12),a.tagline,font(a.body_font,px(0.32)),ink)
        if a.audience: ty=ctext(d,fcx,ty+px(0.06),a.audience,font(a.body_font,px(0.26)),ink)
        # BACK card + blurb (no barcode box — KDP adds the barcode itself)
        if a.blurb:
            bcx=(back_x0+back_x1)//2; bt,bb=px(2.7),px(5.7)
            bcard=Image.new("RGBA",base.size,(0,0,0,0)); bdr=ImageDraw.Draw(bcard)
            bdr.rounded_rectangle([back_x0+SAFE,bt,back_x1-SAFE,bb],radius=px(0.3),fill=(255,255,255,235))
            base.alpha_composite(bcard); d=ImageDraw.Draw(base)
            yy=bt+px(0.32); yy=ctext(d,bcx,yy,"What's Inside",font(a.title_font,px(0.46)),ink)
            bf=font(a.body_font,px(0.27)); yy+=px(0.12)
            for line in textwrap.wrap(a.blurb,width=40): yy=ctext(d,bcx,yy+px(0.02),line,bf,ink)
        out=base.convert("RGB"); out.save(a.out,"PDF",resolution=float(a.dpi))
        prev_im=out.copy(); pdr=ImageDraw.Draw(prev_im); tbm=px(0.125); sfm=px(0.375)
        for (x0,x1) in [(back_x0,back_x1),(front_x0,front_x1)]:
            pdr.rectangle([x0,tbm,x1,H-tbm],outline=(255,0,0),width=6)
            pdr.rectangle([x0+px(0.25),sfm,x1-px(0.25),H-sfm],outline=(0,170,0),width=6)
        prev=os.path.splitext(a.out)[0]+".preview.png"; prev_im.resize((W//3,H//3)).save(prev)
        print(f"OK cover (image mode): {a.out}\n  preview: {prev}\n  {(W/a.dpi):.2f}x{(H/a.dpi):.2f}in spine {spine_in:.3f}in")
        return

    arts=[cutout(p) for p in a.characters if os.path.exists(p)]
    fcx=(front_x0+front_x1)//2; T=px(a.trim); SAFE=px(0.5)

    # ---- FRONT characters: kept inside the safe area (faces clear of trim) ----
    front_slots=[(front_x0+px(1.65), px(1.55), px(2.0)),   # top-left hero
                 (front_x0+px(4.25), px(1.20), px(1.5)),   # top-mid
                 (front_x0+px(6.85), px(1.55), px(1.6)),   # top-right
                 (front_x0+px(1.50), px(7.05), px(1.5)),   # bottom-left
                 (front_x0+px(6.60), px(6.80), px(2.1))]   # bottom-right hero
    for art,(cx,cy,w) in zip(arts, front_slots): place(base,art,cx,cy,w)

    # ---- FRONT title band + text (all within safe margins) ----
    by0=px(3.35); by1=px(5.0)
    d.rounded_rectangle([front_x0+SAFE,by0,front_x1-SAFE,by1], radius=px(0.22), fill=band)
    f_title=font(a.title_font, px(1.05)); f_sub=font(a.body_font, px(0.38))
    titled(d, fcx, by0+px(0.62), a.title.upper(), f_title, (255,255,255), ink, max(8,px(0.055)))
    ctext(d, fcx, by0+px(1.12), a.subtitle, f_sub, ink)
    if a.tagline:
        ctext(d, fcx, by1+px(0.20), a.tagline, font(a.body_font,px(0.30)), ink)
    if a.audience:
        ctext(d, fcx, H-SAFE-px(0.34), a.audience, font(a.body_font,px(0.26)), ink)

    # ---- SPINE: plain colour band only, NO text at any page count ----

    # ---- BACK ---- (characters kept inside safe area)
    bcx=(back_x0+back_x1)//2
    back_slots=[(px(1.70),px(1.35),px(1.6)),(px(4.25),px(1.15),px(1.4)),(px(6.80),px(1.35),px(1.55))]
    for art,(cx,cy,w) in zip(arts[:3], back_slots): place(base,art,back_x0+cx,cy,w)
    y=px(3.0); y=ctext(d,bcx,y,"What's Inside",font(a.title_font,px(0.5)),ink)
    if a.blurb:
        bf=font(a.body_font,px(0.27)); y+=px(0.15)
        for line in textwrap.wrap(a.blurb,width=42): y=ctext(d,bcx,y+px(0.02),line,bf,ink)
    # (no barcode box — KDP auto-adds its own barcode with a white background)

    out=base.convert("RGB"); out.save(a.out,"PDF",resolution=float(a.dpi))
    # preview with KDP guide lines (trim=red, safe=green) for visual QA — NOT in the PDF
    prev_im=out.copy(); pdr=ImageDraw.Draw(prev_im)
    tb=px(0.125); sf=px(0.375)
    for (x0,x1) in [(back_x0,back_x1),(front_x0,front_x1)]:
        pdr.rectangle([x0,tb,x1,H-tb], outline=(255,0,0), width=6)               # trim
        pdr.rectangle([x0+px(0.25),sf,x1-px(0.25),H-sf], outline=(0,170,0), width=6)  # safe
    prev=os.path.splitext(a.out)[0]+".preview.png"; prev_im.resize((W//3,H//3)).save(prev)
    print(f"OK cover: {a.out}\n  preview: {prev}\n  {(W/ a.dpi):.2f}x{(H/a.dpi):.2f}in  spine {spine_in:.3f}in  chars {len(arts)}")

if __name__=="__main__":
    main()
