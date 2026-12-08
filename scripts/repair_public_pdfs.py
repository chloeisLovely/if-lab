"""One-time repair of the four approved public PDFs. Never print old contact values."""
import hashlib
import re
from pathlib import Path
import fitz

ROOT=Path(__file__).resolve().parents[1]
FILES=[ROOT/"dist"/"resources"/x for x in (
    "ai-workflow-kit.pdf","data-decision-starter.pdf",
    "if-lab-introduction.pdf","idea-validation-canvas.pdf")]
OLD_SHA="69a4b136ccab6232b08ca16be9800b1bc2474697cd164bb3b0945d4b11caf17a"
NEW="contact@iflabnext.com"
EMAIL=re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")
def old_address(s):
    return hashlib.sha256(s.lower().encode()).hexdigest()==OLD_SHA
def addresses(s):
    return {m.group(0) for m in EMAIL.finditer(s) if old_address(m.group(0))}
def clean_string(s):
    for old in addresses(s):
        s=s.replace(old,NEW)
    return s
def normalize(s):
    return re.sub(r"\s+","",s)
def render(p):
    return p.get_pixmap(matrix=fitz.Matrix(1.5,1.5), alpha=False)
def diff_outside(a,b,rects):
    assert (a.width,a.height,a.n)==(b.width,b.height,b.n)
    if not rects:
        return 0 if a.samples==b.samples else sum(x!=y for x,y in zip(a.samples,b.samples))
    masks=[(max(0,int(r.x0*1.5)-8),max(0,int(r.y0*1.5)-8),
            min(a.width,int(r.x1*1.5)+8),min(a.height,int(r.y1*1.5)+8)) for r in rects]
    aa,bb=a.samples,b.samples
    changes=0
    for y in range(a.height):
        ranges=sorted((l,r) for l,t,r,bot in masks if t<=y<bot)
        start=0
        for l,r in ranges+[(a.width,a.width)]:
            if l>start:
                lo=(y*a.width+start)*a.n; hi=(y*a.width+l)*a.n
                sa,sb=aa[lo:hi],bb[lo:hi]
                if sa!=sb: changes+=sum(x!=z for x,z in zip(sa,sb))
            start=max(start,r)
    return changes
def repair(path):
    doc=fitz.open(path)
    source_text=[p.get_text() for p in doc]
    original_meta=doc.metadata or {}
    old_set=set().union(*(addresses(x) for x in source_text),*(addresses(str(v)) for v in original_meta.values()))
    if not old_set:
        if any(NEW in t for t in source_text):
            print(path.name+": already uses approved contact; unchanged")
            return
        raise RuntimeError(path.name+": expected contact not found; review required")
    if len(old_set)!=1:
        raise RuntimeError(path.name+": ambiguous contact; review required")
    old=next(iter(old_set))
    rects_by_page=[]
    original_render=[]
    fitz.TOOLS.set_small_glyph_heights(True)
    for page in doc:
        original_render.append(render(page))
        matches=page.search_for(old)
        expected=page.get_text().lower().count(old.lower())
        if len(matches)!=expected:
            raise RuntimeError(path.name+": contact geometry mismatch")
        spans=[s for block in page.get_text("dict")["blocks"] if "lines" in block for line in block["lines"] for s in line["spans"]]
        replacements=[]
        for rect in matches:
            candidates=[s for s in spans if fitz.Rect(s["bbox"]).intersects(rect)]
            if not candidates: raise RuntimeError(path.name+": missing original text style")
            span=max(candidates,key=lambda s:(fitz.Rect(s["bbox"])&rect).get_area())
            size=min(span["size"], rect.width/fitz.get_text_length(NEW,fontname="helv",fontsize=1))
            color=span["color"]
            rgb=tuple(((color>>shift)&255)/255 for shift in (16,8,0))
            baseline=span["origin"][1]
            replacements.append((rect,size,rgb,baseline))
            page.add_redact_annot(rect,fill=False,cross_out=False)
        if replacements:
            page.apply_redactions(images=0,graphics=0,text=0)
            for rect,size,rgb,baseline in replacements:
                page.insert_text((rect.x0,baseline),NEW,fontname="helv",fontsize=size,color=rgb,overlay=True)
        for link in page.get_links():
            uri=link.get("uri","")
            if uri and old.lower() in uri.lower():
                link["uri"]=re.sub(re.escape(old),NEW,uri,flags=re.I)
                page.update_link(link)
        rects_by_page.append(matches)
    doc.set_metadata({k:clean_string(v) if isinstance(v,str) else v for k,v in original_meta.items() if k not in {"format","encryption"}})
    if doc.get_xml_metadata():
        doc.del_xml_metadata()
    out=path.with_suffix(".sanitized.pdf")
    doc.save(out,garbage=4,deflate=True)
    doc.close()
    with fitz.open(out) as after:
        assert len(after)==len(source_text),path.name+": page count mismatch"
        for i,p in enumerate(after):
            new_text=p.get_text()
            assert not addresses(new_text),path.name+": residual personal contact"
            # PDF text order may change when replacement is appended. Compare
            # normalized content after removing the specific contact from both.
            before=normalize(re.sub(re.escape(old),"",source_text[i],flags=re.I))
            actual=normalize(new_text.replace(NEW,""))
            assert before==actual,path.name+": unexpected text change"
            assert diff_outside(original_render[i],render(p),rects_by_page[i])==0,path.name+": visual change outside contact area"
            for link in p.get_links():
                assert old.lower() not in link.get("uri","").lower()
        assert not addresses(str(after.metadata))
        # Check decompressed PDF objects and streams, not just visible text.
        for xref in range(1,after.xref_length()):
            obj=after.xref_object(xref,compressed=False)
            assert old.lower() not in obj.lower(),path.name+": residual PDF object"
            if after.xref_is_stream(xref):
                data=after.xref_stream(xref) or b""
                assert old.lower().encode() not in data.lower(),path.name+": residual PDF stream"
                assert old.lower().encode("utf-16-be") not in data,path.name+": residual UTF-16 PDF stream"
    out.replace(path)
    print(path.name+": contact replaced; text, page count, object and render checks passed")
for p in FILES:
    repair(p)
print("PASS: four approved PDF documents sanitized")
