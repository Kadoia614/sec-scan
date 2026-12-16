"""Post-process the pptxgenjs output so it is a valid, parser-ready template:
   0) add the slideMaster content-type Override pptxgenjs 3.12 forgets
      (without it python-pptx <1.1 reads the master as a generic Part),
   1) give picture placeholders an explicit type="pic" (pptxgenjs omits it),
   2) remove all slides so the template ships layouts-only.
"""
import os, sys, zipfile
from pptx import Presentation

PPH = "http://schemas.openxmlformats.org/presentationml/2006/main"
RELNS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
src = sys.argv[1]

# ---- 0) repair [Content_Types].xml at the zip level ----
MASTER_OVR = ('<Override PartName="/ppt/slideMasters/slideMaster1.xml" '
              'ContentType="application/vnd.openxmlformats-officedocument.'
              'presentationml.slideMaster+xml"/>')
tmp = src + ".fix"
with zipfile.ZipFile(src) as zin:
    entries = [(i, zin.read(i.filename)) for i in zin.infolist()]
with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
    for info, data in entries:
        if info.filename == "[Content_Types].xml":
            txt = data.decode("utf-8")
            if "slideMaster+xml" not in txt:
                txt = txt.replace("</Types>", MASTER_OVR + "</Types>")
            data = txt.encode("utf-8")
        zout.writestr(info, data)
os.replace(tmp, src)

# ---- 1) + 2) with python-pptx ----
prs = Presentation(src)

fixed = 0
for master in prs.slide_masters:
    for layout in master.slide_layouts:
        for ph in layout.shapes._spTree.iter(f"{{{PPH}}}ph"):
            if ph.get("type") is None:
                ph.set("type", "pic")
                fixed += 1

removed = 0
sldIdLst = prs.slides._sldIdLst
while len(sldIdLst) > 0:
    rId = sldIdLst[0].get(f"{{{RELNS}}}id")
    try:
        prs.part.drop_rel(rId)
    except Exception:
        pass
    sldIdLst.remove(sldIdLst[0])
    removed += 1

prs.save(src)
print(f"master content-type repaired; pic placeholders typed: {fixed}; "
      f"slides removed: {removed}")
