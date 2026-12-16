import sys
from pptx import Presentation

PH_TYPE = {0:'TITLE',1:'BODY',2:'CENTER_TITLE',3:'SUBTITLE',4:'DATE',5:'SLIDE_NUMBER',
           6:'FOOTER',7:'HEADER',8:'OBJECT',9:'CHART',10:'TABLE',18:'PICTURE'}

prs = Presentation(sys.argv[1])
print("slides:", len(prs.slides.__iter__.__self__._sldIdLst) if hasattr(prs.slides,'_sldIdLst') else len(list(prs.slides)))
print("masters:", len(prs.slide_masters))
for mi, m in enumerate(prs.slide_masters):
    print(f"MASTER {mi}: {m.name!r}  layouts={len(list(m.slide_layouts))}")
    for li, lay in enumerate(m.slide_layouts):
        phs = list(lay.placeholders)
        print(f"  [{li}] {lay.name!r}  ({len(phs)} ph)")
        for ph in phs:
            t = ph.placeholder_format.type
            tn = PH_TYPE.get(int(t) if t is not None else -1, f'?{t}')
            print(f"       idx={ph.placeholder_format.idx:<3} type={tn:<12} name={ph.name!r}")
