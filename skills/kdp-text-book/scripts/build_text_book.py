#!/usr/bin/env python
"""
Build a KDP-ready TEXT nonfiction book from a folder with book.json + manuscript.md.
Warm design: chapter-opener line illustrations, drop caps, pull-quotes, soft dividers.
Tool/workbook blocks: checklists, fill-in fields, and tables for usable back-matter toolkits.
Outputs: print/interior.html (-> Chrome PDF) and ebook/<slug>.epub

Markdown subset:
  # Chapter Title           chapter (with illustration badge + eyebrow from "Word N: Title")
  ## Subheading             section heading
  > pull quote              centered italic pull-quote
  - bullet                  bullet list
  - [ ] task                checkbox item (workbook)
  :: Label                  fill-in field (label + writable rule);  '::' alone = blank rule
  | a | b |                 pipe table (a |---| row marks the header); empty cells = writable
  ---                       page break
  **bold**  *italic*        inline
  ### Card Title            one-page card (e.g. "Fact 12: Title"; text before the colon becomes a pill)
  @@ motif: images/x.png    faint motif image behind the following cards
  ![images/x.png|1.4in]     inline image (optional max height);  !![images/x.png] = full-page image
  ?? Question | right | wrong | wrong      quick quiz (first option is the answer; shuffled in print)
  ?# Group title  /  ?! Question | right | wrong | wrong   big end-of-book quiz
  %% wordsearch: Title | WORD, WORD, ...  word search page (solution printed with %% answers)
  %% answers  /  %% section-answers       answer pages
  >> prompt                 conversation-prompt strip
  %% agebar: text           dark banner strip
Fonts: Georgia is only the CSS default. Set the book's open-licence font via book.json "extra_css",
e.g. @font-face{font-family:Body;src:url(../fonts/Lora-Regular.ttf)} body{font-family:Body,serif}
"""
import sys, os, json, re, html, zipfile, random

T="#3f6f74"
def _mg(meta):
    # mirrored margins: the 4th value is the gutter; on left (even) pages it moves to the right side, next to the spine
    v=meta.get('margins','0.62in 0.55in 0.6in 0.7in').split()
    return v


def esc(t): return html.escape(t, quote=False)
def inline(t):
    t=esc(t)
    t=re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    t=re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'<em>\1</em>', t)
    return t

def _svg(inner,size=70):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 100 100" fill="none" '
            f'stroke="{T}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">{inner}</svg>')
ILLO={
 'sunrise':'<line x1="18" y1="66" x2="82" y2="66"/><path d="M35 66a15 15 0 0 1 30 0"/><line x1="50" y1="34" x2="50" y2="26"/><line x1="32" y1="42" x2="27" y2="37"/><line x1="68" y1="42" x2="73" y2="37"/><line x1="24" y1="56" x2="17" y2="54"/><line x1="76" y1="56" x2="83" y2="54"/>',
 'teacup':'<path d="M28 46h36v12a14 14 0 0 1-14 14H42a14 14 0 0 1-14-14z"/><path d="M64 50h7a7 7 0 0 1 0 14h-5"/><line x1="30" y1="80" x2="62" y2="80"/><path d="M40 34c-3-4 3-7 0-11"/><path d="M50 34c-3-4 3-7 0-11"/>',
 'book':'<path d="M50 32c-7-5-17-6-24-4v40c7-2 17-1 24 4"/><path d="M50 32c7-5 17-6 24-4v40c-7-2-17-1-24 4z"/><line x1="50" y1="32" x2="50" y2="72"/>',
 'talk':'<path d="M24 34h34a6 6 0 0 1 6 6v14a6 6 0 0 1-6 6H40l-10 8v-8h-6a6 6 0 0 1-6-6V40a6 6 0 0 1 6-6z"/><path d="M68 46h8a6 6 0 0 1 6 6v8a6 6 0 0 1-6 6v6l-7-6"/>',
 'house':'<path d="M26 50 50 30l24 20"/><path d="M32 48v24h36V48"/><path d="M44 62a6 6 0 0 1 12 0v10H44z"/>',
 'folder':'<path d="M24 38h16l5 6h31a4 4 0 0 1 4 4v22a4 4 0 0 1-4 4H24a4 4 0 0 1-4-4V42a4 4 0 0 1 4-4z"/><path d="M50 54a5 5 0 0 1 9 0c0 5-9 10-9 10s-9-5-9-10a5 5 0 0 1 9 0z" stroke-width="2"/>',
 'candle':'<rect x="42" y="44" width="16" height="30" rx="2"/><line x1="50" y1="44" x2="50" y2="38"/><path d="M50 38c4-3 4-8 0-12-4 4-4 9 0 12z"/><line x1="38" y1="74" x2="62" y2="74"/>',
 'hands':'<path d="M30 52c4-4 9-4 13 0l7 7 7-7c4-4 9-4 13 0"/><path d="M24 58c0 12 12 18 26 18s26-6 26-18"/><path d="M50 50l-3-3M50 50l3-3"/>',
 'path':'<circle cx="68" cy="34" r="8"/><path d="M40 80c0-10 14-10 14-22s-12-12-12-22" stroke-dasharray="1 7"/><path d="M34 80h28"/>',
 'sprig':'<path d="M50 80c-6-14 4-22 2-34"/><circle cx="50" cy="38" r="6" stroke-width="2"/><circle cx="62" cy="46" r="5" stroke-width="2"/><circle cx="40" cy="46" r="5" stroke-width="2"/>',
 'heart':'<path d="M50 72S26 56 26 41a12 12 0 0 1 24-3 12 12 0 0 1 24 3c0 15-24 31-24 31z"/>',
 'clipboard':'<rect x="32" y="30" width="36" height="48" rx="3"/><rect x="42" y="25" width="16" height="9" rx="2"/><line x1="40" y1="48" x2="60" y2="48"/><line x1="40" y1="56" x2="60" y2="56"/><line x1="40" y1="64" x2="54" y2="64"/>',
 'info':'<circle cx="50" cy="50" r="22"/><line x1="50" y1="47" x2="50" y2="62"/><circle cx="50" cy="38" r="1.8" fill="'+T+'" stroke="none"/>',
}
def illo_for_title(t):
    t=t.lower()
    if 'read this first' in t: return 'info'
    if 'note from me' in t or 'before you go' in t: return 'heart'
    if 'introduction' in t: return 'sunrise'
    if 'first week' in t: return 'teacup'
    if 'understanding' in t: return 'book'
    if 'hard moment' in t or 'what to say' in t: return 'heart'
    if 'talk' in t: return 'talk'
    if 'daily life' in t or 'safety' in t: return 'house'
    if 'legal' in t or 'money' in t: return 'folder'
    if 'caring for you' in t: return 'candle'
    if 'more help' in t: return 'hands'
    if 'conclusion' in t or 'road ahead' in t: return 'path'
    if 'toolkit' in t: return 'clipboard'
    if 'resources' in t: return 'sprig'
    return 'sprig'

