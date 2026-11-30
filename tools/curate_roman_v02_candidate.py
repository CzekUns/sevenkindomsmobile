#!/usr/bin/env python3
"""V02 sprite candidates for human curation. NO silent atlas-to-SACTION mapping."""
from collections import Counter,deque
from statistics import median
from pathlib import Path
import math,json
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/"mod/roman-atlas-v02-study"
OUT=FOLDER/"candidates"
OUT.mkdir(parents=True,exist_ok=True)
im=Image.open(FOLDER/"atlas-v02-review.png").convert("RGB")
approved=Image.open(FOLDER/"roman-D3-F01-indexed-candidate.png")
w,h=im.size
assert w==1254 and h==1254
print("APPROVED_F01",approved.mode,approved.size)
pal=approved.getpalette()
print("APPROVED_PALETTE",bool(pal),[pal[i*3:i*3+3] for i in [0,1,16,40,120,223,224,225,230,231,247,255]] if pal else [])
print("APPROVED_PIXEL_IDS",Counter(approved.getdata()).most_common(35))
assert pal and len(pal)>=256*3,"F01 indexed PNG must carry native PAL_STD"
def cell(row,col):
    assert 1<=row<=16 and 1<=col<=16
    return im.crop((round((col-1)*w/16),round((row-1)*h/16),
                    round(col*w/16),round(row*h/16)))

def threshold(c):
    rgb=c.load(); W,H=c.size
    border=[]
    for y in range(H):
      for x in range(W):
        if x<5 or y<5 or x>=W-5 or y>=H-5:
          border.append(rgb[x,y])
    bg=tuple(int(median([p[i] for p in border])) for i in range(3))
    mask=Image.new("L",c.size,0);mp=mask.load()
    candidates=0
    for y in range(H):
      for x in range(W):
        r,g,b=rgb[x,y]
        dist=max(abs(r-bg[0]),abs(g-bg[1]),abs(b-bg[2]))
        euclid=math.sqrt((r-bg[0])**2+(g-bg[1])**2+(b-bg[2])**2)
        if dist>22 and euclid>34:
          mp[x,y]=255;candidates+=1
    # Retain central connected components, excluding off-cell speckles.
    seen=set(); comps=[]
    for y in range(H):
      for x in range(W):
        if not mp[x,y] or (x,y) in seen:continue
        queue=deque([(x,y)]);seen.add((x,y));comp=[]
        while queue:
          xx,yy=queue.popleft();comp.append((xx,yy))
          for dx,dy in ((-1,0),(1,0),(0,-1),(0,1),(-1,-1),(1,1),(1,-1),(-1,1)):
            nx,ny=xx+dx,yy+dy
            if (0<=nx<W and 0<=ny<H and mp[nx,ny] and (nx,ny) not in seen):
              seen.add((nx,ny));queue.append((nx,ny))
        comps.append(comp)
    keep=[p for comp in comps if len(comp)>35 for p in comp]
    if not keep:
      comp=max(comps,key=len,default=[])
      keep=comp
    cleaned=Image.new("L",c.size,0);cp=cleaned.load()
    for x,y in keep:cp[x,y]=255
    # Fill background-colored holes completely surrounded by foreground
    # only if they are interior to the silhouette, never extend the edges.
    for y in range(2,H-2):
      for x in range(2,W-2):
        if cp[x,y]:continue
        if all(any(cp[x+dx*k,y+dy*k]>0 for k in (1,2))
               for dx,dy in ((-1,0),(1,0),(0,-1),(0,1))):
          cp[x,y]=255
    rgba=c.convert("RGBA");rgba.putalpha(cleaned)
    bbox=cleaned.getbbox()
    if not bbox:return None,{"background":bg,"components":len(comps),"foreground":0}
    left,top,right,bottom=bbox
    left=max(0,left-1);top=max(0,top-1);right=min(W,right+1);bottom=min(H,bottom+1)
    return rgba.crop((left,top,right,bottom)),{
      "background":bg,"components":len(comps),"foreground":len(keep),
      "bbox":[left,top,right,bottom]}

