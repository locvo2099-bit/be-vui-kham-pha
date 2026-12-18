'use strict';
/* Integration test with lightweight mock DOM and clock, not a browser layout test. */
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const C=require('./dist/campaign-data.js');
const listeners=new Map(),nodes=new Map(),storage=new Map(),timers=new Map(),observers=new Map();let clock=1000,seq=0,hit=null;
class Elem{
 constructor(name,data={},inside=true){this.name=name;this.dataset=data;this.inside=inside;this.style={};this._hidden=name.includes('layer');this.innerHTML='';this.textContent='';this.attrs={};this.attributes=Object.keys(data).map(k=>({name:'data-'+k.replace(/[A-Z]/g,m=>'-'+m.toLowerCase())}));this.id=name.startsWith('#')?name.slice(1):'';this.disabled=false;this.classes=new Set();this.classList={add:(...a)=>a.forEach(x=>this.classes.add(x)),remove:(...a)=>a.forEach(x=>this.classes.delete(x)),contains:a=>this.classes.has(a),toggle:(a,b)=>{if(b===undefined)b=!this.classes.has(a);b?this.classes.add(a):this.classes.delete(a);return b}};}
 get hidden(){return this._hidden}set hidden(v){this._hidden=v;(observers.get(this)||[]).forEach(f=>f())}
 querySelector(s){return get(s)}querySelectorAll(s){return []}contains(x){return x.inside}
 insertAdjacentHTML(){}insertAdjacentElement(_,el){if(el.id)nodes.set('#'+el.id,el)}
 appendChild(){}remove(){if(this.id&&nodes.get('#'+this.id)===this)nodes.delete('#'+this.id)}
 hasAttribute(s){return this.attributes.some(x=>x.name===s)||Object.hasOwn(this.attrs,s)}
 setAttribute(k,v){this.attrs[k]=v}removeAttribute(k){delete this.attrs[k]}
 focus(){}setPointerCapture(){}releasePointerCapture(){}cloneNode(){const x=new Elem(this.name,{...this.dataset},this.inside);x.innerHTML=this.innerHTML;return x}
 addEventListener(t,f){add(this.name+':'+t,f)}
 closest(s){if(s==='button')return this;if(s.includes('data-cp-action="select"')&&this.dataset.cpAction==='select')return this;if(s.includes('data-cp-action="target"')&&['target','slot'].includes(this.dataset.cpAction))return this;return null}
}
function get(s){if(s==='#cp-progress')return nodes.get(s)||null;if(!nodes.has(s))nodes.set(s,new Elem(s));return nodes.get(s)}
function add(t,f){if(!listeners.has(t))listeners.set(t,[]);listeners.get(t).push(f)}
const document={querySelector:get,querySelectorAll:()=>[],createElement:t=>new Elem(t),body:get('body'),hidden:false,elementFromPoint:()=>hit,addEventListener:(t,f,capture)=>add('doc:'+t+(capture===true?':capture':':bubble'),f)};
const DateMock=class extends Date{static now(){return clock}};
function time(ms){const until=clock+ms;for(;;){const due=[...timers].filter(([_,x])=>x.at<=until).sort((a,b)=>a[1].at-b[1].at)[0];if(!due)break;clock=due[1].at;timers.delete(due[0]);due[1].fn()}clock=until}
const localStorage={getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v)};
const context=vm.createContext({document,window:{},localStorage,console,atob,Blob,URL,Date:DateMock,setTimeout:(fn,ms=0)=>{timers.set(++seq,{fn,at:clock+ms});return seq},clearTimeout:id=>timers.delete(id),setInterval:()=>++seq,clearInterval:()=>{},Math,Set,Number,String,encodeURIComponent,Image:class{},MutationObserver:class{constructor(f){this.f=f}observe(el){if(!observers.has(el))observers.set(el,[]);observers.get(el).push(this.f)}}});
if(process.argv[2]){
 const doc=fs.readFileSync(process.argv[2],'utf8');
 const scripts=[...doc.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x=>x[1]);
 assert.equal(scripts.length,6);
 for(const [i,js] of scripts.entries())vm.runInContext(js,context,{filename:'offline-script-'+i});
 assert.equal(Object.keys(context.window.BV_MEDIA).length,7);
 console.log('PASS: portable HTML media map and inline scripts initialize.');
}else for(const f of ['app.js','world.js','visuals.js','campaign-data.js','campaign.js'])vm.runInContext(fs.readFileSync('dist/'+f,'utf8'),context,{filename:f});
const send=(el)=>{let stop=false;const ev={target:el,preventDefault(){},stopImmediatePropagation(){stop=true}};for(const f of listeners.get('doc:click:capture')||[]){f(ev);if(stop)return}/* Legacy bubble handlers are not needed for campaign paths. */};
const click=(action,id)=>send(new Elem('button',{cpAction:action,cpId:String(id)}));
const control=(attr,val='')=>send(new Elem('button',{[attr]:val}));
const launch=id=>send(new Elem('button',{game:id},false));
const stage=get('#game-stage'),status=()=>get('#game-instruction').textContent;
const saved=()=>JSON.parse(storage.get('bvCampaign4')||'{}');
function have(str){assert(stage.innerHTML.includes(str),str+' expected')}
function solve(m){
 if(m.kind==='match'){for(const p of m.pairs){click('select',p.id);click('target',p.id);time(250)}}
 else if(m.kind==='wheels'){click('select','round');click('slot','1');click('slot','2');}
 else if(m.kind==='drive'){for(let i=1;i<=m.steps;i++)click('point',i)}
 else if(m.kind==='traffic'){for(const s of m.signals)click('signal',s==='green'?'go':'stop')}
 else{for(const q of m.questions){click('answer',q.answer);time(250)}}
 have('cp-celebrate-icon');
}
// Automatic stage progression, lock, restart and pause through the settings layer.
launch('fireAdventure');have('Chuông reo');
control('level','3');have('Chuông reo');
click('answer','bus');have('Chuông reo');assert.deepEqual(saved(),{});
solve(C.mission('fireAdventure',0));
assert.deepEqual(saved().fireAdventure,[0]);have('data-cp-next');
get('#settings-layer').hidden=false;time(4000);have('data-cp-next');get('#settings-layer').hidden=true;time(1800);have('Chuẩn bị');
for(let i=1;i<9;i++){solve(C.mission('fireAdventure',i));if(i<8)time(1800);}
have('Huy chương của bé');assert.equal(saved().fireAdventure.length,9);
control('cpReplay');have('Chuông reo');
send(get('#close-game'));assert(get('#game-layer').hidden);
for(const id of C.ids.filter(x=>x!=='fireAdventure')){
 launch(id);
 for(let i=0;i<9;i++){
  let m=C.mission(id,i);have(m.title);solve(m);
  assert.equal(saved()[id].length,i+1);
  if(i<8)time(1800);
 }
 have('Huy chương của bé');send(get('#close-game'));
}
assert.equal(Object.values(saved()).flat().length,198);
// A free garage category remains available; return to campaign.
send(new Elem('button',{openWorld:'water'},false));have('Mặt nước');control('cpPage','1');have('2/2');control('cpFree','off');have('Gara cứu hộ');
send(get('#close-game'));
// Pointer IDs must match; a second finger cannot submit the first finger's drag.
launch('garage');
const source=new Elem('button',{cpAction:'select',cpId:'red'}),target=new Elem('button',{cpAction:'target',cpId:'red'});
const pointer=(type,pointerId,x,y,t=source)=>{for(const f of listeners.get('#game-layer:'+type)||[])f({target:t,button:0,pointerType:'touch',pointerId,clientX:x,clientY:y,preventDefault(){}})};
hit=target;pointer('pointerdown',1,10,10);pointer('pointermove',2,60,60);pointer('pointerup',2,60,60);assert(!stage.innerHTML.includes('cp-done cp-source'));
pointer('pointermove',1,60,60);pointer('pointerup',1,60,60);have('cp-done cp-source');
send(get('#close-game'));
console.log('PASS: multi-pointer mismatch ignored and valid drag accepted in mock DOM.');
console.log('PASS: all 198 missions render and finish via campaign UI handlers in a mock DOM, automatic progression, level locks, 22 medals, settings pause/resume, persistence and free garage.');
