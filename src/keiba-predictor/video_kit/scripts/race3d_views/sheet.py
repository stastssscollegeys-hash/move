import os, sys
from pathlib import Path
from PIL import Image
d=Path(os.environ['SIM_DIR'])/'stills'; n=sys.argv[1:]
ims=[Image.open(d/f'{k.replace(":","_")}.jpg') for k in n]; ims=[i.resize((int(i.width/2),540)) for i in ims]
rows=[[]]
for i in ims:
    if sum(j.width for j in rows[-1])+i.width>1925: rows.append([])
    rows[-1].append(i)
o=Image.new('RGB',(1920,540*len(rows)))
for y,r in enumerate(rows):
    x=0
    for i in r: o.paste(i,(x,540*y)); x+=i.width
o.save(d/'_sheet.jpg',quality=86)
