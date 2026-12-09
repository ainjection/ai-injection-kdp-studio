#!/usr/bin/env python
"""
make_kdp_ebook.py — build a KDP-ready FIXED-LAYOUT Kindle eBook (.epub) + a 1600x2560
front cover, from a folder of square line-art images. No blank backs (ebooks don't need
them). Source the line-art IMAGES, never the print PDF.

Why fixed-layout: reflowable would resize/reflow the line art and destroy each page.
Accepted KDP ebook formats: KPF (Kindle Create) preferred, fixed-layout EPUB is the
accepted fallback this script produces. MOBI is dead; PDF-as-ebook is poor for images.

Usage:
  python make_kdp_ebook.py --images DIR --hero hero.png \
    --out book-EBOOK.epub --cover-out book-EBOOK-COVER.jpg \
    --title "Cozy Critter Days" --subtitle "Bold & Easy Coloring Book" \
    --tagline "50 Cozy Designs" --audience "For Ages 6 to Adult" \
    [--res 2048] [--author "Pen Name"] [--font fonts/Baloo2.ttf] [--accent 231,111,81] [--bg 245,224,200]
"""
import argparse, glob, os, re, zipfile, math
from PIL import Image, ImageDraw, ImageFont
TF="fonts/Baloo2.ttf"  # OFL font; override with --font

def F(s):
    try: return ImageFont.truetype(TF,s)
    except: return ImageFont.load_default()
def ctext(dr,cx,y,t,f,fill,sw=0,sc=(255,255,255)):
    b=dr.textbbox((0,0),t,font=f,stroke_width=sw); dr.text((cx-(b[2]-b[0])/2,y),t,font=f,fill=fill,stroke_width=sw,stroke_fill=sc); return y+(b[3]-b[1])

