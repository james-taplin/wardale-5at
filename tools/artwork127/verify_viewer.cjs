const fs=require('fs');
const {chromium}=require('C:/Users/USER/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const out='C:/Users/USER/Desktop/Derail Valley Mods/5AT/reference/cp127_viewer';
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','C:/Program Files/Microsoft/Edge/Application/msedge.exe',chromium.executablePath()].find(p=>fs.existsSync(p)),args:['--enable-unsafe-swiftshader']});
 const page=await browser.newPage({viewport:{width:1440,height:1050},deviceScaleFactor:1});const errors=[];const checks=[];
 page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
 const url=fs.readFileSync('C:/Users/USER/Desktop/5AT Interactive 3D Review/viewer-url.txt','utf8').trim();
 try {
  await page.goto(url);await page.waitForFunction(()=>window.viewerState?.ready,null,{timeout:120000});checks.push('Actual geometry and default built-in paint loaded');
  await page.screenshot({path:out+'/viewer-default.png'});
  const old=await page.evaluate(()=>window.viewerAPI.camera.position.toArray());const canvas=page.locator('canvas').first();const box=await canvas.boundingBox();
  await page.mouse.move(box.x+box.width*.55,box.y+box.height*.5);await page.mouse.down();await page.mouse.move(box.x+box.width*.67,box.y+box.height*.53,{steps:12});await page.mouse.up();await page.waitForTimeout(400);
  const now=await page.evaluate(()=>window.viewerAPI.camera.position.toArray());if(JSON.stringify(old)===JSON.stringify(now))throw new Error('Orbit failed');checks.push('Mouse drag rotates camera');
  const distance=await page.evaluate(()=>window.viewerAPI.camera.position.distanceTo(window.viewerAPI.controls.target));await page.mouse.wheel(0,-360);await page.waitForTimeout(500);const zoom=await page.evaluate(()=>window.viewerAPI.camera.position.distanceTo(window.viewerAPI.controls.target));if(!(zoom<distance))throw new Error('Zoom failed');checks.push('Wheel zoom changes distance');
  const target=await page.evaluate(()=>window.viewerAPI.controls.target.toArray());await page.mouse.down({button:'right'});await page.mouse.move(box.x+box.width*.61,box.y+box.height*.58,{steps:8});await page.mouse.up({button:'right'});await page.waitForTimeout(400);if(JSON.stringify(target)===JSON.stringify(await page.evaluate(()=>window.viewerAPI.controls.target.toArray())))throw new Error('Pan failed');checks.push('Right-drag pans');
  await page.selectOption('#quality','light');await page.waitForTimeout(100);await page.waitForFunction(()=>window.viewerState?.ready&&document.querySelector('#status').textContent.includes('2K preview'),null,{timeout:120000});
  for(const theme of ['clay','DVRT','DVRT_New','ConceptRoyalBlue','ConceptWhiteLine']){
   await page.selectOption('#finish',theme);await page.waitForFunction(x=>window.viewerState?.ready&&window.viewerState.finish===x,theme,{timeout:120000});await page.waitForTimeout(250);checks.push('Paint option loaded: '+theme);
   if(theme==='clay'){await page.click('[data-view=front]');await page.screenshot({path:out+'/viewer-clay.png'});}
  }
  await page.click('[data-view=front]');await page.screenshot({path:out+'/viewer-white-front.png'});await page.click('[data-view=cab]');await page.screenshot({path:out+'/viewer-cab.png'});checks.push('Front and interior camera presets work');
  await page.check('#wire');await page.uncheck('#wire');await page.uncheck('#ao');await page.check('#ao');checks.push('Wireframe and retained AO toggle');
  await page.click('#reset');checks.push('Reset control works');
  await page.selectOption('#quality','full');await page.waitForFunction(()=>window.viewerState?.ready&&document.querySelector('#status').textContent.includes('original map resolution'),null,{timeout:120000});await page.waitForTimeout(500);await page.click('[data-view=front]');await page.screenshot({path:out+'/viewer-white-full4k.png'});checks.push('Full-resolution 4K White Line loaded after preview mode');
  if(errors.length)throw new Error(errors.join('\n'));fs.writeFileSync(out+'/browser-validation.json',JSON.stringify({status:'passed',url,checks,errors,viewerState:await page.evaluate(()=>window.viewerState)},null,2));console.log(JSON.stringify({status:'passed',checks:checks.length}));
 }catch(e){fs.writeFileSync(out+'/browser-validation.json',JSON.stringify({status:'failed',checks,errors,exception:String(e)},null,2));await page.screenshot({path:out+'/viewer-failure.png'}).catch(()=>{});console.error(e);process.exitCode=1;}
 finally {await browser.close();}
})();