def palette_quantize(rgba):
    palette=[tuple(pal[i*3:i*3+3]) for i in range(256)]
    allowed=[i for i in range(1,248) if not 224<=i<=231]
    out=Image.new("P",rgba.size,255);out.putpalette(pal);dst=out.load()
    q=rgba.load()
    cache={}
    team=0
    for y in range(rgba.height):
      for x in range(rgba.width):
        r,g,b,a=q[x,y]
        if a<128:continue
        # Magenta plume/shield is a recognizable variable team-color marker.
        # Explicitly remap it to E0-E7, never recolor sword/skin/tunic in that range.
        if r>=95 and b>60 and r>g*1.48 and b>g*1.20:
          idx=224+max(0,min(7,round(((r+b)/2-75)/22)))
          team+=1
        else:
          color=(r,g,b)
          if color in cache:idx=cache[color]
          else:
            idx=min(allowed,key=lambda i:(palette[i][0]-r)**2*0.30+
                  (palette[i][1]-g)**2*0.53+(palette[i][2]-b)**2*0.17)
            cache[color]=idx
        dst[x,y]=idx
    return out,team
sel=[(1,c) for c in range(1,9)]+[(r,c) for r in (2,3,4) for c in range(1,17)]
images={}
report={}
for row,col in sel:
   cut,meta=threshold(cell(row,col))
   if cut is None:continue
   indexed,team=palette_quantize(cut)
   images[(row,col)]=(cut,indexed)
   report[f"R{row}C{col}"]={**meta,"size":cut.size,"teamIndexPixels":team}
   if row==1 or (col in (4,12) and row<=4):
     indexed.save(OUT/f"R{row:02d}-C{col:02d}-indexed.png")
def sheet(choices,path):
   pw,ph=190,200
   sh=Image.new("RGB",(pw*len(choices),ph*2),(24,27,34))
   d=ImageDraw.Draw(sh)
   for i,(r,c) in enumerate(choices):
     if (r,c) not in images:continue
     original,indexed=images[(r,c)]
     for j,imx in enumerate((original,indexed.convert("RGBA"))):
       xx=i*pw;yy=j*ph
       d.rectangle((xx+2,yy+2,xx+pw-4,yy+ph-5),fill=(59,62,69))
       if j==1:
         imx=Image.new("RGBA",indexed.size,(0,0,0,0))
         raw=indexed.load(); p=imx.load()
         for y in range(indexed.height):
           for x in range(indexed.width):
             v=raw[x,y]
             if v!=255:p[x,y]=(*tuple(pal[v*3:v*3+3]),255)
       imx=imx.resize((imx.width*3,imx.height*3),Image.Resampling.NEAREST)
       if imx.width>pw-8 or imx.height>ph-32:
         sc=min((pw-8)/imx.width,(ph-32)/imx.height)
         imx=imx.resize((int(imx.width*sc),int(imx.height*sc)),Image.Resampling.NEAREST)
       sh.paste(imx,(xx+(pw-imx.width)//2,yy+25),imx)
       d.text((xx+5,yy+5),f"R{r}C{c} "+("RGB cut" if j==0 else "indexed PAL"),fill=(244,226,178))
   sh.save(path)
sheet([(1,c) for c in range(1,9)],OUT/"idle-eight-RGB-vs-indexed.png")
sheet([(r,c) for r in (2,3,4) for c in (4,12)],OUT/"SE-manual-six-RGB-vs-indexed.png")
(OUT/"report.json").write_text(json.dumps(report,indent=2))
print("V02_CONVERSION_REPORT",json.dumps({"n":len(images),"example":{k:v for k,v in report.items() if k in ["R1C4","R2C4","R2C12","R3C4","R4C4"]}},indent=2))