def build_cover(hero,out,title,subtitle,tagline,audience,accent,bg):
    CW,CH=1600,2560; cov=Image.new("RGB",(CW,CH),bg); d=ImageDraw.Draw(cov)
    h=Image.open(hero).convert("RGB"); s=CW/min(h.size); hr=h.resize((int(h.width*s),int(h.height*s)),Image.LANCZOS)
    x=(hr.width-CW)//2; cov.paste(hr.crop((x,0,x+CW,CW)),(0,0))
    ink=(74,48,32); y=1720
    words=title.upper().split()
    if len(words)>1:
        y=ctext(d,CW//2,y,words[0],F(200),(255,255,255),10,ink); y=ctext(d,CW//2,y-10," ".join(words[1:]),F(150),(255,255,255),9,ink)
    else:
        y=ctext(d,CW//2,y,title.upper(),F(180),(255,255,255),10,ink)
    y=ctext(d,CW//2,y+30,subtitle,F(74),ink)
    if tagline: y=ctext(d,CW//2,y+24,tagline,F(56),accent)
    if audience: y=ctext(d,CW//2,y+16,audience,F(46),ink)
    bx,by,br=CW-230,230,170; pts=[]
    for k in range(24):
        rad=br if k%2==0 else int(br*0.78); a=math.pi*2*k/24-math.pi/2; pts.append((bx+rad*math.cos(a),by+rad*math.sin(a)))
    num=re.findall(r'\d+',tagline or "");
    d.polygon(pts,fill=accent,outline=(255,255,255))
    if num: ctext(d,bx,by-70,num[0],F(90),(255,255,255)); ctext(d,bx,by+20,"DESIGNS",F(30),(255,255,255))
    d.rectangle([0,0,CW-1,CH-1],outline=(170,170,170),width=4)
    cov.save(out,"JPEG",quality=92); return cov,CW,CH

def page_xhtml(img,w,h,title):
    return ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">\n'
    f'<head><meta charset="utf-8"/><title>{title}</title>\n<meta name="viewport" content="width={w}, height={h}"/>\n'
    '<style type="text/css">html,body{margin:0;padding:0;}img{display:block;width:100%;height:100%;}</style></head>\n'
    f'<body><img src="images/{img}" alt="{title}"/></body></html>')

def main():
    global TF
    ap=argparse.ArgumentParser()
    ap.add_argument("--images",required=True); ap.add_argument("--hero",required=True)
    ap.add_argument("--out",required=True); ap.add_argument("--cover-out",required=True)
    ap.add_argument("--title",required=True); ap.add_argument("--subtitle",default="Bold & Easy Coloring Book")
    ap.add_argument("--tagline",default=""); ap.add_argument("--audience",default="")
    ap.add_argument("--author",default=""); ap.add_argument("--font",default=TF); ap.add_argument("--pattern",default="scene_*.jpg")
    ap.add_argument("--res",type=int,default=2048)
    ap.add_argument("--accent",default="231,111,81"); ap.add_argument("--bg",default="245,224,200")
    a=ap.parse_args(); C=lambda s:tuple(int(x) for x in s.split(","))
    RES=a.res
    TF=a.font
    cov,CW,CH=build_cover(a.hero,a.cover_out,a.title,a.subtitle,a.tagline,a.audience,C(a.accent),C(a.bg))
    print("cover:",a.cover_out)
    root=os.path.join(os.path.dirname(a.out),"_epub_build");
    imgdir=os.path.join(root,"OEBPS","images"); os.makedirs(imgdir,exist_ok=True); os.makedirs(os.path.join(root,"META-INF"),exist_ok=True)
    lut=[255 if v>=236 else v for v in range(256)]
    files=sorted(glob.glob(os.path.join(a.images,a.pattern)),key=lambda p:int(re.findall(r'\d+',p)[-1]))
    n=0
    for fp in files:
        n+=1; Image.open(fp).convert("L").resize((RES,RES),Image.LANCZOS).point(lut).convert("RGB").save(os.path.join(imgdir,f"p{n:02d}.jpg"),"JPEG",quality=90)
    cov.save(os.path.join(imgdir,"cover.jpg"),"JPEG",quality=92); P=n
    oebps=os.path.join(root,"OEBPS")
    def w(p,t): open(p,"w",encoding="utf-8").write(t)
    w(os.path.join(root,"mimetype"),"application/epub+zip")
    w(os.path.join(root,"META-INF","container.xml"),'<?xml version="1.0" encoding="utf-8"?>\n<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
    w(os.path.join(oebps,"cover.xhtml"),page_xhtml("cover.jpg",CW,CH,"Cover"))
    man=['<item id="nav" href="nav.xhtml" properties="nav" media-type="application/xhtml+xml"/>','<item id="coverimg" href="images/cover.jpg" properties="cover-image" media-type="image/jpeg"/>','<item id="coverpage" href="cover.xhtml" media-type="application/xhtml+xml"/>']
    spine=['<itemref idref="coverpage"/>']
    for i in range(1,P+1):
        w(os.path.join(oebps,f"page{i:02d}.xhtml"),page_xhtml(f"p{i:02d}.jpg",RES,RES,f"Design {i}"))
        man+= [f'<item id="img{i:02d}" href="images/p{i:02d}.jpg" media-type="image/jpeg"/>',f'<item id="page{i:02d}" href="page{i:02d}.xhtml" media-type="application/xhtml+xml"/>']
        spine.append(f'<itemref idref="page{i:02d}"/>')
    opf=('<?xml version="1.0" encoding="utf-8"?>\n<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" prefix="rendition: http://www.idpf.org/vocab/rendition/#">\n'
    '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
    f'<dc:identifier id="bookid">urn:uuid:{re.sub(chr(92)+"W","-",a.title.lower())}</dc:identifier>\n<dc:title>{a.title}</dc:title>\n<dc:language>en</dc:language>\n<dc:creator>{a.author}</dc:creator>\n'
    '<meta property="dcterms:modified">2026-01-01T00:00:00Z</meta>\n'
    '<meta property="rendition:layout">pre-paginated</meta>\n<meta property="rendition:orientation">portrait</meta>\n<meta property="rendition:spread">none</meta>\n'
    '<meta name="fixed-layout" content="true"/>\n<meta name="orientation-lock" content="portrait"/>\n'
    f'<meta name="original-resolution" content="{RES}x{RES}"/>\n<meta name="cover" content="coverimg"/>\n</metadata>\n'
    '<manifest>\n'+"\n".join(man)+'\n</manifest>\n<spine>\n'+"\n".join(spine)+'\n</spine>\n</package>')
    w(os.path.join(oebps,"content.opf"),opf)
    w(os.path.join(oebps,"nav.xhtml"),'<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><meta charset="utf-8"/><title>Contents</title></head><body><nav epub:type="toc" id="toc"><ol><li><a href="cover.xhtml">Cover</a></li>'+"".join(f'<li><a href="page{i:02d}.xhtml">Design {i}</a></li>' for i in range(1,P+1))+'</ol></nav></body></html>')
    if os.path.exists(a.out): os.remove(a.out)
    with zipfile.ZipFile(a.out,"w") as z:
        z.write(os.path.join(root,"mimetype"),"mimetype",compress_type=zipfile.ZIP_STORED)
        for b,_,fs in os.walk(root):
            for fn in fs:
                full=os.path.join(b,fn); rel=os.path.relpath(full,root).replace("\\","/")
                if rel!="mimetype": z.write(full,rel,compress_type=zipfile.ZIP_DEFLATED)
    print(f"EPUB: {a.out}  pages: {P}  {os.path.getsize(a.out)//1024} KB")

if __name__=="__main__": main()