ORN=f'<svg width="120" height="16" viewBox="0 0 120 16" fill="none" stroke="{T}" stroke-width="1.4" stroke-linecap="round"><line x1="6" y1="8" x2="48" y2="8"/><line x1="72" y1="8" x2="114" y2="8"/><circle cx="60" cy="8" r="3.2" fill="{T}" stroke="none"/><circle cx="52" cy="8" r="1.6" fill="{T}" stroke="none"/><circle cx="68" cy="8" r="1.6" fill="{T}" stroke="none"/></svg>'

def split_title(t):
    if ':' in t:
        a,b=t.split(':',1); return re.sub(r'(\d)S\b', r'\1s', a.strip().upper()), b.strip()  # keep decades as 1950s
    return '', t.strip()

def parse(md):
    chapters=[]; cur=None; para=[]; group=None; gtype=None
    def flush_para():
        if para and cur is not None: cur['blocks'].append(('p',' '.join(para).strip())); para.clear()
    def flush_group():
        nonlocal group,gtype
        if group and cur is not None: cur['blocks'].append((gtype,group))
        group=None; gtype=None
    def push(t,item):
        nonlocal group,gtype
        if gtype!=t: flush_para(); flush_group(); gtype=t; group=[]
        group.append(item)
    for raw in md.splitlines():
        line=raw.rstrip(); s=line.strip()
        if line.startswith('# '):
            flush_para(); flush_group(); cur={'title':line[2:].strip(),'blocks':[]}; chapters.append(cur)
        elif line.startswith('### '):
            flush_para(); flush_group(); cur['blocks'].append(('card', line[4:].strip()))
        elif line.startswith('## '):
            flush_para(); flush_group(); cur['blocks'].append(('h2', line[3:].strip()))
        elif line.startswith('@@ motif:'):
            flush_para(); flush_group(); cur['blocks'].append(('motif', line.split(':',1)[1].strip()))
        elif line.startswith('!!['):
            flush_para(); flush_group(); cur['blocks'].append(('fullimg', line[3:].rstrip(']').strip()))
        elif line.startswith('![') and not line.startswith('!!['):
            flush_para(); flush_group(); cur['blocks'].append(('img', line[2:].rstrip(']').strip()))
        elif line.startswith('?# '):
            flush_para(); flush_group(); cur['blocks'].append(('bigqhead', line[3:].strip()))
        elif line.startswith('?! '):
            flush_para(); flush_group(); cur['blocks'].append(('bigq', [x.strip() for x in line[3:].split('|')]))
        elif line.startswith('?? '):
            flush_para(); flush_group(); cur['blocks'].append(('quiz', [x.strip() for x in line[3:].split('|')]))
        elif line.startswith('%% wordsearch:'):
            flush_para(); flush_group()
            body=line.split(':',1)[1]; ttl,_,words=body.partition('|')
            cur['blocks'].append(('wordsearch', (ttl.strip(), [w.strip().upper() for w in words.split(',') if w.strip()])))
        elif line.startswith('>> '):
            flush_para(); flush_group(); cur['blocks'].append(('askher', line[3:].strip()))
        elif line.startswith('%% agebar:'):
            flush_para(); flush_group(); cur['blocks'].append(('agebar', line.split(':',1)[1].strip()))
        elif line.strip()=='%% section-answers':
            flush_para(); flush_group(); cur['blocks'].append(('secanswers', None))
        elif line.strip()=='%% answers':
            flush_para(); flush_group(); cur['blocks'].append(('answers', None))
        elif s=='---':
            flush_para(); flush_group(); cur['blocks'].append(('pagebreak',None))
        elif line.startswith('> '):
            flush_para(); flush_group(); cur['blocks'].append(('quote', line[2:].strip()))
        elif re.match(r'^- \[[ xX]?\]\s', line):
            push('checks', re.sub(r'^- \[[ xX]?\]\s*','',line))
        elif line.startswith('- '):
            push('ul', line[2:].strip())
        elif line.startswith('::'):
            push('fields', line[2:].strip())
        elif line.startswith('|'):
            push('table', line)
        elif s=='':
            flush_para(); flush_group()
        else:
            flush_group(); para.append(s)
    flush_para(); flush_group()
    return chapters

