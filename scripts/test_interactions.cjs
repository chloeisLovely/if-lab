// Behavioral checks using DOM doubles. Not a substitute for real browser QA.
const fs = require('fs'), vm = require('vm'), assert = require('assert/strict');
class Element {
 constructor(value = '') {this.value=value;this.textContent='';this.hidden=false;this.disabled=false;this.dataset={};this.attrs={};this.events={};this.style={};this.classList={add(){}};}
 addEventListener(type, fn){this.events[type]=fn;}
 setAttribute(k,v){this.attrs[k]=v;}
 getAttribute(k){return this.attrs[k]??null;}
 contains(e){return e===this;}
 focus(){this.focused=true;}
 select(){this.selected=true;}
 after(el){nodes['#'+el.id]=el;}
}
const en = process.argv.includes('--en');
const nodes={}, groups={};
const add = (selector,value='') => nodes[selector]=new Element(value);
for (const id of ['year','case-status','form-status','participants-field','inquiry-recipient','inquiry-submit','inquiry-consent']) add('#'+id);
const menu=add('#mobile-menu');menu.hidden=true;menu.querySelectorAll=()=>[];
const menuBtn=add('.menu-toggle');menuBtn.setAttribute('aria-expanded','false');
const form=add('#inquiry-form');form.elements={};let validity=true;form.reportValidity=()=>validity;form.querySelector=()=>({value:token});form.reset=()=>{resets++;};
for(const [id,value] of Object.entries({service:'AI·AX 교육 / 워크숍',organization:'  기관 A ',name:' 담당자 ',email:'test@example.com',message:'교육 협업 문의입니다.',schedule:'11월',participants:'30',budget:'협의'}))form.elements[id]=add('#'+id,value);
const filters=['all','public','education'].map(x=>{const e=new Element();e.dataset.filter=x;e.textContent=x;return e;});
const cards=['public','public','public','public','education','education'].map(x=>{const e=new Element();e.dataset.category=x;return e;});
const serviceLink=new Element();serviceLink.dataset.service='AI·AX 교육 / 워크숍';
groups['.case-filters button']=filters;groups['.case-card']=cards;groups['.reveal']=[];groups['[data-service]']=[serviceLink];
const docEvents={};
const document={querySelector:s=>nodes[s]??null,querySelectorAll:s=>groups[s]??[],addEventListener:(t,f)=>docEvents[t]=f,createElement:()=>new Element(),documentElement:new Element()};
let token='verified-token', resets=0, calls=[], next={ok:true}, success=true, events=[];
nodes['#inquiry-consent'].checked=true;
document.documentElement.lang = en ? 'en' : 'ko';
document.dispatchEvent=e=>events.push(e.type);
const location={search:'?service=data',origin:'https://iflabnext.com',href:''};
const fetch=async (path,options)=>{calls.push([path,JSON.parse(options.body)]);return {ok:success,json:async()=>next};};
const context={document,location,fetch,Event:class {constructor(type){this.type=type;}},window:{location,matchMedia:()=>({matches:false,addEventListener(){}}),turnstile:{reset(){}}},URLSearchParams,Date,console};
vm.runInNewContext(fs.readFileSync(__dirname+'/../dist/assets/site.js','utf8'),context);
(async()=>{
 assert.equal(nodes['#service'].value,'데이터 분석 / AI 솔루션');
 assert.equal(nodes['#participants'].disabled,true);
 await menuBtn.events.click();assert.equal(menu.hidden,false);assert.equal(menuBtn.getAttribute('aria-expanded'),'true');assert.equal(menuBtn.getAttribute('aria-label'),en?'Close menu':'메뉴 닫기');
 docEvents.keydown({key:'Escape'});assert.equal(menu.hidden,true);assert.equal(menuBtn.focused,true);
 filters[2].events.click();assert.equal(cards.filter(x=>!x.hidden).length,2);assert.equal(filters[2].getAttribute('aria-pressed'),'true');
 filters[1].events.click();assert.equal(cards.filter(x=>!x.hidden).length,4);
 filters[0].events.click();assert.equal(cards.filter(x=>!x.hidden).length,6);
 const submit=()=>form.events.submit({preventDefault(){}});
 await submit();assert.equal(calls[0][0],'https://inquiry.iflabnext.com/api/inquiry');assert.equal(calls[0][1].organization,'기관 A');assert.equal(calls[0][1].participants,'');assert.equal(calls[0][1].consent,true);assert.equal(resets,1);assert.match(nodes['#form-status'].textContent,en?/Your inquiry has been received/:/정상적으로 접수/);assert.deepEqual(events,['iflab-inquiry-sent']);
 serviceLink.events.click();assert.equal(nodes['#participants'].disabled,false);
 nodes['#service'].value='ASNM 서비스 문의';nodes['#service'].events.change();
 assert.match(nodes['#inquiry-recipient'].textContent,/hello\.asnm@gmail\.com.*contact@iflabnext\.com/);
 await submit();assert.equal(calls[1][1].service,'ASNM 서비스 문의');assert.equal(resets,2);
 success=false;next={ok:false,code:'verification'};await submit();assert.equal(resets,2);assert.match(nodes['#form-status'].textContent,en?/security check/:/보안 확인/);
 const prior=calls.length;validity=false;await submit();assert.equal(calls.length,prior);assert.match(nodes['#form-status'].textContent,en?/required fields/:/필수 항목/);
 validity=true;token='';await submit();assert.equal(calls.length,prior);assert.match(nodes['#form-status'].textContent,en?/security check/:/보안 확인/);
 console.log((en?'EN ':'KO ')+'PASS: menu, filters, selection, inquiry POST, success, validation and failure state. DOM doubles.');
})().catch(e=>{console.error(e);process.exit(1);});
