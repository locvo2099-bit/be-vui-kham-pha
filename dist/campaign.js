/* Bé Vui Khám Phá 4.0 — campaign UI. Existing library and settings remain intact. */
(function(){
'use strict';
const C=window.BVCampaign;
if(!C)return;
const root=document.querySelector('#game-layer'),stage=document.querySelector('#game-stage'),content=document.querySelector('.game-content');
const heading=document.querySelector('.game-heading'),levelButtons=document.querySelector('.level-pills'),feedbackEl=document.querySelector('#feedback');
const storeKey='bvCampaign4',delay=1800;
let session=null,advanceTimer=null,deadline=0,remaining=0,drag=null,suppressClick=0,actionLockUntil=0;
const safeRead=()=>{try{return JSON.parse(localStorage.getItem(storeKey)||'{}')||{}}catch(_){return {}}};
const raw=safeRead(), progress={};
C.ids.forEach(id=>{const a=raw[id];progress[id]=Array.isArray(a)?[...new Set(a.filter(x=>Number.isInteger(x)&&x>=0&&x<9))].sort((a,b)=>a-b):[]});
const save=()=>{try{localStorage.setItem(storeKey,JSON.stringify(progress))}catch(_){}};
const completedCount=()=>C.ids.reduce((n,id)=>n+progress[id].length,0);
const medals=()=>C.ids.filter(id=>progress[id].length===9).length;
const groupIcons={rescue:'fire',works:'excavator',street:'bus',rail:'train',sky:'plane',water:'ferry',farm:'tractor'};
const q=s=>document.querySelector(s);
const validId=id=>C.ids.includes(id);
let announcement='';
root.classList.add('campaign-layer');
const banner=document.createElement('div');
banner.className='campaign-home-progress';
banner.innerHTML='<div class="campaign-home-mark">⭐</div><div class="campaign-home-copy"><strong>Hành trình của bé</strong><span data-cp-home-status></span></div><div class="campaign-home-meter"><span data-cp-home-meter></span></div><button type="button" class="campaign-resume" data-cp-resume>Tiếp tục chơi →</button>';
q('.hero').insertAdjacentElement('afterend',banner);
const resume=(function(){try{const current=localStorage.getItem('bvCampaignLast');return validId(current)?current:'fireAdventure'}catch(_){return 'fireAdventure'}})();
let lastGame=resume;
function updateHome(){
 const stars=completedCount();
 q('[data-cp-home-status]').textContent=stars+' / '+(C.ids.length*9)+' sao · '+medals()+' huy chương';
 q('[data-cp-home-meter]').style.width=(stars/(C.ids.length*9)*100)+'%';
 document.querySelectorAll('[data-game]').forEach(b=>{const done=progress[b.dataset.game]?.length;if(done===undefined)return;b.dataset.campaignStars=String(done);b.setAttribute('aria-label',(games[b.dataset.game]?.title||b.textContent.trim())+' — '+done+' trên 9 màn');});
}
function persistLast(id){lastGame=id;try{localStorage.setItem('bvCampaignLast',id)}catch(_){}}
function sayText(s){announcement=s;messageText=s;say(s)}
function setFeedback(s){feedbackEl.textContent=s}
function audioUnlock(){if(!config.sound)return;try{audioCtx=audioCtx||new (window.AudioContext||window.webkitAudioContext)();if(audioCtx.state==='suspended')audioCtx.resume().catch(()=>{})}catch(_){}}
function rewardSound(big=false){
 if(!config.sound)return;
 try{audioUnlock();if(!audioCtx)return;const t=audioCtx.currentTime;
 (big?[523.25,659.25,783.99,1046.5]:[523.25,659.25,783.99]).forEach((freq,i)=>{const o=audioCtx.createOscillator(),g=audioCtx.createGain(),start=t+i*.11;o.type='sine';o.frequency.value=freq;g.gain.setValueAtTime(.0001,start);g.gain.exponentialRampToValueAtTime(.045,start+.025);g.gain.exponentialRampToValueAtTime(.0001,start+.19);o.connect(g);g.connect(audioCtx.destination);o.start(start);o.stop(start+.20)});
 }catch(_){}
}
function clearAdvance(){if(advanceTimer!==null)clearTimeout(advanceTimer);advanceTimer=null;deadline=0;remaining=0;}
function pauseAdvance(){root.classList.add('cp-paused');if(advanceTimer!==null){remaining=Math.max(0,deadline-Date.now());clearTimeout(advanceTimer);advanceTimer=null;}}
function blocked(){return document.hidden||!q('#settings-layer').hidden||!q('#rest-layer').hidden;}
function scheduleAdvance(ms=delay){clearAdvance();remaining=ms;resumeAdvance();}
function resumeAdvance(){if(blocked())return;root.classList.remove('cp-paused');if(!session?.won||session.final||advanceTimer!==null)return;deadline=Date.now()+remaining;advanceTimer=setTimeout(()=>{advanceTimer=null;remaining=0;if(blocked())return;nextMission();},remaining)}
function finishDrag(){if(!drag)return;const d=drag;drag=null;try{d.el.releasePointerCapture(d.pointerId)}catch(_){}if(d.ghost)d.ghost.remove();d.el.classList.remove('cp-dragging')}
function resetScroll(){content.scrollTop=0;}
function pickNext(id){const i=progress[id].length===9?0:C.unlocked(progress[id]);return i;}
function startGame(id,idx=null,freeGroup=null){
 if(!validId(id))return;
 clearAdvance();finishDrag();actionLockUntil=0;
 activeGame=id;task=null;root.hidden=false;document.body.classList.add('modal-open');persistLast(id);audioUnlock();
 session={id,index:idx===null?pickNext(id):idx,free:false,page:0,group:freeGroup||'rescue',won:false,final:false,m:null,state:null};
 q('#game-title').textContent=games[id].title;
 q('#game-category').textContent=games[id].cat;
 q('#parent-inline').innerHTML='<strong>🌿 Chơi cùng bố mẹ:</strong> '+esc(games[id].parent);
 q('#restart-game').textContent='↻ Chơi lại màn';
 if(freeGroup){openFree(freeGroup);return;}
 loadMission(session.index,true);
 q('#close-game').focus({preventScroll:true});
}
function loadMission(index,speak=true){
 if(!session)return;
 clearAdvance();finishDrag();actionLockUntil=0;
 session.index=index;session.free=false;session.effect='';session.m=C.mission(session.id,index);session.state=C.start(session.m);session.won=false;session.final=false;
 level=session.m.level;setFeedback('Bé cứ từ từ nhé! ♥');renderAll();resetScroll();
 if(speak)sayText(currentPrompt());
}
function close(){
 clearAdvance();finishDrag();session=null;activeGame=null;task=null;root.hidden=true;document.body.classList.remove('modal-open');
 if('speechSynthesis'in window)speechSynthesis.cancel();updateHome();
}
function currentPrompt(){
 if(!session)return '';
 if(session.free)return 'Chạm phương tiện để nghe tên.';
 const {m,state}=session;
 if(m.kind==='choice'||m.kind==='plant')return m.questions[Math.min(state.at,m.questions.length-1)].prompt;
 return m.intro;
}
function progressMarkup(){
 if(!session)return '';
 const {id,index,free,m}=session,done=progress[id];
 levelButtons.innerHTML=C.LEVELS.map((name,i)=>{const allowed=done.includes(i*3)||i===0||done.includes(i*3-1);return '<button class="level '+(!free&&Math.floor(index/3)===i?'active':'')+'" data-level="'+(i+1)+'" type="button" '+(!allowed?'disabled aria-label="Mở khóa mức '+(i+1)+' sau khi hoàn thành mức trước"':'')+'>Level '+(i+1)+' <small>'+esc(name)+(allowed?'':' 🔒')+'</small></button>'}).join('');
 const old=q('#cp-progress');if(old)old.remove();
 const el=document.createElement('div');el.id='cp-progress';el.className='cp-progress';
 el.innerHTML='<div class="cp-progress-meta"><strong>'+(free?'Gara khám phá tự do':'Màn '+(index+1)+' / 9 · '+esc(m.title))+'</strong><span>⭐ '+done.length+'/9</span></div><div class="cp-map" aria-label="Tiến trình 9 màn">'+Array.from({length:9},(_,i)=>'<span class="cp-map-dot '+(done.includes(i)?'cleared ':'')+(!free&&i===index?'current':'')+'" title="Màn '+(i+1)+(done.includes(i)?' hoàn thành':'')+'">'+(done.includes(i)?'★':i+1)+'</span>').join('')+'</div>'+(id==='explore'?'<button type="button" class="cp-free-toggle" data-cp-free="'+(free?'off':'on')+'">'+(free?'▶ Vào hành trình 9 màn':'🚙 Khám phá tự do 40 xe')+'</button>':'');
 heading.insertAdjacentElement('afterend',el);
}
function themeMarkup(m){
 const theme=m.theme||'meadow',themeName=theme.split('-')[0];
 const sky=themeName==='night'?'🌙':'☀️';
 const scenery={town:'🏠',garden:'🌷',forest:'🌳',river:'🌊',sky:'☁️',sand:'⛰️',night:'🌙',rainbow:'🌈',festival:'🎈',sunset:'🌅',meadow:'🌼'}[themeName]||'🌼';
 const landmark={town:'bus',forest:'train',river:'boat',sky:'helicopter',sand:'dump',garden:'car'}[themeName];
 return '<div class="cp-landscape" aria-hidden="true"><div class="cp-sun">'+sky+'</div><div class="cp-cloud cp-cloud-a">☁️</div><div class="cp-cloud cp-cloud-b">☁️</div><div class="cp-hill cp-hill-a"></div><div class="cp-hill cp-hill-b"></div><div class="cp-ground"></div><span class="cp-scenery cp-scenery-a">'+scenery+'</span><span class="cp-scenery cp-scenery-b">'+scenery+'</span>'+(landmark?'<div class="cp-landmark">'+vehicle(landmark)+'</div>':'')+'</div>';
}
const colorHues={red:0,yellow:0,blue:0,green:104,purple:268,orange:22};
function art(o){
 if(!o)return '';
 if(o.art==='vehicle')return vehicle(o.vehicle);
 if(o.art==='silhouette')return '<span class="cp-silhouette">'+vehicle(o.vehicle)+'</span>';
 if(o.art==='coloredCar'){const base=['red','yellow','blue'].includes(o.id)?vehicle('car',o.color):vehicle('redcar');return '<span class="cp-car-color" style="--cp-color:'+o.color+';--hue:'+colorHues[o.id]+'deg">'+base+'<i></i></span>'}
 if(o.art==='number')return '<span class="cp-number">'+esc(o.value)+'</span>';
 if(o.art==='ball'||o.art==='size')return '<span class="cp-ball" style="--cp-color:'+o.color+';--ball-size:'+(o.size||56)+'px"></span>';
 if(o.art==='garage'||o.art==='basket')return '<span class="cp-'+o.art+'" style="--cp-color:'+o.color+'"></span>';
 if(o.art==='shape'||o.art==='outline')return '<span class="cp-shape cp-shape-'+o.shape+(o.art==='outline'?' cp-outline':'')+'" style="--cp-color:'+o.color+'"></span>';
 if(o.art==='wheel')return '<span class="cp-wheel"></span>';
 if(o.art==='piece'||o.art==='ghostpiece'){
  const x=o.i%o.cols,y=Math.floor(o.i/o.cols),pos=(o.cols>1?x/(o.cols-1)*100:0)+'% '+(o.rows>1?y/(o.rows-1)*100:0)+'%';
  return '<span class="cp-piece '+(o.art==='ghostpiece'?'cp-ghost-piece':'')+'" style="background-image:url('+((window.BV_MEDIA||{})[o.img]||'./'+o.img)+');background-size:'+(o.cols*100)+'% '+(o.rows*100)+'%;background-position:'+pos+'"></span>'
 }
 if(o.art==='count')return '<div class="cp-count">'+Array.from({length:o.amount},(_,i)=>'<span class="cp-count-item" style="--i:'+i+'">'+art(o.item)+'</span>').join('')+'</div>';
 return '<span class="cp-emoji">'+esc(o.emoji||'')+'</span>';
}
function btn(o,kind,extra='',label=true){
 return '<button type="button" class="cp-tile '+extra+'" data-cp-action="'+kind+'" data-cp-id="'+esc(o.id)+'" '+(kind==='select'?'aria-pressed="'+extra.includes('cp-selected')+'" ':'')+'aria-label="'+esc(o.label)+'" '+(extra.includes('cp-done')?'disabled':'')+'><span class="cp-art">'+art(o)+'</span>'+(label?'<span class="cp-label">'+esc(o.label)+'</span>':'')+'</button>'
}
function missionVisual(){
 const {m,state:s,index}=session,kind=m.kind,seed=index*17+C.ids.indexOf(m.game)*31;
 if(kind==='match'){
   const sources=C.order(m.pairs,seed),targets=m.puzzle?m.pairs:C.order(m.pairs,seed+31);
   return '<div class="cp-match '+(m.puzzle?'cp-puzzle':'')+'"><div class="cp-match-section"><span class="cp-mini-label">1. Chọn hoặc kéo</span><div class="cp-grid" style="--cols:'+Math.min(3,sources.length)+'">'+sources.map(p=>btn(p.source,'select',(s.matched.includes(p.id)?'cp-done ':s.selected===p.id?'cp-selected ':'')+'cp-source',!m.puzzle)).join('')+'</div></div><div class="cp-match-section"><span class="cp-mini-label">2. Đưa vào đúng chỗ</span><div class="cp-grid '+(m.puzzle?'cp-puzzle-targets':'')+'" style="--cols:'+(m.puzzle?2:Math.min(3,targets.length))+'">'+targets.map(p=>btn(s.matched.includes(p.id)?p.source:p.target,'target',(s.matched.includes(p.id)?'cp-done ':'')+'cp-target',!m.puzzle)).join('')+'</div></div></div>';
 }
 if(kind==='wheels'){
   const hole=m.body==='firebody'?[[41,85],[87.6,82.1]]:[[39.7,88.3],[87.3,85.8]];
   return '<div class="cp-wheels"><div class="cp-wheel-board">'+vehicle(m.body)+hole.map(([x,y],i)=>'<button type="button" class="cp-wheel-slot '+(s.matched.includes(String(i+1))?'cp-filled':'')+'" style="left:'+x+'%;top:'+y+'%" data-cp-action="slot" data-cp-id="'+(i+1)+'" aria-label="Vị trí bánh '+(i+1)+'" '+(s.matched.includes(String(i+1))?'disabled':'')+'>'+(s.matched.includes(String(i+1))?'<span class="cp-wheel"></span>':'+')+'</button>').join('')+'</div><div class="cp-grid" style="--cols:'+Math.min(4,m.options.length)+'">'+m.options.map(o=>btn(o,'select',(s.selected===o.id?'cp-selected ':'')+'cp-wheel-source')).join('')+'</div></div>';
 }
 if(kind==='drive'){
   return '<div class="cp-drive"><div class="cp-drive-track"><div class="cp-drive-car" style="--progress:'+s.at/m.steps*100+'%">'+vehicle(m.hero)+'</div><span class="cp-destination">🏁</span></div><div class="cp-route" style="--cols:'+Math.min(4,m.steps)+'">'+Array.from({length:m.steps},(_,i)=>'<button class="cp-route-dot '+(i<s.at?'cp-completed-point':i===s.at?'cp-next-point':'')+'" type="button" data-cp-action="point" data-cp-id="'+(i+1)+'" '+(i<s.at?'disabled':'')+' aria-label="Điểm '+(i+1)+'">'+(i<s.at?'✓':i+1)+'</button>').join('')+'</div></div>';
 }
 if(kind==='traffic'){
   const signal=m.signals[Math.min(s.at,m.signals.length-1)];
   return '<div class="cp-traffic"><div class="cp-signal" aria-label="'+(signal==='green'?'Đèn xanh':'Đèn đỏ')+'"><span class="'+(signal==='red'?'lit-red':'')+'"></span><span class="'+(signal==='green'?'lit-green':'')+'"></span></div><div class="cp-traffic-vehicle '+(s.at>0?'cp-arrive':'')+'">'+vehicle(m.hero)+'</div></div><div class="cp-grid" style="--cols:2">'+btn({id:'go',label:'Xe đi',art:'emoji',emoji:'🟢'},'signal')+btn({id:'stop',label:'Dừng lại',art:'emoji',emoji:'✋'},'signal')+'</div>';
 }
 const question=m.questions[Math.min(s.at,m.questions.length-1)];
 const object=kind==='plant'?'<div class="cp-plant cp-grow">'+(s.done?m.flower:s.at===0?'🌰':s.at===1?'🌱':s.at===2?'🌿':m.flower)+'</div>':question.visual?'<div class="cp-question-visual">'+art(question.visual)+'</div>':'';
 return object+'<div class="cp-grid cp-answers" style="--cols:'+Math.min(4,question.options.length)+'">'+question.options.map(o=>btn(o,'answer','',o.art!=='size'&&o.art!=='number')).join('')+'</div>';
}
function actionEffect(id){
 const marks={fire:'🚒',ambulance:'🚑',helmet:'⛑️',hose:'💦',water:'💧',station:'🏠',bell:'🔔',excavator:'🪨',dump:'⛰️',loader:'🪨',crane:'🚧',roller:'🛣️',stone:'🪨',sand:'⏳',cone:'🚧',train:'🚂',wagon:'🚃',rail:'🛤️',ticket:'🎫',green:'🟢',platform:'🚉',plane:'✈️',cloud:'☁️',sun:'☀️',moon:'🌙',airport:'🛬',bag:'🧳',ferry:'🌊',wave:'🌊',life:'🛟',dock:'⚓',fish:'🐟',sail:'⛵',soap:'🫧',towel:'✨',star:'✨',car:'✨',taxi:'🚕',soil:'🪴',seed:'🌱'};
 return marks[id]||'⭐';
}
function storyEffect(){return session?.effect?'<span class="cp-action-effect" aria-hidden="true">'+esc(actionEffect(session.effect))+'</span>':''}
function renderAll(){
 if(!session)return;progressMarkup();
 q('#game-instruction').textContent=currentPrompt();
 const {m,state:s}=session;
 if(session.free){renderFree();return;}
 stage.dataset.cpTheme=m.theme;stage.dataset.cpChapter=String(m.level);stage.classList.toggle('cp-won',session.won);
 const tally='<div class="cp-tally" aria-label="Nhiệm vụ '+s.at+' trên '+C.total(m)+'">'+Array.from({length:C.total(m)},(_,i)=>'<span class="'+(i<s.at?'filled':'')+'">'+(i<s.at?'★':'·')+'</span>').join('')+'</div>';
 const title='<div class="cp-scene-heading"><span class="cp-scene-title">'+esc(m.title)+'</span>'+tally+'</div>';
 // On completion, replace interactive controls with a celebration, keeping stage size steady.
 if(session.won){renderWin();return;}
 stage.innerHTML=themeMarkup(m)+'<div class="cp-stage-content">'+title+missionVisual()+storyEffect()+'</div>';
}
function renderWin(){
 const {m,index,final}=session,levelUp=(index+1)%3===0&&!final;
 const stars=Array.from({length:12},(_,i)=>'<i style="--i:'+i+';--x:'+((i*37)%100)+'%;--y:'+((i*53)%90)+'%">'+['★','✦','●','♥'][i%4]+'</i>').join('');
 stage.innerHTML=themeMarkup(m)+'<div class="cp-celebration"><div class="cp-confetti" aria-hidden="true">'+stars+'</div>'+(m.game.endsWith('Adventure')&&m.hero?'<div class="cp-victory-vehicle" aria-hidden="true">'+vehicle(m.hero)+'</div>':'')+storyEffect()+'<div class="cp-celebrate-icon">'+(final?'🏆':levelUp?'🥇':'⭐')+'</div><h3>'+esc(final?'Bé hoàn thành cả hành trình!':levelUp?'Tuyệt vời! Lên level mới!':'Giỏi quá! Qua màn rồi!')+'</h3><p>'+(final?'9 màn · Huy chương của bé':levelUp?'Level '+(m.level+1)+' · '+C.LEVELS[m.level]:'Đã nhận sao màn '+(index+1))+'</p>'+(final?'<button class="cp-primary" data-cp-replay>↻ Chơi lại hành trình</button><button class="cp-secondary" data-cp-home>Về trang chủ</button>':'<div class="cp-next-track"><span></span></div><button class="cp-primary" type="button" data-cp-next>Tiếp theo →</button>')+'</div>';
}
function win(){
 if(!session||session.won)return;
 const {id,index}=session;session.won=true;session.final=index===8;
 if(!progress[id].includes(index)){progress[id].push(index);progress[id].sort((a,b)=>a-b);save();updateHome();}
 rewardSound(session.final||(index+1)%3===0);
 setFeedback(session.final?'Hoan hô, bé đã nhận huy chương! 🏆':'Đã hoàn thành màn! ⭐');
 progressMarkup();renderWin();sayText(session.final?'Bé đã hoàn thành cả hành trình!':(index+1)%3===0?'Tuyệt vời! Mình lên mức mới nhé!':'Giỏi quá! Mình sang màn tiếp theo nhé!');
 if(!session.final)scheduleAdvance();
}
function nextMission(){
 if(!session||!session.won||session.final||blocked())return;
 loadMission(session.index+1,true);
}
function unlockLevel(l){
 if(!session)return;
 let target=(l-1)*3;
 if(l<1||l>3||target>0&&!progress[session.id].includes(target-1))return;
 loadMission(target,true);
}
function handleAction(kind,id,el){
 if(!session||session.free||session.won||blocked()||Date.now()<actionLockUntil)return;
 const prev=session.state,res=C.act(session.m,prev,kind,id);
 if(!res.accepted)return;
 session.state=res.state;
 if(res.correct===null){setFeedback(kind==='select'?'Bé chọn vị trí phù hợp nhé. ♥':'Bé cứ thử nhé!');renderAll();return;}
 if(!res.correct){tone(false);setFeedback('Chưa đúng rồi, bé thử một lựa chọn khác nhé! ♥');el?.classList.add('cp-wrong');setTimeout(()=>el?.classList.remove('cp-wrong'),450);return;}
 if(session.m.game.endsWith('Adventure')||session.m.kind==='plant')session.effect=id;
 if(res.state.done){win();return;}
 rewardSound(false);
 setFeedback('Đúng rồi! Bé làm tốt lắm! ⭐');
 const isQuestion=['choice','plant'].includes(session.m.kind);
 renderAll();
 if(isQuestion){actionLockUntil=Date.now()+200;sayText(currentPrompt());}
}
function renderFree(){
 if(!session?.free)return;
 const list=C.groups[session.group]||C.groups.rescue,pages=Math.ceil(list.length/4);
 session.page=Math.max(0,Math.min(pages-1,session.page));
 const chosen=list.slice(session.page*4,session.page*4+4);
 stage.dataset.cpTheme='meadow';stage.innerHTML=themeMarkup({theme:'meadow'})+'<div class="cp-stage-content"><div class="cp-world-tabs" role="group" aria-label="Nhóm phương tiện">'+Object.entries(C.groupNames).map(([id,name])=>'<button type="button" data-cp-world="'+id+'" class="'+(session.group===id?'active':'')+'">'+esc(name)+'</button>').join('')+'</div><div class="cp-grid cp-free-grid" style="--cols:'+Math.min(4,chosen.length)+'">'+chosen.map(id=>btn({id,label:C.V[id],art:'vehicle',vehicle:id},'free-vehicle')).join('')+'</div><div class="cp-page-controls"><button type="button" data-cp-page="-1" '+(session.page===0?'disabled':'')+'>←</button><span>'+esc(C.groupNames[session.group])+' · '+(session.page+1)+'/'+pages+'</span><button type="button" data-cp-page="1" '+(session.page===pages-1?'disabled':'')+'>→</button></div></div>';
}
function openFree(g='rescue'){if(!session)return;clearAdvance();finishDrag();session.free=true;session.won=false;session.final=false;session.group=g;session.page=0;session.m=C.mission('explore',session.index);session.state=C.start(session.m);progressMarkup();q('#game-instruction').textContent=currentPrompt();setFeedback('Bé chạm để khám phá các bạn xe.');renderFree();resetScroll();sayText(currentPrompt())}
function sourceAt(ev){return ev.target.closest('[data-cp-action="select"]')}
root.addEventListener('pointerdown',ev=>{
 if(!session||session.free||session.won||blocked()||drag||ev.button!==0&&ev.pointerType==='mouse')return;
 const el=sourceAt(ev);if(!el||el.disabled)return;drag={el,pointerId:ev.pointerId,x:ev.clientX,y:ev.clientY,moved:false,ghost:null,id:el.dataset.cpId};try{el.setPointerCapture(ev.pointerId)}catch(_){}
});
root.addEventListener('pointermove',ev=>{
 if(!drag||drag.pointerId!==ev.pointerId)return;
 if(!drag.moved&&Math.hypot(ev.clientX-drag.x,ev.clientY-drag.y)>9){
  drag.moved=true;const ghost=drag.el.cloneNode(true);ghost.removeAttribute('id');ghost.querySelectorAll('[id]').forEach(x=>x.removeAttribute('id'));ghost.removeAttribute('data-cp-action');ghost.setAttribute('aria-hidden','true');ghost.tabIndex=-1;ghost.classList.add('cp-drag-ghost');document.body.appendChild(ghost);drag.ghost=ghost;drag.el.classList.add('cp-dragging');
 }
 if(drag.moved){ev.preventDefault();drag.ghost.style.left=ev.clientX+'px';drag.ghost.style.top=ev.clientY+'px';}
},{passive:false});
root.addEventListener('pointerup',ev=>{
 if(!drag||drag.pointerId!==ev.pointerId)return;const d=drag;if(!d.moved){finishDrag();return;}
 const target=document.elementFromPoint(ev.clientX,ev.clientY)?.closest('[data-cp-action="target"],[data-cp-action="slot"]');
 finishDrag();suppressClick=Date.now()+350;
 if(target&&root.contains(target)&&!target.disabled&&session&&!session.won){
  const selected=C.act(session.m,session.state,'select',d.id);if(selected.accepted){session.state=selected.state;handleAction(target.dataset.cpAction,target.dataset.cpId,target);}
 }
});
root.addEventListener('pointercancel',ev=>{if(drag?.pointerId===ev.pointerId)finishDrag()});
root.addEventListener('lostpointercapture',ev=>{if(drag?.pointerId===ev.pointerId)finishDrag()});
document.addEventListener('click',ev=>{
 const el=ev.target.closest('button');if(!el)return;
 const launch=el.dataset.game,world=el.dataset.openWorld;
 if(validId(launch)||world&&C.groups[world]||el.hasAttribute('data-cp-resume')){
  ev.preventDefault();ev.stopImmediatePropagation();if(world)startGame('explore',null,world);else startGame(validId(launch)?launch:lastGame);return;
 }
 if(!session||!root.contains(el))return;
 if(el.classList.contains('settings-open')){pauseAdvance();return;} // original settings handlers
 const isControl=el.id==='close-game'||el.id==='restart-game'||el.id==='repeat-instruction'||el.hasAttribute('data-level')||[...el.attributes].some(a=>a.name.startsWith('data-cp-'));
 if(!isControl)return;
 ev.preventDefault();ev.stopImmediatePropagation();
 if(blocked()||el.disabled)return;
 if(el.id==='close-game'||el.hasAttribute('data-cp-home')){close();return;}
 if(el.id==='restart-game'){session.free?openFree(session.group):loadMission(session.index,true);return;}
 if(el.id==='repeat-instruction'){if(config.voice)sayText(session.won||session.free?announcement:currentPrompt());else setFeedback('Giọng đọc đang tắt. Bố mẹ có thể bật trong cài đặt.');return;}
 if(el.hasAttribute('data-level')){unlockLevel(Number(el.dataset.level));return;}
 if(el.hasAttribute('data-cp-next')){nextMission();return;}
 if(el.hasAttribute('data-cp-replay')){loadMission(0,true);return;}
 if(el.hasAttribute('data-cp-free')){el.dataset.cpFree==='on'?openFree(session.group):loadMission(pickNext(session.id),true);return;}
 if(el.hasAttribute('data-cp-world')){session.group=el.dataset.cpWorld;session.page=0;renderFree();return;}
 if(el.hasAttribute('data-cp-page')){session.page+=Number(el.dataset.cpPage);renderFree();return;}
 if(el.dataset.cpAction==='free-vehicle'){const id=el.dataset.cpId;setFeedback('Đây là '+C.V[id].toLowerCase()+'!');vehicleSound(id);sayText('Đây là '+C.V[id].toLowerCase()+'!');el.classList.add('cp-arrive');setTimeout(()=>el.classList.remove('cp-arrive'),500);return;}
 if(el.dataset.cpAction&&Date.now()>=suppressClick)handleAction(el.dataset.cpAction,el.dataset.cpId,el);
},true);
document.addEventListener('keydown',ev=>{if(ev.key==='Escape'&&session&&!blocked()){ev.preventDefault();ev.stopImmediatePropagation();close()}},true);
document.addEventListener('visibilitychange',()=>{if(blocked())pauseAdvance();else resumeAdvance()});
const observer=new MutationObserver(()=>{if(blocked())pauseAdvance();else resumeAdvance()});
observer.observe(q('#settings-layer'),{attributes:true,attributeFilter:['hidden']});observer.observe(q('#rest-layer'),{attributes:true,attributeFilter:['hidden']});
updateHome();
})();
