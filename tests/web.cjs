const {chromium}=require('playwright'),zip=require('jszip'),assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage({viewport:{width:1280,height:900},acceptDownloads:true});
  p.setDefaultTimeout(8000);
  const errors=[];
  p.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
  p.on('request',r=>{if(!/^(http:\/\/127\.0\.0\.1:8022\/|file:|data:|blob:)/.test(r.url()))errors.push(r.url())});
  await p.goto('http://127.0.0.1:8022/');
  const f=p.frameLocator('#preview');
  await f.getByText('蓝调时刻',{exact:true}).waitFor();
  assert.match(await f.locator('.prose').first().innerText(),/清晨五点/);
  for(let i=0;i<6;i++){
    await f.locator('#looks button').nth(i).click();
    assert.equal(await f.locator('html').getAttribute('data-look'),String(i));
    await p.screenshot({path:'dist/style-'+i+'.png'});
  }
  await p.setViewportSize({width:390,height:844});
  assert(await f.locator('html').evaluate(e=>e.scrollWidth<=e.clientWidth+1));
  const first='第一章 海岸\n'+('夜色渐深。\n'.repeat(130))+'第二章 码头\n一艘船靠岸。';
  await p.setInputFiles('#file',{name:'海.txt',mimeType:'text/plain',buffer:Buffer.from(first)});
  await f.locator('#doc-title').filter({hasText:'海'}).waitFor();
  assert.equal(await f.locator('.chapter').count(),2);
  await f.getByText('东方水墨',{exact:true}).click();
  await f.locator('#settings').click();
  await f.locator('#pictures').uncheck();
  const [dl]=await Promise.all([p.waitForEvent('download'),p.click('#save')]);
  await dl.saveAs('build/test.html');
  const q=await browser.newPage();q.setDefaultTimeout(8000);
  await q.goto(pathToFileURL('build/test.html').href);
  assert.equal(await q.locator('html').getAttribute('data-look'),'3');
  assert.equal(await q.locator('#pictures').isChecked(),false);
  await q.locator('.chapter textarea').first().fill('书摘');
  await q.evaluate(()=>scrollTo(0,1450));await q.waitForFunction(()=>scrollY>1300);
  await q.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true)))));
  await q.reload();await q.waitForFunction(()=>scrollY>1300);
  assert.equal(await q.locator('.chapter textarea').first().inputValue(),'书摘');
  await q.click('#focusMode');await q.click('#leave');
  const z=new zip();
  z.file('mimetype','application/epub+zip');
  z.file('META-INF/container.xml','<container><rootfiles><rootfile full-path="OPS/book.opf"/></rootfiles></container>');
  z.file('OPS/book.opf','<package xmlns="http://www.idpf.org/2007/opf"><metadata><title>Ocean</title></metadata><manifest><item id="a" href="a.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="a"/></spine></package>');
  z.file('OPS/a.xhtml','<html xmlns="http://www.w3.org/1999/xhtml"><body><h1>Waves</h1><p>Sea breeze.</p><script>throw Error("bad")</script></body></html>');
  await p.setInputFiles('#file',{name:'test.epub',mimeType:'application/epub+zip',buffer:await z.generateAsync({type:'nodebuffer',compression:'DEFLATE'})});
  await f.getByText('Sea breeze.',{exact:false}).first().waitFor({state:'attached'});
  assert.equal(await f.locator('#doc-title').innerText(),'Ocean');
  assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
