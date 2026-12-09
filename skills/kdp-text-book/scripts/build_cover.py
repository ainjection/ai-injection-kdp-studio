#!/usr/bin/env python
"""
Build a KDP wrap cover (paperback) + a front-only cover (ebook) for a text book.
Usage: python build_cover.py "<book_dir>" <page_count>
Reads book.json. Calm, trustworthy design with a small flower-sprig motif.
book.json keys used: title, subtitle, short_subtitle, author, trim, paper,
  cover_tag (small line above the title), back_blurb, back_bullets [..], back_closer, back_foot.
Outputs: print/cover-wrap.html  (-> Chrome prints to PDF)  and  images/cover-front.html (-> screenshot to JPEG)
"""
import sys, os, json, html

PAPER={'white':0.002252,'cream':0.0025,'color':0.002347}

def esc(t): return html.escape(t, quote=False)

# A small flower sprig as inline SVG (blue 5-petal flowers, yellow centre, green stem).
def flowers(scale=1.0, cx=0, cy=0):
    def bloom(x,y,r,pc):
        p=''
        import math
        for k in range(5):
            a=k*72*math.pi/180
            px=x+r*math.cos(a); py=y+r*math.sin(a)
            p+=f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r*0.62:.1f}" fill="{pc}"/>'
        p+=f'<circle cx="{x}" cy="{y}" r="{r*0.5:.1f}" fill="#f4c84a"/>'
        return p
    return f'''<g transform="translate({cx},{cy}) scale({scale})">
      <path d="M60 150 C 50 110, 70 80, 62 40" stroke="#7a9a72" stroke-width="3" fill="none"/>
      <path d="M62 95 C 80 92, 95 80, 104 70" stroke="#7a9a72" stroke-width="2.4" fill="none"/>
      <path d="M58 70 C 40 66, 28 54, 20 44" stroke="#7a9a72" stroke-width="2.4" fill="none"/>
      <ellipse cx="86" cy="104" rx="13" ry="6" fill="#8aa980" transform="rotate(20 86 104)"/>
      <ellipse cx="34" cy="80" rx="13" ry="6" fill="#8aa980" transform="rotate(-25 34 80)"/>
      {bloom(60,34,15,'#6f93c9')}
      {bloom(108,64,13,'#7d9fd2')}
      {bloom(16,40,13,'#6f93c9')}
      {bloom(92,30,10,'#94b0dd')}
    </g>'''

def main():
    bookdir=sys.argv[1]; pages=int(sys.argv[2])
    meta=json.load(open(os.path.join(bookdir,'book.json'),encoding='utf-8'))
    trim=meta.get('trim','5x8'); tw,th=[float(x) for x in trim.split('x')]
    paper=PAPER.get(meta.get('paper','white'),0.002252)
    bleed=0.125
    spine=round(pages*paper,4)
    W=round(2*bleed+2*tw+spine,4); H=round(th+2*bleed,4)
    title=meta['title']; sub=meta.get('short_subtitle',meta.get('subtitle',''))
    fullsub=meta.get('subtitle',''); author=meta.get('author','')
    back_blurb=meta.get('back_blurb','')
    back_bullets=meta.get('back_bullets',[])
    tag=esc(meta.get('cover_tag',''))
    closer=meta.get('back_closer','')
    closer_html=f'<div class="bk-p" style="margin-top:.16in;"><b>{esc(closer)}</b></div>' if closer else ''
    foot=esc(meta.get('back_foot',''))
    front_x=bleed+tw+spine
    CSS=f"""
*{{margin:0;padding:0;box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact;}}
@page{{size:{W}in {H}in;margin:0;}}
body{{width:{W}in;height:{H}in;position:relative;font-family:"Georgia","Cambria",serif;
background:linear-gradient(135deg,#eef3ee 0%,#e6eef0 55%,#dce8ec 100%);overflow:hidden;}}
.panel{{position:absolute;top:0;height:{H}in;}}
.spine{{left:{bleed+tw}in;width:{spine}in;background:#3f6f74;}}
.front{{left:{front_x}in;width:{tw+bleed}in;padding:0.95in 0.6in 0.7in;display:flex;flex-direction:column;align-items:center;text-align:center;}}
.back{{left:0;width:{bleed+tw}in;padding:0.95in 0.6in 0.8in {bleed+0.45}in;display:flex;flex-direction:column;}}
.rule{{width:1.4in;height:3px;background:#c8a24a;margin:0.22in 0;}}
.tag{{font-size:11pt;letter-spacing:.32em;text-transform:uppercase;color:#3f6f74;font-weight:bold;}}
.ftitle{{font-size:33pt;line-height:1.08;color:#234b50;font-weight:bold;margin-top:0.18in;}}
.fsub{{font-size:12.5pt;font-style:italic;color:#3c5a5e;line-height:1.4;margin-top:0.2in;max-width:3.5in;}}
.fauth{{margin-top:auto;font-size:13pt;letter-spacing:.06em;color:#234b50;}}
.svgwrap{{margin-top:0.3in;}}
.bk-h{{font-size:15pt;font-weight:bold;color:#234b50;line-height:1.25;}}
.bk-p{{font-size:10.5pt;line-height:1.5;color:#33474a;margin-top:0.16in;}}
.bk-li{{font-size:10pt;line-height:1.4;color:#33474a;margin:7px 0 7px 0;padding-left:18px;position:relative;}}
.bk-li:before{{content:"";position:absolute;left:0;top:6px;width:8px;height:8px;border-radius:50%;background:#6f93c9;}}
.bk-foot{{margin-top:auto;font-size:9.5pt;color:#56666a;font-style:italic;}}
"""
    front_svg=f'<svg width="150" height="160" viewBox="0 0 130 160">{flowers(1.0,5,5)}</svg>'
    back_svg=f'<svg width="92" height="100" viewBox="0 0 130 160">{flowers(0.62,8,6)}</svg>'
    htmldoc=f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<div class="panel back">
  <div class="bk-h">{esc(title)}</div>
  <div class="bk-p">{esc(back_blurb)}</div>
  {''.join(f'<div class="bk-li">{esc(b)}</div>' for b in back_bullets)}
  {closer_html}
  <div class="bk-foot">{foot}</div>
