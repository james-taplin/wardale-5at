// Staged128 browser gates. Do not run before the final assets128 export/prepare.
const fs=require('fs'), path=require('path'), crypto=require('crypto');
const {chromium}=require('C:/Users/USER/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const VIEWER='C:/Users/USER/Desktop/5AT Interactive 3D Review';
function arg(name,fallback){const i=process.argv.indexOf('--'+name);return i<0?fallback:process.argv[i+1];}
const assets=path.resolve(arg('assets',process.env.FIVEAT_VIEWER_ASSETS||path.join(VIEWER,'assets128')));
const out=path.resolve(arg('out',process.env.FIVEAT_VIEWER_OUT||path.resolve(__dirname,'../../reference/cp128_viewer')));
const timeout=Number(arg('timeout',process.env.FIVEAT_VIEWER_TIMEOUT||'180000'));
const sha=file=>crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
function requireTrue(ok,message){if(!ok)throw new Error(message);}
function proveFiles(metadata,provenance){
 const unique=new Map();
 for(const theme of metadata.themes)for(const material of theme.materials)for(const kind of ['albedo','normal','mr','ao']){
  const d=material[kind];if(!d)continue;
  requireTrue(typeof d.file==='string'&&d.file.length>0,'Empty texture descriptor survived preparation');
  const file=path.resolve(assets,d.file);requireTrue(file.startsWith(assets+path.sep),'Texture path escaped staging');
  requireTrue(fs.existsSync(file)&&sha(file)===d.sha256,'Stale/missing staged texture '+d.file);unique.set(file,d.sha256);
 }
 for(const row of provenance){
  requireTrue(sha(row.viewer)===row.viewer_sha256,'Viewer provenance hash changed '+row.viewer);
  if(row.source){requireTrue(sha(row.source)===row.source_sha256,'Source paint changed '+row.source);
   if(row.kind!=='mr')requireTrue(row.viewer_sha256===row.source_sha256,'Non-MR paint copy differs');}
 }
 requireTrue(sha(path.join(assets,'geometry.bin'))===metadata.geometrySHA256,'Geometry bytes differ from prepare receipt');
 return [...unique].sort((a,b)=>a[0].localeCompare(b[0]));
}

(async()=>{
 // Fail before creating a browser if final staged assets are absent/stale.
 const metadata=JSON.parse(fs.readFileSync(path.join(assets,'model.json'),'utf8'));
 const provenance=JSON.parse(fs.readFileSync(path.join(assets,'texture-provenance.json'),'utf8'));
 requireTrue(metadata.viewerRevision==='128-staged','Not prepared staged128 metadata');
 requireTrue(metadata.aoControl?.clayUsesPrivateDomains===true,'Clay private-AO contract absent');
 requireTrue(!fs.existsSync(out),'Use a fresh browser-validation output directory');
 const beforeHashes=proveFiles(metadata,provenance);fs.mkdirSync(out,{recursive:true});
 const base=arg('url',process.env.FIVEAT_VIEWER_URL||new URL(assets.endsWith('assets128_all')?'review128_all.html':'review128.html',fs.readFileSync(path.join(VIEWER,'viewer-url.txt'),'utf8').trim()).href);
 const url=new URL(base);requireTrue(['127.0.0.1','localhost','[::1]'].includes(url.hostname),'This validator is for the local staged viewer');
 const checks=[],errors=[],aoComparisons=[];let publicAOCalibration;
 const browser=await chromium.launch({headless:true,executablePath:[
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Google/Chrome/Application/chrome.exe',chromium.executablePath()
 ].find(p=>fs.existsSync(p)),args:['--enable-unsafe-swiftshader']});
 const page=await browser.newPage({viewport:{width:1440,height:1050},deviceScaleFactor:1});
 page.setDefaultTimeout(timeout);
 page.on('pageerror',e=>errors.push(String(e)));
 page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
 async function loaded(finish){await page.waitForFunction(id=>window.viewerState?.ready&&(!id||window.viewerState.finish===id),finish,{timeout});}
 async function frame(name){
  return page.evaluate(key=>{
   const a=window.viewerAPI,r=a.renderer,c=r.domElement,gl=r.getContext();
   r.setRenderTarget(null);r.render(a.scene,a.camera);gl.finish();
   const data=new Uint8Array(c.width*c.height*4);gl.readPixels(0,0,c.width,c.height,gl.RGBA,gl.UNSIGNED_BYTE,data);
   const camera=JSON.stringify([a.camera.position.toArray(),a.camera.quaternion.toArray(),a.controls.target.toArray(),a.camera.fov]);
   const aoTextures=JSON.stringify(a.materials.filter(m=>m.aoMap).map(m=>[m.aoMap.uuid,m.aoMap.image.currentSrc||m.aoMap.image.src||'preview-canvas',m.aoMap.channel,m.aoMap.repeat.toArray(),m.aoMap.offset.toArray()]));
   let sum=0;for(let i=0;i<data.length;i+=4)sum+=.2126*data[i]+.7152*data[i+1]+.0722*data[i+2];
   window.__viewer128Frames??={};window.__viewer128Frames[key]={data,camera,aoTextures,width:c.width,height:c.height};
   return {meanLuma:sum/(data.length/4),pixels:data.length/4,camera,aoTextures};
  },name);
 }
 async function modes(finish,view){
  await page.evaluate(v=>{window.viewerAPI.controls.enableDamping=false;window.viewerAPI.view(v);window.__viewer128Frames={};},view);
  const values=[];
  for(const [value,label] of [['0','off'],['0.7','normal'],['1','strong']]){
   await page.selectOption('#ao',value);
   await page.waitForFunction(v=>window.viewerState?.ready&&window.viewerState.aoStrength===Number(v),value);
   const record=await frame(label);values.push(record);
   const actual=await page.evaluate(()=>window.viewerAPI.materials.every(m=>m.aoMapIntensity===(m.aoMap?(m.userData.packedAO?window.viewerState.aoStrength:m.userData.nativeAOStrength??1):0)));
   requireTrue(actual,'AO uniform does not match selection');
   await page.screenshot({path:path.join(out,`${finish}-${view}-${label}.png`)});
  }
  const cameraValues=values.map(x=>JSON.parse(x.camera).flat());
  const cameraDelta=Math.max(...cameraValues.flatMap(row=>row.map((v,i)=>Math.abs(v-cameraValues[0][i]))));
  requireTrue(cameraDelta<1e-9,'AO comparison camera changed, maximum component delta '+cameraDelta);
  requireTrue(values.every(x=>x.aoTextures===values[0].aoTextures),'AO selection swapped/reloaded bake textures');
  const comparison=await page.evaluate(()=>{
   const f=window.__viewer128Frames;function diff(a,b){let sum=0,changed=0,max=0;for(let i=0;i<a.length;i+=4){let d=0;for(let k=0;k<3;k++){const x=Math.abs(a[i+k]-b[i+k]);sum+=x;max=Math.max(max,x);d=Math.max(d,x);}if(d>0)changed++;}return{meanAbs:sum/(a.length/4*3),changedPixels:changed,max};}
   const result={offNormal:diff(f.off.data,f.normal.data),normalStrong:diff(f.normal.data,f.strong.data),offStrong:diff(f.off.data,f.strong.data)};
   window.__viewer128Frames={};return result;
  });
  requireTrue(comparison.offStrong.changedPixels>Math.max(8,values[0].pixels*.00001)&&comparison.offStrong.meanAbs>.005,'No meaningful AO positive control for '+finish+'/'+view);
  requireTrue(comparison.normalStrong.changedPixels>4,'Normal and Strong do not differ for '+finish+'/'+view);
  requireTrue(values[0].meanLuma+.02>=values[1].meanLuma&&values[1].meanLuma+.02>=values[2].meanLuma,'AO strength made the average frame brighter');
  aoComparisons.push({finish,view,meanLuma:values.map(x=>x.meanLuma),...comparison,sameCamera:true,maxCameraComponentDelta:cameraDelta,sameBakeTextureObjects:true,publicAOStrengthInvariant:true});
  checks.push(`${finish}/${view}: Off/Normal0.7/Strong1 positive image controls; fixed camera; unchanged bake textures`);
 }
 try{
  // Select preview as soon as markup exists; full resolution is exercised last.
  await page.goto(url.href,{waitUntil:'commit'});await page.waitForSelector('#quality');await page.selectOption('#quality','light');await loaded();
  await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('2K preview'));
  const state=await page.evaluate(()=>window.viewerState);
  requireTrue(state.source===metadata.bundleSHA256,'Browser loaded a different candidate');
  requireTrue(state.aoDomains.length===4&&state.publicAOMaterialCount===2,'Private four-domain/public lens AO counts differ');
  const finishes=await page.locator('#finish option').evaluateAll(rows=>rows.map(x=>x.value));
  requireTrue(JSON.stringify(finishes)===JSON.stringify(['clay','DVRT','DVRT_New','ConceptRoyalBlue','ConceptWhiteLine']),'Finish list changed');
  checks.push('Prepared final candidate, all five finish options, four private AO domains/two public lens materials and2K preview loaded');
  publicAOCalibration=await page.evaluate(async()=>{
   const THREE=await import('three'),a=window.viewerAPI,r=a.renderer;
   const target=new THREE.WebGLRenderTarget(32,32,{type:THREE.UnsignedByteType,depthBuffer:false,stencilBuffer:false});
   target.texture.colorSpace=THREE.LinearSRGBColorSpace;
   const data=new Uint8Array(16),texture=new THREE.DataTexture(data,4,1,THREE.RGBAFormat);
   texture.colorSpace=THREE.NoColorSpace;texture.minFilter=texture.magFilter=THREE.NearestFilter;
   texture.wrapS=texture.wrapT=THREE.RepeatWrapping;texture.channel=0;
   const material=new THREE.MeshStandardMaterial({color:0xffffff,metalness:0,roughness:1,aoMap:texture,aoMapIntensity:1});
   a.applyAOContract(material,false);
   const geometry=new THREE.PlaneGeometry(2,2),scene=new THREE.Scene(),camera=new THREE.OrthographicCamera(-1,1,1,-1,.1,10);
   scene.add(new THREE.Mesh(geometry,material),new THREE.AmbientLight(0xffffff,1));camera.position.z=2;
   const oldTarget=r.getRenderTarget(),oldTone=r.toneMapping,oldSpace=r.outputColorSpace;
   const oldClear=r.getClearColor(new THREE.Color()),oldAlpha=r.getClearAlpha();
   function fill(greens){for(let i=0;i<4;i++)data.set([26,Math.round(greens[i]*255),230,255],i*4);texture.needsUpdate=true;}
   function sample(){r.setRenderTarget(target);r.render(scene,camera);const p=new Uint8Array(4);r.readRenderTargetPixels(target,16,16,1,1,p);return(p[0]+p[1]+p[2])/(3*255);}
   try{
    r.toneMapping=THREE.NoToneMapping;r.outputColorSpace=THREE.LinearSRGBColorSpace;r.setClearColor(0,1);
    fill([1,1,1,1]);const white=sample();fill([.5,.5,.5,.5]);const half=sample();fill([0,0,0,0]);const black=sample();
    fill([1,.5,0,.75]);texture.repeat.set(.5,.7);texture.offset.set(.125,.25);const transformedHalf=sample();
    texture.offset.set(.5,.25);const transformedThreeQuarter=sample();
    texture.repeat.set(1,1);texture.offset.set(0,0);const untransformedZero=sample();
    if(!(white>.02&&Math.abs(half/white-.5)<.025&&black<.004&&Math.abs(transformedHalf/white-.5)<.025&&Math.abs(transformedThreeQuarter/white-.75)<.025&&untransformedZero<.004))
     throw new Error('Public AO green/transformed UV0 controls failed '+JSON.stringify({white,half,black,transformedHalf,transformedThreeQuarter,untransformedZero}));
    return{white,half,black,transformedHalf,transformedThreeQuarter,untransformedZero,greenChannelWithUnequalRedBlue:true,uv0RepeatOffsetPositiveControls:true,linearRGBA8Readback:true};
   }finally{
    r.setRenderTarget(oldTarget);r.toneMapping=oldTone;r.outputColorSpace=oldSpace;r.setClearColor(oldClear,oldAlpha);
    target.dispose();texture.dispose();material.dispose();geometry.dispose();r.render(a.scene,a.camera);
   }
  });
  checks.push('Public AO uses linear green and UV0 repeat/offset positive controls; private AO presets retain its native strength');
  const canvas=page.locator('canvas').first(),box=await canvas.boundingBox();
  const position=await page.evaluate(()=>window.viewerAPI.camera.position.toArray());
  await page.mouse.move(box.x+box.width*.55,box.y+box.height*.5);await page.mouse.down();await page.mouse.move(box.x+box.width*.67,box.y+box.height*.53,{steps:12});await page.mouse.up();await page.waitForTimeout(400);
  requireTrue(JSON.stringify(position)!==JSON.stringify(await page.evaluate(()=>window.viewerAPI.camera.position.toArray())),'Orbit failed');
  const distance=await page.evaluate(()=>window.viewerAPI.camera.position.distanceTo(window.viewerAPI.controls.target));await page.mouse.wheel(0,-360);await page.waitForTimeout(400);
  requireTrue((await page.evaluate(()=>window.viewerAPI.camera.position.distanceTo(window.viewerAPI.controls.target)))<distance,'Zoom failed');
  const target=await page.evaluate(()=>window.viewerAPI.controls.target.toArray());
  await page.mouse.down({button:'right'});await page.mouse.move(box.x+box.width*.6,box.y+box.height*.57,{steps:8});await page.mouse.up({button:'right'});await page.waitForTimeout(400);
  requireTrue(JSON.stringify(target)!==JSON.stringify(await page.evaluate(()=>window.viewerAPI.controls.target.toArray())),'Pan failed');checks.push('Orbit, wheel zoom and right-drag pan work');
  for(const finish of finishes){
   await page.selectOption('#finish',finish);await loaded(finish);
   if(finish==='clay'){
    const clay=await page.evaluate(()=>{
     const a=window.viewerAPI,expected=a.metadata.themes[0].materials;return{state:window.viewerState,
      exactLayout:a.materials.every((m,i)=>m.userData.isClay&&m.userData.aoFile===(expected[i].ao?.file||null)&&(!m.aoMap||m.aoMap.channel===(expected[i].packedAO?2:0))),
      paintFree:a.materials.every(m=>!m.map&&!m.normalMap&&!m.metalnessMap&&!m.roughnessMap)};
    });
    requireTrue(clay.state.clayRetainsPrivateAO&&clay.state.aoDomains.length>1&&clay.exactLayout&&clay.paintFree,'Clay lost private per-domain AO or kept paint maps');checks.push('Clay removes paint/bump/MR and preserves exact private domain/channel layout');
   }
   await modes(finish,'front');
   if(finish==='clay'||finish==='ConceptWhiteLine')await modes(finish,'cab');
  }
  await page.check('#wire');requireTrue(await page.evaluate(()=>window.viewerAPI.materials.every(m=>m.wireframe)),'Wireframe did not apply');await page.uncheck('#wire');checks.push('Wireframe toggles all active materials');
  for(const view of ['whole','front','boiler','cab','cubby','steps','gear','left'])await page.click('[data-view='+view+']');
  await page.click('#reset');requireTrue((await page.evaluate(()=>window.viewerState.view))==='whole','Reset failed');checks.push('All presets and reset remain available');
  await page.selectOption('#ao','0.7');await page.selectOption('#quality','full');await loaded('ConceptWhiteLine');
  await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('original map resolution'),null,{timeout});
  const resolutions=await page.evaluate(()=>window.viewerAPI.materials.filter(m=>m.map).map(m=>[m.name,m.map.image.width,m.map.image.height]));
  requireTrue(resolutions.some(x=>x[1]===4096&&x[2]===4096),'Full-resolution4K paint did not load');
  await page.click('[data-view=front]');await page.screenshot({path:path.join(out,'white-full4k-front.png')});checks.push('Full-resolution4K White Line reload works');
  const afterHashes=proveFiles(metadata,provenance);requireTrue(JSON.stringify(beforeHashes)===JSON.stringify(afterHashes),'Staged texture files changed while browsing');checks.push('Repeated actual texture/source/geometry hash checks remain exact');
  if(metadata.compaction){
   requireTrue(metadata.checks.some(x=>x.includes('Compaction negative fixture')),'Exporter negative fixture missing');
   requireTrue(metadata.compaction.reduce((n,x)=>n+x.usedVertices,0)===metadata.vertices,'Compaction used-vertex counts differ');
   requireTrue(metadata.compaction.reduce((n,x)=>n+x.triangleCorners/3,0)===metadata.triangles,'Compaction changed triangle count');
   requireTrue(metadata.compaction.every(x=>x.attributeChecks===x.triangleCorners*11),'Corner attribute audit incomplete');checks.push('Indexed-compaction counts, negative fixture and corner audits recorded');
  }
  await page.selectOption('#finish','DVRT_New');await loaded('DVRT_New');
  await page.selectOption('#ao','1');await page.click('#reset');
  await page.waitForFunction(()=>window.viewerState?.ready&&window.viewerState.finish==='DVRT_New'&&window.viewerState.aoStrength===1&&window.viewerState.view==='whole');
  await page.screenshot({path:path.join(out,'final-dvrt-new-strong-whole.png')});
  requireTrue((await page.locator('#quality').inputValue())==='full','Final resolution must remain full');
  checks.push('Final view reset to whole locomotive, DVRT New, Strong1.0 AO and original map resolution');
  for(const view of ['drains','floor','rear','gauges','cabinet','louvers','springs']){
   await page.click('[data-view='+view+']');
   requireTrue((await page.evaluate(()=>window.viewerState.view))===view,'Polish detail preset failed: '+view);
   await page.waitForTimeout(300);
   await page.screenshot({path:path.join(out,'polish-'+view+'.png')});
  }
  await page.click('#reset');checks.push('All seven corrected detail presets and final reset work');
  requireTrue(!errors.length,errors.join('\n'));
  fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify({status:'passed',url:url.href,bundleSHA256:metadata.bundleSHA256,checks,errors,publicAOCalibration,aoComparisons,resolutions,textureHashes:afterHashes,viewerState:await page.evaluate(()=>window.viewerState),limitations:'Browser studio/PBR functional proof; not native Unity shader, live gameplay, lifecycle, rain or VR acceptance'},null,2));
  console.log(JSON.stringify({status:'passed',checks:checks.length,aoComparisons:aoComparisons.length,out}));
 }catch(e){
  fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify({status:'failed',url:url.href,checks,errors,publicAOCalibration,aoComparisons,exception:String(e)},null,2));await page.screenshot({path:path.join(out,'viewer-failure.png')}).catch(()=>{});console.error(e);process.exitCode=1;
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});



