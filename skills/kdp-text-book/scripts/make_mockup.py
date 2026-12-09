#!/usr/bin/env python
"""Make a clean paperback mockup (flat, soft shadow + spine edge) from a front cover.
Usage: python make_mockup.py <front_cover.jpg> <out.jpg>"""
import sys
from PIL import Image, ImageFilter

def main():
    src=sys.argv[1]; out=sys.argv[2]
    cover=Image.open(src).convert('RGBA')
    cw,ch=cover.size
    scale=1280/ch
    cover=cover.resize((int(cw*scale),1280), Image.LANCZOS)
    cw,ch=cover.size
    CW,CH=1640,1560
    # soft vertical gradient background
    bg=Image.new('RGB',(CW,CH))
    top=(240,244,241); bot=(212,224,229); px=bg.load()
    for y in range(CH):
        t=y/CH; c=tuple(int(top[i]*(1-t)+bot[i]*t) for i in range(3))
        for x in range(CW): px[x,y]=c
    canvas=bg.convert('RGBA')
    spine_w=26
    x0=(CW-(cw+spine_w))//2; y0=(CH-ch)//2
    # drop shadow
    sh=Image.new('RGBA',(CW,CH),(0,0,0,0))
    block=Image.new('RGBA',(cw+spine_w+10,ch+10),(38,55,60,140))
    sh.paste(block,(x0+18,y0+26),block)
    sh=sh.filter(ImageFilter.GaussianBlur(20))
    canvas=Image.alpha_composite(canvas,sh)
    # spine edge (3D thickness) on the left
    spine=Image.new('RGBA',(spine_w,ch),(40,86,90,255))
    # subtle gradient on spine
    sp=spine.load()
    for x in range(spine_w):
        t=x/spine_w
        v=int(58+ (96-58)*t)
        for y in range(ch): sp[x,y]=(v-14,v,v+2,255)
    canvas.alpha_composite(spine,(x0,y0))
    # page edge highlight between spine and cover
    canvas.alpha_composite(cover,(x0+spine_w,y0))
    canvas.convert('RGB').save(out,quality=92)
    print('mockup:',out,(CW,CH))

if __name__=='__main__':
    main()