def render_table(lines):
    parsed=[]; header_to=-1
    for ln in lines:
        cells=[c.strip() for c in ln.strip().strip('|').split('|')]
        if cells and all(c!='' and set(c)<=set('-: ') for c in cells):
            header_to=len(parsed)-1; continue
        parsed.append(cells)
    rows=[]
    for i,row in enumerate(parsed):
        tag='th' if i<=header_to else 'td'
        rows.append('<tr>'+''.join(f'<{tag}>{inline(c)}</{tag}>' for c in row)+'</tr>')
    return '<table class="tool">'+''.join(rows)+'</table>'

def chap_html(ch, dropcap=True):
    out=[]; first=dropcap; motif=None; incard=False
    def close_card():
        nonlocal incard
        if incard: out.append('</div>'); incard=False
    for kind,val in ch['blocks']:
        if kind=='motif': motif=val; continue
        if kind=='card':
            close_card(); out.append(card_open(val, motif)); incard=True; first=False; continue
        if kind=='fullimg':
            close_card(); cls='fullimg opener' if not any(o.startswith('<div class="card') for o in out) else 'fullimg'
            out.append(f'<div class="{cls}"><img src="../{esc(val)}" alt=""></div>'); continue
        if kind=='img':
            src,_,h=val.partition('|')  # optional |1.4in caps the height
            st=f' style="max-height:{esc(h.strip())}"' if h.strip() else ''
            out.append(f'<div class="inimg"><img src="../{esc(src.strip())}"{st} alt=""></div>'); continue
        if kind=='quiz':
            out.append(render_quiz(val)); continue
        if kind=='wordsearch':
            close_card(); out.append(render_wordsearch(*val)); continue
        if kind=='bigqhead':
            BIGQ_GROUPS.append((val,[])); continue
        if kind=='bigq':
            out.append(render_bigq(val)); continue
        if kind=='answers':
            close_card(); out.append(render_answers()); continue
        if kind=='secanswers':
            close_card(); out.append(render_answers('Answers for This Section', sec=True)); continue
        if kind=='askher':
            out.append(f'<div class="askher"><span class="ahlab">ASK</span> {inline(val)}</div>'); continue
        if kind=='agebar':
            out.append(f'<div class="agebar">{inline(val)}</div>'); continue
        if kind=='pagebreak' and incard:
            close_card(); out.append('<div class="pgbreak"></div>'); continue
        if kind=='p':
            cls=' class="first"' if first else ''; out.append(f'<p{cls}>{inline(val)}</p>')
        elif kind=='h2': out.append(f'<h2>{inline(val)}</h2>')
        elif kind=='pagebreak': out.append('<div class="pgbreak"></div>')
        elif kind=='ul': out.append('<ul>'+''.join(f'<li>{inline(li)}</li>' for li in val)+'</ul>')
        elif kind=='checks': out.append('<ul class="checks">'+''.join(f'<li>{inline(li)}</li>' for li in val)+'</ul>')
        elif kind=='fields':
            f=''
            for lab in val:
                f+= (f'<div class="field"><div class="flab">{inline(lab)}</div><div class="frule"></div></div>'
                     if lab else '<div class="field"><div class="frule"></div></div>')
            out.append(f'<div class="fields">{f}</div>')
        elif kind=='table': out.append(render_table(val))
        elif kind=='quote': out.append(f'<blockquote>{inline(val)}</blockquote>')
        first=False
    close_card()
    return '\n'.join(out)


