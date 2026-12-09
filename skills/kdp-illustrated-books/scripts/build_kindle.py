# Build a Kindle fixed-layout EPUB from a list of full-page images.
import os, zipfile
from PIL import Image

def build_epub(pages, cover_path, title, author, out_epub, lang="en", modified=None, orientation="landscape"):
    # pages: list of abs jpg paths (each a full composited page image, same size)
    import uuid as _uuid
    if modified is None:
        from datetime import datetime, timezone
        modified=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")  # EPUB3 REQUIRES this
    bookid="urn:uuid:"+str(_uuid.uuid5(_uuid.NAMESPACE_DNS, "kdp-"+title))
    W,H=Image.open(pages[0]).size
    def xhtml_page(i, img):
        return (f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml">\n<head>\n'
        f'<meta charset="utf-8"/>\n<meta name="viewport" content="width={W}, height={H}"/>\n'
        f'<style>html,body{{margin:0;padding:0;}} img{{width:{W}px;height:{H}px;display:block;}}</style>\n'
        f'</head>\n<body><img src="images/{img}" alt="page {i}"/></body>\n</html>')
    z=zipfile.ZipFile(out_epub,"w",zipfile.ZIP_DEFLATED)
    z.writestr("mimetype","application/epub+zip",compress_type=zipfile.ZIP_STORED)
    z.writestr("META-INF/container.xml",
      '<?xml version="1.0"?>\n<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
      '<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
    # cover image
    z.write(cover_path,"OEBPS/images/cover.jpg")
    manifest=['<item id="cover-image" href="images/cover.jpg" media-type="image/jpeg" properties="cover-image"/>']
    manifest.append('<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>')
    spine=[]
    for i,p in enumerate(pages):
        img=f"p{i:03d}.jpg"; z.write(p,f"OEBPS/images/{img}")
        z.writestr(f"OEBPS/page{i:03d}.xhtml",xhtml_page(i,img))
        manifest.append(f'<item id="img{i}" href="images/{img}" media-type="image/jpeg"/>')
        manifest.append(f'<item id="pg{i}" href="page{i:03d}.xhtml" media-type="application/xhtml+xml"/>')
        spine.append(f'<itemref idref="pg{i}"/>')
    nav=('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE html>\n'
      '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><meta charset="utf-8"/><title>Contents</title></head>'
      '<body><nav epub:type="toc"><h1>Contents</h1><ol><li><a href="page000.xhtml">Start</a></li></ol></nav></body></html>')
    z.writestr("OEBPS/nav.xhtml",nav)
    opf=(f'<?xml version="1.0" encoding="UTF-8"?>\n'
      f'<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" prefix="rendition: http://www.idpf.org/vocab/rendition/#">\n'
      f'<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
      f'<dc:identifier id="bookid">{bookid}</dc:identifier>\n'
      f'<dc:title>{title}</dc:title>\n<dc:creator>{author}</dc:creator>\n<dc:language>{lang}</dc:language>\n'
      f'<meta property="dcterms:modified">{modified}</meta>\n'
      f'<meta property="rendition:layout">pre-paginated</meta>\n<meta property="rendition:orientation">{orientation}</meta>\n<meta property="rendition:spread">none</meta>\n'
      f'<meta name="cover" content="cover-image"/>\n'
      f'<meta name="fixed-layout" content="true"/>\n<meta name="orientation-lock" content="{orientation}"/>\n'
      f'<meta name="original-resolution" content="{W}x{H}"/>\n<meta name="book-type" content="children"/>\n'
      f'<meta name="primary-writing-mode" content="horizontal-lr"/>\n<meta name="RegionMagnification" content="false"/>\n'
      f'</metadata>\n<manifest>\n'+"\n".join(manifest)+
      f'\n</manifest>\n<spine>\n'+"\n".join(spine)+f'\n</spine>\n</package>')
    z.writestr("OEBPS/content.opf",opf)
    z.close()
    return out_epub, (W,H), len(pages)

if __name__=="__main__":
    import argparse, glob, re
    ap=argparse.ArgumentParser(description="Fixed-layout Kindle EPUB from a folder of composited page images (natural filename order).")
    ap.add_argument("--pages",required=True,help="folder of page JPGs, all the same size")
    ap.add_argument("--cover",required=True,help="portrait 1600x2560 JPEG cover")
    ap.add_argument("--title",required=True); ap.add_argument("--author",default="")
    ap.add_argument("--out",required=True); ap.add_argument("--orientation",default="landscape",choices=("landscape","portrait"))
    a=ap.parse_args()
    nat=lambda p:[int(t) if t.isdigit() else t for t in re.split(r"(\d+)",os.path.basename(p))]
    pages=sorted(glob.glob(os.path.join(a.pages,"*.jpg")),key=nat)
    out,dims,n=build_epub(pages,a.cover,a.title,a.author,a.out,orientation=a.orientation)
    print("EPUB:",out,dims,n,"pages,",round(os.path.getsize(out)/1024/1024,1),"MB")
