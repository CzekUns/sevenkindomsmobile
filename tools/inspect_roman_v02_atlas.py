#!/usr/bin/env python3
"""Read-only V02 atlas contact sheet for human review; no generated frame mapping."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,math
root=Path(__file__).resolve().parents[1]
src=root/"mod/roman-atlas-v02-study/atlas-v02-review.png"
coords=root/"mod/roman-atlas-v02-study/atlas-v02-coordinates.png"
out=root/"mod/roman-atlas-v02-study/inspection"
out.mkdir(exist_ok=True,parents=True)
im=Image.open(src)
coord=Image.open(coords)
print("V02_IMAGE_INFO",json.dumps({"mode":im.mode,"size":im.size,"coordSize":coord.size,
                                 "info":str(im.info)[:350]}))
w,h=im.size
assert w>=512 and h>=512 and 0.8<w/h<1.3,im.size
mask=im.getchannel("A") if im.mode=="RGBA" else None
if mask:
   print("V02_ALPHA_INFO",json.dumps({"min":min(mask.getextrema()),"max":max(mask.getextrema()),
      "zeroFraction":round(sum(v==0 for v in mask.resize((64,64)).getdata())/4096,3)}))
# Render full atlas with labels and cells; this preview is for identification only.
def label_image(source, target,scale=0.7):
  ww,hh=source.size
  new=source.convert("RGB")
  if new.width>1400:
     new.thumbnail((1400,1400),Image.Resampling.LANCZOS)
  ratio=new.width/ww
  view=Image.new("RGB",(new.width+100,new.height+85),(33,36,43))
  view.paste(new,(60,35))
  d=ImageDraw.Draw(view)
  for col in range(17):
    x=60+round(new.width*col/16)
    d.line((x,35,x,35+new.height),fill=(191,181,137),width=1)
    if col<16:d.text((x+4,10),str(col+1),fill=(244,229,182))
  for row in range(17):
    y=35+round(new.height*row/16)
    d.line((60,y,60+new.width,y),fill=(191,181,137),width=1)
    if row<16:d.text((15,y+4),str(row+1),fill=(244,229,182))
  view.save(target,quality=83,optimize=True)
label_image(im,out/"v02-grid-small.jpg")
label_image(coord,out/"v02-coordinates-small.jpg")
# Half atlases with sufficient native detail for reading anatomy
for row in range(2):
 for col in range(2):
   part=im.crop((col*w//2,row*h//2,(col+1)*w//2,(row+1)*h//2)).convert("RGB")
   target=out/f"quadrant-R{row+1}-C{col+1}.jpg"
   part.save(target,quality=87,optimize=True)
   print("V02_QUADRANT",target.name,part.size,target.stat().st_size)
# Size diagnostic per 16x16, nontransparent bbox counts, no auto annotation
tiles=[]
for row in range(16):
 for col in range(16):
   bbox=(round(col*w/16),round(row*h/16),round((col+1)*w/16),round((row+1)*h/16))
   crop=im.crop(bbox).convert("RGBA")
   a=crop.getchannel("A")
   pixels=list(a.getdata())
   tiles.append({"row":row+1,"col":col+1,"alphaNonZero":sum(x>0 for x in pixels),
                 "fullyOpaque":sum(x==255 for x in pixels),"pixelCount":len(pixels)})
(out/"report.json").write_text(json.dumps({"size":im.size,"mode":im.mode,"tiles":tiles},indent=2))