# ---------------- puzzle blocks: word search, quiz, cards ----------------
WORDSEARCH_KEYS=[]; QUIZ_KEYS=[]
def make_wordsearch(words, size=15, seed=42):
    rnd=random.Random(seed+sum(map(len,words)))
    grid=[['' for _ in range(size)] for _ in range(size)]
    dirs=[(0,1),(1,0),(1,1),(-1,1),(0,-1),(-1,0),(-1,-1),(1,-1)]
    placed=[]
    for w in sorted(words,key=len,reverse=True):
        w=re.sub(r'[^A-Z]','',w)
        if not w or len(w)>size: continue
        for _ in range(400):
            dr,dc=rnd.choice(dirs); r=rnd.randrange(size); c=rnd.randrange(size)
            er,ec=r+dr*(len(w)-1), c+dc*(len(w)-1)
            if not(0<=er<size and 0<=ec<size): continue
            ok=all(grid[r+dr*i][c+dc*i] in ('',w[i]) for i in range(len(w)))
            if ok:
                for i,ch in enumerate(w): grid[r+dr*i][c+dc*i]=ch
                placed.append((w,r,c,dr,dc)); break
    for r in range(size):
        for c in range(size):
            if not grid[r][c]: grid[r][c]=rnd.choice('ABCDEFGHIJKLMNOPRSTUVWY')
    return grid, placed

def render_wordsearch(title, words):
    grid,placed=make_wordsearch(words)
    WORDSEARCH_KEYS.append((title,placed,grid))
    rows=''.join('<tr>'+''.join(f'<td>{ch}</td>' for ch in row)+'</tr>' for row in grid)
    wl=''.join(f'<li>{esc(w)}</li>' for w in sorted(words))
    return (f'<div class="wspage"><div class="wshead">WORD SEARCH</div><h2 class="wstitle">{esc(title)}</h2>'
            f'<table class="ws">{rows}</table><ul class="wswords">{wl}</ul></div>')

def render_quiz(parts):
    q=parts[0]; opts=parts[1:4]
    QUIZ_KEYS.append((q, opts[0] if opts else ''))
    letters='ABC'
    shuffled=list(opts); random.Random(len(q)).shuffle(shuffled)
    items=''.join(f'<li><span class="qb">{letters[i]}</span> {inline(o)}</li>' for i,o in enumerate(shuffled))
    return f'<div class="quiz"><div class="qlab">QUICK QUIZ</div><div class="qq">{inline(q)}</div><ul>{items}</ul></div>'

BIGQ_GROUPS=[]
def render_bigq(parts):
    q=parts[0]; opts=parts[1:4]
    if not BIGQ_GROUPS: BIGQ_GROUPS.append(('The Big Quiz',[]))
    grp=BIGQ_GROUPS[-1][1]; n=len(grp)+1
    shuffled=list(opts); random.Random(len(q)*7+n).shuffle(shuffled)
    grp.append((q,opts[0],'ABC'[shuffled.index(opts[0])]))
    items=''.join(f'<li><span class="qb">{"ABC"[i]}</span> {inline(o)}</li>' for i,o in enumerate(shuffled))
    return f'<div class="bigq"><div class="bqq"><span class="bqn">{n}.</span> {inline(q)}</div><ul>{items}</ul></div>'

def render_answers(heading='', sec=False):
    out=['<div class="answers secans">'+(f'<h2 class="anshead">{esc(heading)}</h2>' if heading else '')] if sec else ['<div class="answers">']
    for gt,gk in ([] if sec else BIGQ_GROUPS):
        if gk: out.append(f'<div class="ansgrp"><h3>{esc(gt)}</h3><ol class="anslist">'+''.join(f'<li><strong>{l}</strong> {inline(a)}</li>' for q,a,l in gk)+'</ol></div>')
    if QUIZ_KEYS:
        out.append('<h3>Quick quizzes</h3><ol class="anslist">'+''.join(f'<li>{inline(q)} <strong>{inline(a)}</strong></li>' for q,a in QUIZ_KEYS)+'</ol>')
    for ttl,placed,grid in ([] if sec else WORDSEARCH_KEYS):
        hit={}
        for w,r,c,dr,dc in placed:
            for i in range(len(w)): hit[(r+dr*i,c+dc*i)]=1
        rows=''.join('<tr>'+''.join(
            (f'<td class="hit">{ch}</td>' if (ri,ci) in hit else f'<td>{ch}</td>')
            for ci,ch in enumerate(row))+'</tr>' for ri,row in enumerate(grid))
        out.append(f'<div class="wsans"><h3>{esc(ttl)}</h3><table class="ws wssol">{rows}</table></div>')
    QUIZ_KEYS.clear()  # each quiz key prints once; word search keys wait for the final answers
    if not sec: WORDSEARCH_KEYS.clear()
    out.append('</div>'); return ''.join(out)

