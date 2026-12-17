"use strict";
const fs=require('node:fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
(async()=>{
 const model=JSON.parse(fs.readFileSync('fieldline-s84/fieldline_s84.bbmodel','utf8'));
 const browser=await chromium.launch({headless:true,args:['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const page=await browser.newPage({viewport:{width:1600,height:1100}});const errors=[];
 page.on('pageerror',e=>errors.push(String(e)));
 const report={editor:'official web.blockbench.net',model:'fieldline_s84.bbmodel',expected_meshes:202,expected_groups:15,expected_texture_size:[256,256]};
 try{
  await page.goto('https://web.blockbench.net/',{waitUntil:'domcontentloaded',timeout:90000});
  await page.waitForFunction(()=>typeof Codecs!=='undefined'&&Codecs.project&&typeof Codecs.project.load==='function',{},{timeout:90000});
  await page.keyboard.press('Escape');
  await page.evaluate(async data=>{await Codecs.project.load(data,{name:'fieldline_s84.bbmodel',path:'fieldline_s84.bbmodel'});},model);
  await page.waitForFunction(()=>typeof Mesh!=='undefined'&&Mesh.all.length===202,null,{timeout:30000});
  await page.waitForFunction(()=>typeof Texture!=='undefined'&&Texture.all.length===1&&Texture.all[0].img?.complete&&Texture.all[0].img?.naturalWidth===256,null,{timeout:30000});
  report.actual=await page.evaluate(()=>({version:Blockbench.version,meshes:Mesh.all.length,groups:Group.all.length,texture_count:Texture.all.length,texture_dimensions:[Texture.all[0].img.naturalWidth,Texture.all[0].img.naturalHeight],texture_error:Texture.all[0].error,mesh_face_count:Mesh.all.reduce((n,x)=>n+Object.keys(x.faces).length,0),part_names:Group.all.map(x=>x.name),project_name:Project.name}));
  assert.equal(report.actual.meshes,202);assert.equal(report.actual.groups,15);assert.deepEqual(report.actual.texture_dimensions,[256,256]);
  await page.evaluate(()=>{if(typeof Canvas!=='undefined')Canvas.updateAll();if(typeof Preview!=='undefined'&&Preview.selected){const p=Preview.selected;p.camera.position.set(100,65,125);p.controls.target.set(0,12,17);p.camera.zoom=.65;p.camera.updateProjectionMatrix();p.controls.update();}});
  await page.keyboard.press('Escape');await page.waitForTimeout(1200);
  await page.screenshot({path:'fieldline-s84/previews/blockbench_actual_editor.png',fullPage:false});
  report.status='PASS';console.log('BLOCKBENCH_ACTUAL_IMPORT_PASS',JSON.stringify(report));
 }catch(e){report.status='FAIL';report.error=String(e);try{await page.screenshot({path:'fieldline-s84/previews/blockbench_import_diagnostic.png',fullPage:false});}catch{}throw e;}
 finally{report.page_errors=errors;fs.writeFileSync('fieldline-s84/blockbench_import_receipt.json',JSON.stringify(report,null,2));await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
