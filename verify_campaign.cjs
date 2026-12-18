'use strict';
const assert=require('node:assert/strict'),C=require('./dist/campaign-data.js');
const seen=new Set();let iterations=0,accepted=0,wrong=0;
for(const game of C.ids){
 const names=new Set(),completed=[];
 for(let i=0;i<9;i++){
  const m=C.mission(game,i);
  assert.equal(m.level,Math.floor(i/3)+1);assert.equal(m.number,i%3+1);
  assert(!seen.has(m.id));seen.add(m.id);assert(m.title&&!names.has(m.title),m.id);names.add(m.title);
  assert(C.total(m)>=1&&C.total(m)<=9,m.id);
  assert.equal(C.unlocked(completed),i);
  const click=(s,type,id,want)=>{const res=C.act(m,s,type,id);iterations++;assert.equal(res.accepted,true,m.id+' '+type+' '+id);assert.equal(res.correct,want,m.id+' '+type+' '+id);if(want===true)accepted++;if(want===false){wrong++;assert.deepEqual(res.state,s);}return res.state};
  let s=C.start(m);
  if(m.kind==='match'){
   assert.equal(new Set(m.pairs.map(p=>p.id)).size,m.pairs.length);
   for(const [j,p] of m.pairs.entries()){
    s=click(s,'select',p.id,null);
    if(j===0&&m.pairs.length>1)s=click(s,'target',m.pairs[1].id,false);
    s=click(s,'target',p.id,true);
    assert.equal(C.act(m,s,'target',p.id).accepted,false);
   }
  }else if(m.kind==='wheels'){
   if(m.options.some(o=>o.id!=='round')){s=click(s,'select',m.options.find(o=>o.id!=='round').id,null);s=click(s,'slot','1',false);}
   s=click(s,'select','round',null);
   s=click(s,'slot','1',true);assert.equal(C.act(m,s,'slot','1').accepted,false);
   s=click(s,'slot','2',true);
  }else if(m.kind==='drive'){
   s=click(s,'point','2',false);
   for(let j=1;j<=m.steps;j++)s=click(s,'point',String(j),true);
  }else if(m.kind==='traffic'){
   for(const signal of m.signals){const good=signal==='green'?'go':'stop';s=click(s,'signal',good==='go'?'stop':'go',false);s=click(s,'signal',good,true);}
  }else{
   for(const q of m.questions){
    assert(q.prompt);assert(q.options.length>=2);assert(q.options.every(o=>o?.id&&o.label),m.id);
    assert.equal(new Set(q.options.map(o=>o.id)).size,q.options.length,m.id);
    assert(q.options.find(o=>o.id===q.answer),m.id);
    s=click(s,'answer',q.options.find(o=>o.id!==q.answer).id,false);s=click(s,'answer',q.answer,true);
   }
  }
  assert(s.done,m.id);assert.equal(s.at,C.total(m));
  assert.equal(C.act(m,s,'answer','anything').accepted,false);
  completed.push(i);
 }
 assert.equal(completed.length,9);assert.equal(C.unlocked(completed),8);
}
assert.equal(seen.size,198);
assert.equal(Object.values(C.groups).flat().length,40);
assert.equal(new Set(Object.values(C.groups).flat()).size,40);
console.log('PASS: '+seen.size+' distinct missions, 22 games, 3 levels each, 3 missions/level.');
console.log('PASS: '+iterations+' actions, '+accepted+' correct and '+wrong+' intentionally wrong; every mission completes, wrong input and duplicate drops cannot advance.');
console.log('PASS: 40 vehicles, 7 categories, contiguous level progress.');
