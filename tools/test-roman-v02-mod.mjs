import {chromium} from 'playwright';
import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
const root='http://127.0.0.1:8765/mod/';
const civs=['ROMAN','CELT','SAMNITE','ETRUSCAN','MONGOL','IBERIAN','BABYLON','CARTHAGE'];
const gods=['JUPITER','CERNUNNO','MAMERTE','TINIA','TENGRI','NETON','MARDUK','BAAL_HAM'];
const browser=await chromium.launch({headless:true,channel:'chrome',
  args:['--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader']});
const gamePaths=(v02)=>[
 ['/data/RESOURCE/STD.SET',v02?'mod/roman-v02-preview/STD.SET':'mod/god-shadow-candidate/STD.SET'],
 ...civs.map(n=>['/data/SPRITE/'+n+'.SPR',
   v02&&n==='ROMAN'?'mod/roman-v02-preview/ROMAN.SPR':
      'mod/sprite-restoration-candidate/'+n+'.SPR']),
 ...gods.map(n=>['/data/SPRITE/'+n+'.SPR','mod/god-shadow-candidate/'+n+'.SPR'])
];
async function test(v02){
 const page=await browser.newPage({viewport:{width:1280,height:960}});
 const errors=[];
 page.on('pageerror',e=>errors.push(String(e)));
 page.on('requestfailed',r=>errors.push('NETWORK '+r.url()+' '+r.failure()?.errorText));
 try{
  await page.goto(root+(v02?'?roman_v02=1':''),{waitUntil:'domcontentloaded',timeout:120000});
  await page.waitForFunction(()=>!document.getElementById('start').hidden,{timeout:180000});
  assert.equal(await page.locator('#romanV02Banner').isVisible(),v02,
     'V02 preview must be visibly labeled, standard MOD not labeled');
  await page.evaluate(()=>{document.documentElement.requestFullscreen=()=>Promise.resolve()});
  await page.locator('#start').click();
  await page.waitForFunction(()=>['installed','error'].includes(
      window.SevenKingdomsRestoredWalk?.status),{timeout:100000});
  const state=await page.evaluate(()=>window.SevenKingdomsRestoredWalk);
  assert.equal(state.status,'installed',JSON.stringify(state));
  assert.equal(state.romanAtlasV02,v02);
  assert.equal(state.loaded,17);
  for(const [target,file] of gamePaths(v02)){
   const raw=fs.readFileSync(file);
   const expected=crypto.createHash('sha256').update(raw).digest('hex');
   const actual=await page.evaluate(async p=>{
     const x=Module.FS.readFile(p);
     const digest=await crypto.subtle.digest('SHA-256',x);
     return Array.from(new Uint8Array(digest),c=>c.toString(16).padStart(2,'0')).join('');
   },target);
   assert.equal(actual,expected,'VFS SHA256 mismatch '+file);
  }
  // Start game by existing smoke-tested menu route; this does not assert that
  // a Roman soldier happened to spawn. Actual human Roman selection is still
  // a required visual-review step.
  if(v02) await page.screenshot({path:'mod/roman-v02-preview/flow-0-mainmenu.jpg',
                                 type:'jpeg',quality:68,fullPage:false});
  const rect=await page.locator('#canvas').boundingBox();
  assert(rect);
  const cpoint=(x,y)=>({x:rect.x+x/800*rect.width,y:rect.y+y/600*rect.height});
  let stage=0;
  // Step 3 is the ROMAN nationality button on the New Game configuration:
  // screenshot position 675,430 on 1280x960 -> native canvas 422,269.
  for(const [x,y] of [[420,230],[420,285],[422,269],[270,560]]){
    const p=cpoint(x,y);
    await page.mouse.click(p.x,p.y,{delay:80});
    await page.waitForTimeout(1150);
    if(v02) await page.screenshot({path:'mod/roman-v02-preview/flow-'+(++stage)+'-click.jpg',
                                   type:'jpeg',quality:68,fullPage:false});
  }
  await page.waitForTimeout(3500);
  if(v02) {
    // The small starter fort lies east of the Roman village (visible in the
    // selected Roman starting game). Inspect its garrison/recruit controls.
    const fort=cpoint(520,356);
    await page.mouse.click(fort.x,fort.y,{delay:80});
    await page.waitForTimeout(1600);
    await page.screenshot({path:'mod/roman-v02-preview/roman-starter-fort-selected.jpg',
                           type:'jpeg',quality:76,fullPage:false});
    // The fort interface shows a king garrisoned and a mobilize/exit icon in
    // the lower-right corner (native canvas roughly 761,529).
    const mobilize=cpoint(762,529);
    await page.mouse.click(mobilize.x,mobilize.y,{delay:80});
    await page.waitForTimeout(1800);
    await page.screenshot({path:'mod/roman-v02-preview/roman-mobilize-test.jpg',
                           type:'jpeg',quality:77,fullPage:false});
    // A separate leftmost group icon appears to mobilize the fort's troops.
    const all=cpoint(610,525);
    await page.mouse.click(all.x,all.y,{delay:90});
    await page.waitForTimeout(1600);
    await page.screenshot({path:'mod/roman-v02-preview/roman-fort-mobilize-all.jpg',
                           type:'jpeg',quality:77,fullPage:false});
    // The fort leader portrait is selectable; inspect whether its unit action
    // can release a soldier to the world (not assumed by this smoke test).
    const portrait=cpoint(614,342);
    await page.mouse.click(portrait.x,portrait.y,{delay:90});
    await page.waitForTimeout(1200);
    await page.screenshot({path:'mod/roman-v02-preview/roman-king-portrait-selected.jpg',
                           type:'jpeg',quality:77,fullPage:false});
    await page.mouse.click(all.x,all.y,{delay:90});
    await page.waitForTimeout(2200);
    await page.screenshot({path:'mod/roman-v02-preview/roman-after-king-sortie.jpg',
                           type:'jpeg',quality:77,fullPage:false});
  }
  await page.waitForTimeout(5500);
  const fault=await page.locator('#fault').textContent();
  assert.equal(fault?.trim(),'');
  assert.deepEqual(errors,[]);
  if(v02) await page.screenshot({path:'mod/roman-v02-preview/runtime-map-preview.jpg',
                                   type:'jpeg',quality:78,fullPage:false});
  console.log('ROMAN_V02_MOD_SMOKE_PASS',JSON.stringify({
    mode:v02?'opt-in V02':'normal MOD',files:17,metadata:'SFRAME+SPR loaded',gameFaults:0
  }));
 }finally{await page.close();}
}
try{await test(false);await test(true);}finally{await browser.close();}
