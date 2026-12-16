/* Browser-level responsive regression. Uses built static files, not production
   email or analytics. No outbound requests or user data in this check. */
import {chromium} from 'playwright';
import {createServer} from 'node:http';
import {readFile,stat} from 'node:fs/promises';
import {resolve,extname,sep} from 'node:path';
import assert from 'node:assert/strict';
const root=resolve('_site');
const mime={'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8','.js':'text/javascript; charset=utf-8','.webp':'image/webp','.png':'image/png','.jpg':'image/jpeg','.svg':'image/svg+xml','.json':'application/json','.pdf':'application/pdf'};
const server=createServer(async(req,res)=>{
  try{
    const u=new URL(req.url,'http://127.0.0.1');let file=resolve(root,'.'+decodeURIComponent(u.pathname));
    if(file!==root&&!file.startsWith(root+sep)){res.writeHead(403);res.end();return}
    if((await stat(file)).isDirectory())file=resolve(file,'index.html');
    const bytes=await readFile(file);res.writeHead(200,{'Content-Type':mime[extname(file)]||'application/octet-stream'});res.end(bytes);
  }catch{res.writeHead(404);res.end()}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));const origin='http://127.0.0.1:'+server.address().port;
let browser;
const widths=[320,375,390,430,768];
const homes=['index.html','en.html'];
const subpages=['services.html','services-en.html','impact.html','impact-en.html','asnm.html','asnm-en.html','kyungsim-lee.html','kyungsim-lee-en.html','resources.html','resources-en.html','privacy.html','privacy-en.html'];
const rectCheck=async(page,selector)=>{
  const rect=await page.locator(selector).first().boundingBox();
  assert(rect&&rect.width>0&&rect.x>=-2&&rect.x+rect.width<=page.viewportSize().width+2,selector+' out of viewport '+JSON.stringify(rect));
};
const overflowCheck=async(page,label)=>{
  const metrics=await page.evaluate(()=>({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,body:document.body.scrollWidth,outer:innerWidth}));
  assert(metrics.scroll<=metrics.width+2,label+' horizontal overflow '+JSON.stringify(metrics));
};
const setup=async(width,mobile=true,reduced=false)=>{
  const context=await browser.newContext({viewport:{width,height:mobile?844:960},deviceScaleFactor:1,isMobile:mobile,hasTouch:mobile,reducedMotion:reduced?'reduce':'no-preference'});
  // Block all external services; the form is never sent and Turnstile is not solved.
  await context.route('**/*',route=>route.request().url().startsWith(origin+'/')?route.continue():route.abort());
  return context;
};
try{
  try{browser=await chromium.launch({channel:'chrome',headless:true})}
  catch{browser=await chromium.launch({headless:true})}
  for(const width of widths){
    for(const name of homes){
      const context=await setup(width);const page=await context.newPage();page.setDefaultTimeout(8000);
      try{
        await page.goto(origin+'/'+name,{waitUntil:'load'});
        await page.locator('.nexus-ready canvas').waitFor();
        await overflowCheck(page,name+' '+width);
        assert.equal(await page.locator('.image-origin,.gallery-note,.proof-origin').count(),0);
        assert.equal(await page.locator('.case-filters button').count(),1);
        assert.equal(await page.locator('.case-card').count(),6);
        const fullText=await page.locator('body').innerText();
        assert(!/교육 장면 재구성|reconstructed learning scene/i.test(fullText),name+' stale illustration wording');
        assert(fullText.includes(name==='en.html'?'Korea Regulatory Science Center':'한국규제과학센터 의뢰'),name+' missing commissioning attribution');
        assert(fullText.includes(name==='en.html'?'Hosted by the National Assembly':'주최: 대한민국 국회'),name+' missing host attribution');
        assert(fullText.includes(name==='en.html'?'accelerators':'액셀러레이터'),name+' missing ASNM audiences');
        await rectCheck(page,'.operator-info');

        await rectCheck(page,'.hero-copy');await rectCheck(page,'.asnm-stage');await rectCheck(page,'.contact-form');
        await rectCheck(page,'.nav-container');await rectCheck(page,'.field-gallery');
        for(const attr of ['organization','name','email','service','message','inquiry-submit'])await rectCheck(page,'#'+attr);
        const font=await page.locator('#email').evaluate(el=>parseFloat(getComputedStyle(el).fontSize));assert(font>=16,name+' mobile input font too small: '+font);
        const mobileButton=page.locator('.menu-toggle');
        assert(await mobileButton.isVisible(),name+' menu hidden');
        await mobileButton.tap();assert.equal(await mobileButton.getAttribute('aria-expanded'),'true');
        assert(await page.locator('#mobile-menu').isVisible());await mobileButton.tap();assert.equal(await mobileButton.getAttribute('aria-expanded'),'false');
        const motion=page.locator('.kinetic-hero-motion');await motion.tap();assert.equal(await page.locator('[data-kinetic-hero]').getAttribute('data-motion'),'off');await motion.tap();
        const trust=page.locator('[data-trust-window]');await trust.tap({position:{x:50,y:20}});assert.equal(await trust.getAttribute('data-paused'),'true');
        await page.locator('[data-trust-motion]').tap();assert.equal(await trust.getAttribute('data-paused'),'false');
        const landing=page.locator('[data-preview-select="landing"]'),office=page.locator('[data-preview-select="office"]');
        await landing.tap();assert.equal(await page.locator('[data-preview-stack]').getAttribute('data-front'),'landing');
        await office.tap();assert.equal(await page.locator('[data-preview-stack]').getAttribute('data-front'),'office');
        for(const card of ['landing','office']){
          const sel='[data-preview-card="'+card+'"]';
          await rectCheck(page,sel);
          assert(await page.locator(sel+' img').evaluate(el=>el.complete&&el.naturalWidth>0),name+' missing '+card+' screenshot');
        }
        const gallery=page.locator('[data-gallery]');
        await page.locator('[data-gallery-next]').tap();await page.waitForFunction(()=>document.querySelector('[data-gallery]').scrollLeft>10);
        await page.locator('[data-gallery-prev]').tap();await page.waitForFunction(()=>document.querySelector('[data-gallery]').scrollLeft<5);
        await page.locator('.optional-fields summary').tap();assert.equal(await page.locator('.optional-fields').getAttribute('open'),'');
        await rectCheck(page,'#budget');await overflowCheck(page,name+' post interactions '+width);
        console.log('PASS '+name+' '+width+'px: canvas, touch, menu, logo ribbon, ASNM layer swap, gallery, form, no horizontal overflow');
      }finally{await context.close()}
    }
  }
  for(const name of subpages){
    const context=await setup(390,true,true);const page=await context.newPage();
    try{await page.goto(origin+'/'+name,{waitUntil:'load'});await overflowCheck(page,name+' 390');await rectCheck(page,'.operator-info');console.log('PASS '+name+' 390px: no horizontal overflow')}
    finally{await context.close()}
  }
  for(const name of homes){
    const context=await setup(1440,false,true);const page=await context.newPage();
    try{await page.goto(origin+'/'+name,{waitUntil:'load'});await overflowCheck(page,name+' desktop');assert(await page.locator('.asnm-switch').isVisible());console.log('PASS '+name+' 1440px: desktop unchanged, reduced motion supported')}
    finally{await context.close()}
  }
}finally{if(browser)await browser.close();server.close()}