</div>
<div class="panel spine"></div>
<div class="panel front">
  <div class="tag">{tag}</div>
  <div class="ftitle">{esc(title)}</div>
  <div class="rule"></div>
  <div class="fsub">{esc(sub)}</div>
  <div class="svgwrap">{front_svg}</div>
  <div class="fauth">{esc(author)}</div>
</div>
</body></html>"""
    outdir=os.path.join(bookdir,'print'); os.makedirs(outdir,exist_ok=True)
    open(os.path.join(outdir,'cover-wrap.html'),'w',encoding='utf-8').write(htmldoc)

    # front-only for the ebook cover (1.6:1) -> render at 1600x2560
    FCSS=f"""
*{{margin:0;padding:0;box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact;}}
@page{{size:{tw}in {th}in;margin:0;}}
html,body{{width:{tw}in;height:{th}in;}}
body{{font-family:"Georgia",serif;background:linear-gradient(135deg,#eef3ee 0%,#e6eef0 55%,#dce8ec 100%);
display:flex;flex-direction:column;align-items:center;text-align:center;padding:0.95in 0.55in 0.7in;overflow:hidden;}}
.tag{{font-size:11pt;letter-spacing:.32em;text-transform:uppercase;color:#3f6f74;font-weight:bold;}}
.ftitle{{font-size:34pt;line-height:1.08;color:#234b50;font-weight:bold;margin-top:0.18in;}}
.rule{{width:1.4in;height:3px;background:#c8a24a;margin:0.22in 0;}}
.fsub{{font-size:13pt;font-style:italic;color:#3c5a5e;line-height:1.4;margin-top:0.18in;max-width:3.5in;}}
.svgwrap{{margin-top:0.3in;}} .fauth{{margin-top:auto;font-size:13pt;letter-spacing:.06em;color:#234b50;}}
"""
    fdoc=f"""<!doctype html><html><head><meta charset="utf-8"><style>{FCSS}</style></head><body>
<div class="tag">{tag}</div>
<div class="ftitle">{esc(title)}</div>
<div class="rule"></div>
<div class="fsub">{esc(sub)}</div>
<div class="svgwrap">{front_svg}</div>
<div class="fauth">{esc(author)}</div>
</body></html>"""
    os.makedirs(os.path.join(bookdir,'images'),exist_ok=True)
    open(os.path.join(bookdir,'images','cover-front.html'),'w',encoding='utf-8').write(fdoc)
    print(f"wrap {W}x{H}in | spine {spine}in ({pages}p {meta.get('paper','white')}) | front 1.6:1")

if __name__=='__main__':
    main()