def card_open(title, motif):
    ey,tt=split_title(title)
    pill=f'<div class="pill">{esc(ey) if ey else ""}</div>' if ey else ''
    m=f'<img class="motif" src="../{esc(motif)}" alt="">' if motif else ''
    return f'<div class="card">{m}{pill}<h2 class="cardtitle">{esc(tt)}</h2>'

# ---------------- interior ----------------
def build_interior(bookdir, meta, chapters):
    tw,th=[float(x) for x in meta.get('trim','5x8').split('x')]
    fs=float(meta.get('font_size',11))
    title=meta['title']; sub=meta.get('subtitle',''); author=meta.get('author','')
    year=meta.get('year','2026'); disc=meta.get('disclaimer','')
    toc='<ul class="toc">'+''.join(f'<li>{esc(split_title(c["title"])[1])}</li>' for c in chapters)+'</ul>'
    secs=[]
    for c in chapters:
        ey,tt=split_title(c['title'])
        badge=f'<div class="badge">{_svg(ILLO[illo_for_title(c["title"])])}</div>'
        eyebrow=f'<div class="eyebrow">{esc(ey)}</div>' if ey else ''
        secs.append(f'<section class="chap">{badge}{eyebrow}<h1>{esc(tt)}</h1><div class="orn">{ORN}</div>{chap_html(c)}</section>')
    CSS=f"""
@page{{ size:{tw}in {th}in; margin:{meta.get('margins','0.62in 0.55in 0.6in 0.7in')}; }}
@page:left{{ margin-left:{_mg(meta)[1]}; margin-right:{_mg(meta)[3]}; }}
*{{box-sizing:border-box;}} html,body{{margin:0;padding:0;}}
body{{font-family:"Georgia","Cambria",serif;font-size:{fs}pt;line-height:1.46;color:#23282a;text-align:justify;hyphens:auto;-webkit-hyphens:auto;}}
.card{{position:relative;page-break-after:always;min-height:{th-1.3}in;padding-top:0.05in;}}
.card .motif{{position:absolute;right:-0.1in;bottom:0.05in;width:2.1in;opacity:0.10;z-index:0;}}
.card > *{{position:relative;z-index:1;}}
.pill{{display:inline-block;background:#2b3133;color:#fff;font-size:{fs*0.78:.1f}pt;letter-spacing:.14em;font-weight:700;padding:3px 12px;border-radius:4px;margin:0 0 6px;}}
h2.cardtitle{{font-size:{fs*1.35:.1f}pt;border:none;margin:0 0 0.14in;padding:0;text-align:left;color:#1f2a2c;line-height:1.2;}}
.card p{{text-indent:0;margin:0 0 0.55em;}}
.quiz{{border:1.4px solid #2b3133;border-radius:6px;padding:0.12in 0.16in;margin:0.18in 0 0;page-break-inside:avoid;text-align:left;}}
.qlab{{font-size:{fs*0.72:.1f}pt;letter-spacing:.18em;font-weight:700;color:#2b3133;}}
.qq{{font-weight:700;margin:4px 0 6px;}}
.quiz ul{{list-style:none;margin:0;padding:0;}} .quiz li{{margin:4px 0;}}
.qb{{display:inline-block;width:1.15em;height:1.15em;border:1.3px solid #2b3133;border-radius:50%;text-align:center;line-height:1.1em;font-size:{fs*0.8:.1f}pt;margin-right:6px;font-weight:700;}}
.bigq{{page-break-inside:avoid;margin:0 0 0.16in;text-align:left;}} .bqq{{font-weight:700;margin:0 0 3px;}} .bqn{{display:inline-block;min-width:1.6em;}}
.bigq ul{{list-style:none;margin:0;padding:0 0 0 1.6em;}} .bigq li{{margin:2px 0;}}
.fullimg{{page-break-before:always;page-break-after:always;height:{th-1.3}in;display:flex;align-items:center;justify-content:center;}}
.fullimg img{{max-width:100%;max-height:100%;}}
.fullimg.opener{{page-break-before:auto;height:{th-3.4}in;margin-top:0.15in;}}
.inimg{{text-align:center;margin:0.12in 0;}} .inimg img{{max-width:88%;max-height:3.2in;}}
.wspage{{page-break-before:always;page-break-after:always;text-align:center;}}
.wshead{{font-size:{fs*0.8:.1f}pt;letter-spacing:.24em;font-weight:700;color:#2b3133;margin-top:0.1in;}}
h2.wstitle{{border:none;text-align:center;margin:0.04in 0 0.16in;font-size:{fs*1.3:.1f}pt;}}
table.ws{{border-collapse:collapse;margin:0 auto;}} table.ws td{{width:0.27in;height:0.27in;border:1px solid #c9d0d1;font-family:"Courier New",monospace;font-size:{fs*1.05:.1f}pt;font-weight:700;text-align:center;padding:0;}}
ul.wswords{{list-style:none;columns:3;margin:0.18in auto 0;padding:0;text-align:left;max-width:4.6in;font-size:{fs*0.9:.1f}pt;letter-spacing:.04em;}} ul.wswords li{{margin:2px 0;}}
.wsans{{page-break-inside:avoid;text-align:center;margin:0 0 0.22in;}}
table.wssol{{margin:0.04in auto 0;}} table.wssol td{{color:#b6bec0;font-weight:400;width:0.23in;height:0.23in;font-size:{fs*0.86:.1f}pt;}}
table.wssol td.hit{{color:#12181a;font-weight:700;}}
.answers{{font-size:{fs*0.85:.1f}pt;text-align:left;}} .answers h3{{margin:0.16in 0 0.05in;font-size:{fs:.1f}pt;color:#234b50;}} ol.anslist li{{margin:3px 0;}} .anskey{{text-indent:0;}}
.front{{page-break-after:always;text-align:center;display:flex;flex-direction:column;justify-content:center;align-items:center;height:{th-1.25}in;}}
.front.tp{{justify-content:flex-start;padding-top:0.85in;}}
.htitle{{font-size:21pt;font-weight:700;line-height:1.15;color:#234b50;}}
.tp .htitle{{font-size:27pt;margin-bottom:0.22in;}}
.tp .hsub{{font-size:12pt;font-style:italic;color:#4a5a5c;line-height:1.4;max-width:3.4in;margin:0 auto 0.4in;}}
.tp .hauth{{font-size:13pt;letter-spacing:.06em;margin-top:0.35in;color:#234b50;}}
.fsprig{{margin:0.3in 0;}}
.copy{{page-break-after:always;font-size:9pt;line-height:1.5;color:#33393b;padding-top:1in;text-align:left;}}
.copy p{{margin:0 0 9pt;}}
.tocpage{{page-break-after:always;padding-top:0.5in;text-align:center;}}
.tocpage h2{{font-size:15pt;letter-spacing:.18em;text-transform:uppercase;color:{T};margin-bottom:0.1in;font-weight:600;border:none;}}
ul.toc{{list-style:none;margin:0.12in auto 0;padding:0;max-width:3.3in;text-align:left;}}
ul.toc li{{font-size:10.5pt;padding:3.5px 0;border-bottom:1px dotted #b9c6c7;color:#2b3133;}}
section.chap{{page-break-before:always;}}
.badge{{text-align:center;margin:0.1in 0 0.04in;}}
.eyebrow{{text-align:center;font-size:10pt;letter-spacing:.26em;color:{T};font-weight:600;margin-top:5px;}}
section.chap h1{{font-size:19pt;font-weight:700;line-height:1.18;margin:0.06in 0 0.04in;text-align:center;color:#234b50;}}
.orn{{text-align:center;margin:0.04in 0 0.18in;}}
.endmark{{text-align:center;margin:0.28in 0 0;}}
h2{{font-size:13.5pt;font-weight:700;color:#234b50;margin:0.26in 0 0.1in;text-align:left;border-bottom:1px solid #d3dedf;padding-bottom:4px;}}
p{{margin:0 0 0.42em;text-indent:1.4em;}} p.first{{text-indent:0;}}
p.first::first-letter{{font-size:300%;line-height:0.82;float:left;padding:0.02em 0.10em 0 0;color:{T};font-weight:700;}}
ul{{margin:0.35em 0 0.75em 0;padding-left:1.2em;}} li{{margin:0.3em 0;text-align:left;}}
ul.checks{{list-style:none;padding-left:0;}}
ul.checks li{{position:relative;padding-left:30px;margin:0.16in 0;}}
ul.checks li:before{{content:"";position:absolute;left:0;top:1px;width:15px;height:15px;border:1.6px solid {T};border-radius:3px;}}
h2,h3{{page-break-after:avoid;}} .ansgrp{{page-break-inside:avoid;}} .fields{{page-break-inside:avoid;margin:0.14in 0;}} .field{{margin:0.26in 0;}} .fields .frule{{height:1.9em;}}
.flab{{font-size:9pt;letter-spacing:.07em;text-transform:uppercase;color:#5a6a6c;margin-bottom:2px;}}
.frule{{border-bottom:1px solid #9fb0b1;height:0.2in;}}
table.tool{{width:100%;border-collapse:collapse;margin:0.16in 0;}}
table.tool th{{background:#eaf0f0;border:1px solid #aebcbd;font-size:9.5pt;padding:6px 5px;color:#234b50;text-align:left;}}
table.tool td{{border:1px solid #c7d2d3;height:0.34in;font-size:10pt;padding:3px 5px;}}
blockquote{{margin:0.5em 1.0em;padding:0.2em 0;text-align:center;font-style:italic;font-size:13pt;color:{T};border-top:1px solid #cdd9da;border-bottom:1px solid #cdd9da;text-indent:0;}}
.pgbreak{{page-break-after:always;height:0;}}
.askher{{margin:0.16in 0 0;padding:0.08in 0.12in;border-top:1px solid #9fb0b1;border-bottom:1px solid #9fb0b1;font-style:italic;text-align:left;page-break-inside:avoid;}}
.ahlab{{font-style:normal;font-weight:700;font-size:{fs*0.72:.1f}pt;letter-spacing:.18em;margin-right:6px;}}
.agebar{{text-align:center;font-weight:700;letter-spacing:.12em;font-size:{fs*0.9:.1f}pt;background:#2b3133;color:#fff;padding:5px 10px;border-radius:4px;margin:0.06in auto 0.12in;max-width:3.6in;}}
.card .inimg img{{max-height:1.85in;max-width:60%;}}
.secans{{page-break-before:always;}} h2.anshead{{text-align:center;border:none;}}

.note{{background:#eef3f3;border-left:4px solid {T};padding:0.14in 0.18in;margin:0.18in 0;font-size:10.5pt;text-align:left;}}
strong{{font-weight:700;}} em{{font-style:italic;}}
{meta.get("extra_css","")}
"""
    sprig=_svg(ILLO['sprig'],58)
    doc=f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<div class="front tp"><div class="htitle">{esc(title)}</div><div class="hsub">{esc(sub)}</div>
