#!/usr/bin/env python3
"""Curated and explicitly limited V02 ROMAN preview, never an inferred full atlas."""
from pathlib import Path
import json,struct,hashlib,sys
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parent))
from restore_walk_frames import tables,decode,encode,sha
from curate_roman_v02_candidate import cell,threshold,palette_quantize,approved,pal
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"mod/roman-v02-preview"
OUT.mkdir(parents=True,exist_ok=True)
STD=ROOT/"mod/god-shadow-candidate/STD.SET"
SPR=ROOT/"mod/sprite-restoration-candidate/ROMAN.SPR"
std0=STD.read_bytes();spr0=SPR.read_bytes()
std=bytearray(std0)
sprites,actions,frames=tables(std)
rom=sprites["ROMAN"]
roman_acts=actions[rom["first"]-1:rom["first"]-1+rom["count"]]
orig_frames={f["id"]:f for f in frames if f["name"]=="ROMAN"}
# Reviewed orientation in V02 R1,C1..8: back, back-right, right, 
# front-right, front, front-left, left, back-left.
# These are STANDING frames only; row 1 c9..14 are death, not standing.
IDLE_CELLS={
  0:(1,1),1:(1,2),2:(1,3),3:(1,4),
  4:(1,5),5:(1,6),6:(1,7),7:(1,8)
}
# D3 animation and guard-frame assignments are explicitly curated;
# cells R2/R3/R4 repeat near-identical gestures, acknowledged in QA.
# D3/F01 uses the APPROVED indexed frame instead of any generated draft.
CURATED_ACTIONS={
  ("M",3):["APPROVED_D3_F01",(2,12),(3,4),(3,12),(4,4),(4,12)],
  ("G",3):[(11,4),(11,12),(12,4),(12,12),(13,4)],
  ("GM",3):[(14,4),(14,12),(15,4),(15,12),(16,4),(16,12)]
}
def native_image(src):
  if src=="APPROVED_D3_F01":
    img=approved.copy()
    assert img.mode=="P" and img.size==(38,57)
  else:
    row,col=src
    raw,info=threshold(cell(row,col))
    assert raw is not None,("empty atlas cell",src)
    img,team=palette_quantize(raw)
    assert team>5,("missing remappable colors",src,team)
  assert img.width<=60 and img.height<=70,(src,img.size)
  assert all(v<248 or v==255 for v in img.tobytes()),"Unencodable index"
  assert any(224<=v<=231 for v in img.tobytes()),"Faction remap missing"
  return Image.frombytes("L",img.size,img.tobytes())
mapping={};lookup={};report=[]
def replace_action(action,dir,refs):
  matches=[a for a in roman_acts if a["act"]==action and a["dir"]==dir]
  assert len(matches)==1,(action,dir,matches)
  a=matches[0]
  assert len(refs)==a["count"],(action,dir,a["count"],len(refs))
  target_ids=list(range(a["first"],a["first"]+a["count"]))
  baseline=orig_frames[target_ids[0]]
  base_x,base_y,base_w,base_h=(baseline[k] for k in ("x","y","w","h"))
  for fid,src in zip(target_ids,refs):
    img=native_image(src)
    w,h=img.size
    x=base_x+round((base_w-w)/2)
    y=base_y+(base_h-h)
    assert -100<x<100 and -100<y<100
    mapping[fid]=(img,x,y,src,action,dir)
    lookup[fid]=sha(img)
    report.append({"frameId":fid,"action":action,"direction":dir,"source":src,
       "w":w,"h":h,"x":x,"y":y,"sha256":sha(img)})
for d,src in IDLE_CELLS.items():
  replace_action("S",d,[src])
for (action,d),src in CURATED_ACTIONS.items():
  replace_action(action,d,src)
assert len(mapping)==25
# Rewrite only ROMAN archive records, copying original encoded byte stream for
# untouched frames. ROMAN SFRAME relative data pointers must be recalculated.
out=bytearray()
for f in sorted(orig_frames.values(),key=lambda z:z["id"]):
  if f["id"] in mapping:
    img,x,y,src,action,d=mapping[f["id"]]
    payload=encode(img)
    for field,off,length,value in (("x",14,4,x),("y",18,4,y),
                                   ("w",22,3,img.width),("h",25,3,img.height)):
      ascii=str(value).rjust(length).encode("ascii")
      assert len(ascii)==length,(field,ascii,value)
      std[f["row"]+off:f["row"]+off+length]=ascii
  else:
    size=struct.unpack_from("<I",spr0,f["off"])[0]
    payload=spr0[f["off"]+4:f["off"]+4+size]
  offset=len(out)
  out+=struct.pack("<I",len(payload))+payload
  struct.pack_into("<I",std,f["row"]+36,offset)
(OUT/"ROMAN.SPR").write_bytes(out)
(OUT/"STD.SET").write_bytes(std)
new_sp,new_act,new_fr=tables(std)
assert new_sp==sprites and new_act==actions
assert len(new_fr)==len(frames)
# Non-Roman table bytes must remain byte-identical and *every untouched Roman
# frame* must have pixel-identical raster.
mirror=bytearray(std0)
for f in orig_frames.values():
  struct.pack_into("<I",mirror,f["row"]+36,struct.unpack_from("<I",std,f["row"]+36)[0])
for f in orig_frames.values():
  if f["id"] in mapping:
    for off,length in ((14,4),(18,4),(22,3),(25,3)):
      mirror[f["row"]+off:f["row"]+off+length]=std[f["row"]+off:f["row"]+off+length]
assert mirror==std,"An unselected resource or non-Roman sprite index changed"
new_frames={f["id"]:f for f in new_fr if f["name"]=="ROMAN"}
for fid,f in orig_frames.items():
  old,_=decode(spr0,f["off"],(f["w"],f["h"]))
  nf=new_frames[fid]
  transformed,_=decode(out,nf["off"],(nf["w"],nf["h"]))
  if fid in mapping:
     assert sha(transformed)==lookup[fid]
  else:
     assert sha(transformed)==sha(old),("Unselected bitmap changed",fid)
# Save actual indexed native PNG for every mapped cell, not merely source crop.
frame_dir=OUT/"frames";frame_dir.mkdir(exist_ok=True)
for fid,(img,x,y,src,action,d) in mapping.items():
  color=Image.frombytes("P",img.size,img.tobytes())
  color.putpalette(pal)
  color.save(frame_dir/f"ROMAN-{action}-D{d}-ID{fid}.png")
sha_list=[r["sha256"] for r in report]
summary={
 "source":"PR22 atlas-v02-review.png + approved roman-D3-F01-indexed-candidate.png",
 "explicitlyMappedFrames":len(mapping),"romanTotalFrames":len(orig_frames),
 "uniqueMappedBitmaps":len(set(sha_list)),
 "unchangedRomanFrames":len(orig_frames)-len(mapping),
 "otherCivAndDeityTablesUntouched":True,
 "modes":{"S":8,"M D3":6,"G D3":5,"GM D3":6},
 "limitations":["NOT complete 256-cell atlas","generated poses repeat",
  "motion and combat fidelity unapproved","A1/A2 and other directions retain original art",
  "manual review required, do not merge legacy PR22"],
 "mapping":report
}
(OUT/"REPORT.json").write_text(json.dumps(summary,indent=2))
print("ROMAN_V02_NATIVE_PASS",json.dumps({k:v for k,v in summary.items() if k not in ("mapping","limitations")}))
print("ROMAN_V02_NATIVE_LENGTHS",len(out),len(std))