<div class="fsprig">{_svg(ILLO['sprig'],64)}</div><div class="hauth">{esc(author)}</div></div>
<div class="copy"><p><strong>{esc(title)}</strong></p>
<p>Copyright &copy; {year} by {esc(author)}. All rights reserved.</p>
<p>No part of this book may be reproduced in any form without written permission from the author, except brief quotations in a review.</p>
<p><strong>Important:</strong> {esc(disc)}</p><p>First edition, {year}.</p></div>
<div class="tocpage"><h2>Contents</h2>{toc}</div>
{''.join(secs)}
</body></html>"""
    out=os.path.join(bookdir,'print','interior.html'); os.makedirs(os.path.dirname(out),exist_ok=True)
    open(out,'w',encoding='utf-8').write(doc); return out

# ---------------- EPUB ----------------
def build_epub(bookdir, meta, chapters):
    slug=meta.get('slug','book'); title=meta['title']; author=meta.get('author','')
    sub=meta.get('subtitle',''); lang=meta.get('language','en'); year=meta.get('year','2026')
    out=os.path.join(bookdir,'ebook',f'{slug}.epub'); os.makedirs(os.path.dirname(out),exist_ok=True)
    BID=f"urn:uuid:kdp-{slug}"
    css=f"""body{{font-family:Georgia,serif;line-height:1.5;margin:5% 6%;color:#23282a;}}
.badge{{text-align:center;margin:1.4em 0 0.2em;}} .eyebrow{{text-align:center;font-size:0.8em;letter-spacing:.22em;text-transform:uppercase;color:{T};}}
h1{{font-size:1.5em;line-height:1.2;margin:0.15em 0 0.2em;text-align:center;color:#234b50;}}
h2{{font-size:1.15em;color:#234b50;border-bottom:1px solid #d3dedf;padding-bottom:3px;margin:1em 0 0.4em;}}
.orn{{text-align:center;margin:0.2em 0 1em;color:{T};}}
p{{margin:0 0 0.45em;text-indent:1.3em;}} p.first{{text-indent:0;}}
p.first::first-letter{{font-size:2.6em;float:left;line-height:0.8;padding:0.02em 0.08em 0 0;color:{T};font-weight:bold;}}
ul{{margin:0.4em 0 0.8em 1.1em;}} li{{margin:0.3em 0;}}
ul.checks{{list-style:none;padding-left:0;}} ul.checks li{{padding-left:1.5em;text-indent:-1.5em;}} ul.checks li:before{{content:"\\2610  ";color:{T};}}
.field{{margin:0.6em 0;}} .flab{{font-size:0.8em;letter-spacing:.06em;text-transform:uppercase;color:#5a6a6c;}} .frule{{border-bottom:1px solid #9fb0b1;height:1.2em;}}
table.tool{{width:100%;border-collapse:collapse;margin:0.6em 0;}} table.tool th{{background:#eaf0f0;border:1px solid #aebcbd;padding:4px;text-align:left;font-size:0.85em;}} table.tool td{{border:1px solid #c7d2d3;height:1.6em;}}
blockquote{{margin:0.8em 1em;padding:0.4em 0;text-align:center;font-style:italic;color:{T};border-top:1px solid #cdd9da;border-bottom:1px solid #cdd9da;}}
.title{{font-size:2em;font-weight:bold;text-align:center;margin-top:1.6em;color:#234b50;}}
.sub{{font-style:italic;text-align:center;margin:0.6em 8%;color:#4a5a5c;}} .auth{{text-align:center;margin-top:1.2em;letter-spacing:.05em;}}
.copy{{font-size:0.85em;color:#33393b;margin-top:2.4em;}} svg{{display:inline-block;}}"""
    files=[]
    def xhtml(name,body,tt):
        files.append((name,f"""<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html><html xmlns="http://www.w3.org/1999/xhtml" xml:lang="{lang}"><head><meta charset="utf-8"/>
<title>{esc(tt)}</title><link rel="stylesheet" type="text/css" href="style.css"/></head><body>{body}</body></html>"""))
    sprig=_svg(ILLO['sprig'],60)
    xhtml('title.xhtml',
          f'<div class="title">{esc(title)}</div><div class="sub">{esc(sub)}</div>'
          f'<div style="text-align:center;margin:1em 0;">{sprig}</div><div class="auth">{esc(author)}</div>'
          f'<div class="copy"><p>Copyright &#169; {year} by {esc(author)}. All rights reserved.</p>'
          f'<p><strong>Important:</strong> {esc(meta.get("disclaimer",""))}</p></div>', title)
    cf=[]
    for i,c in enumerate(chapters,1):
        ey,tt=split_title(c['title'])
        badge=f'<div class="badge">{_svg(ILLO[illo_for_title(c["title"])])}</div>'
        eyebrow=f'<div class="eyebrow">{esc(ey)}</div>' if ey else ''
        nm=f'chap{i:02d}.xhtml'
        xhtml(nm, f'{badge}{eyebrow}<h1>{esc(tt)}</h1><div class="orn">&#10086;</div>{chap_html(c)}', tt); cf.append((nm,tt))
    nav=f"""<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="{lang}"><head><meta charset="utf-8"/><title>Contents</title></head>
<body><nav epub:type="toc" id="toc"><h1>Contents</h1><ol>{''.join(f'<li><a href="{nm}">{esc(t)}</a></li>' for nm,t in cf)}</ol></nav></body></html>"""
    ncx=f"""<?xml version="1.0" encoding="utf-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head><meta name="dtb:uid" content="{BID}"/></head>
<docTitle><text>{esc(title)}</text></docTitle><navMap>{''.join(f'<navPoint id="n{i}" playOrder="{i}"><navLabel><text>{esc(t)}</text></navLabel><content src="{nm}"/></navPoint>' for i,(nm,t) in enumerate(cf,1))}</navMap></ncx>"""
    man=['<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
         '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
         '<item id="css" href="style.css" media-type="text/css"/>',
         '<item id="title" href="title.xhtml" media-type="application/xhtml+xml"/>']
    spine=['<itemref idref="title"/>']
    for i,(nm,t) in enumerate(cf,1):
        man.append(f'<item id="c{i}" href="{nm}" media-type="application/xhtml+xml"/>'); spine.append(f'<itemref idref="c{i}"/>')
    opf=f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="bookid">{BID}</dc:identifier><dc:title>{esc(title)}</dc:title><dc:creator>{esc(author)}</dc:creator>
<dc:language>{lang}</dc:language><dc:description>{esc(sub)}</dc:description><meta property="dcterms:modified">{year}-01-01T00:00:00Z</meta></metadata>
<manifest>{''.join(man)}</manifest><spine toc="ncx">{''.join(spine)}</spine></package>"""
    container="""<?xml version="1.0" encoding="utf-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>"""
    if os.path.exists(out): os.remove(out)
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('mimetype','application/epub+zip',compress_type=zipfile.ZIP_STORED)
        z.writestr('META-INF/container.xml',container); z.writestr('OEBPS/content.opf',opf)
        z.writestr('OEBPS/nav.xhtml',nav); z.writestr('OEBPS/toc.ncx',ncx); z.writestr('OEBPS/style.css',css)
        for nm,doc in files: z.writestr(f'OEBPS/{nm}',doc)
    return out

def main():
    bookdir=sys.argv[1]
    meta=json.load(open(os.path.join(bookdir,'book.json'),encoding='utf-8'))
    md=open(os.path.join(bookdir,'source','manuscript.md'),encoding='utf-8').read()
    chapters=parse(md); words=len(re.findall(r'\w+', md))
    ih=build_interior(bookdir,meta,chapters); ep=build_epub(bookdir,meta,chapters)
    print(f"chapters: {len(chapters)} | words: {words}"); print(f"interior: {ih}"); print(f"epub: {ep}")

if __name__=='__main__': main()
