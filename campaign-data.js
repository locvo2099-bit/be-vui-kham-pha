/* Bé Vui Khám Phá 4.0 — original 9-mission campaign data and rules. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.BVCampaign=api;})(typeof window!=='undefined'?window:globalThis,function(){
'use strict';
const LEVELS=['Làm quen','Khám phá','Thử thách'], THEMES=['meadow','town','garden','sunset','river','forest','night','rainbow','festival'];
const V={
fire:'Xe cứu hỏa',ambulance:'Xe cứu thương',police:'Xe cảnh sát',tow:'Xe cứu hộ',fireladder:'Xe thang cứu hỏa',excavator:'Máy xúc',dump:'Xe ben',mixer:'Xe trộn bê tông',dozer:'Máy ủi',loader:'Máy xúc lật',crane:'Xe cẩu',roller:'Xe lu',forklift:'Xe nâng',bus:'Xe buýt',trash:'Xe rác',car:'Ô tô',taxi:'Xe taxi',truck:'Xe tải',van:'Xe giao hàng',carrier:'Xe chở ô tô',sweeper:'Xe quét đường',watertruck:'Xe tưới nước',train:'Tàu hỏa',highspeed:'Tàu cao tốc',metro:'Tàu điện',steam:'Tàu hơi nước',freight:'Tàu hàng',plane:'Máy bay',helicopter:'Trực thăng',cargoplane:'Máy bay hàng',propplane:'Máy bay cánh quạt',seaplane:'Thủy phi cơ',boat:'Thuyền',ferry:'Phà',tug:'Tàu kéo',fishing:'Thuyền đánh cá',sail:'Thuyền buồm',submarine:'Tàu ngầm',tractor:'Máy kéo',combine:'Máy gặt'};
const groups={rescue:['fire','ambulance','police','tow','fireladder'],works:['excavator','dump','mixer','dozer','loader','crane','roller','forklift'],street:['bus','trash','car','taxi','truck','van','carrier','sweeper','watertruck'],rail:['train','highspeed','metro','steam','freight'],sky:['plane','helicopter','cargoplane','propplane','seaplane'],water:['boat','ferry','tug','fishing','sail','submarine'],farm:['tractor','combine']};
const groupNames={rescue:'Cứu hộ',works:'Công trường',street:'Đường phố',rail:'Đường sắt',sky:'Bầu trời',water:'Mặt nước',farm:'Nông trại'};
const ids=['explore','garage','wheels','shadow','drive','vehiclecount','where','traffic','colors','shapes','animals','count','tidy','puzzle','size','plant','fireAdventure','digAdventure','trainAdventure','flightAdventure','ferryAdventure','washAdventure'];
const e=(id,label,emoji)=>({id,label,art:'emoji',emoji}),v=(id,label=V[id]||id)=>({id,label,art:'vehicle',vehicle:id});
const n=(id)=>({id:String(id),label:String(id),art:'number',value:id});
const c=(id,label,color,art='ball')=>({id,label,art,color});
const pal=[c('red','Đỏ','#dc6550'),c('yellow','Vàng','#e9bb5b'),c('blue','Xanh dương','#6faabd'),c('green','Xanh lá','#55a76a'),c('purple','Tím','#b48ce2'),c('orange','Cam','#e99a5a')];
const shapes=[['circle','Tròn'],['square','Vuông'],['triangle','Tam giác'],['star','Ngôi sao'],['heart','Trái tim'],['diamond','Hình thoi']].map(([id,label],i)=>({id,label,art:'shape',color:pal[i].color,shape:id}));
const animals=[e('cat','Mèo','🐱'),e('dog','Chó','🐶'),e('cow','Bò','🐮'),e('duck','Vịt','🦆'),e('elephant','Voi','🐘'),e('rabbit','Thỏ','🐰'),e('chicken','Gà','🐔'),e('bear','Gấu','🐻'),e('monkey','Khỉ','🐵')];
const fruits=[e('apple','Táo','🍎'),e('banana','Chuối','🍌'),e('orange','Cam','🍊'),e('strawberry','Dâu','🍓'),e('pear','Lê','🍐'),e('grape','Nho','🍇'),e('peach','Đào','🍑'),e('watermelon','Dưa hấu','🍉'),e('pineapple','Dứa','🍍')];
const tidy=[['book','Sách','📘','Kệ sách','📚'],['shoe','Giày','👟','Tủ giày','🗄️'],['toy','Gấu bông','🧸','Giỏ đồ chơi','🧺'],['apple','Táo','🍎','Giỏ trái cây','🧺'],['cup','Cốc','🥤','Khay cốc','🍽️'],['shirt','Áo','👕','Tủ áo','🚪'],['ball','Bóng','⚽','Hộp bóng','📦'],['spoon','Thìa','🥄','Khay thìa','🍴'],['pencil','Bút','✏️','Hộp bút','✏️']].map(([id,label,emoji,tl,te])=>({id,source:e(id,label,emoji),target:e(id,tl,te)}));
const take=(arr,start,count)=>Array.from({length:Math.min(arr.length,count)},(_,i)=>arr[(start+i)%arr.length]);
const uniq=arr=>[...new Map(arr.map(x=>[x.id,x])).values()];
const order=(arr,seed)=>{const a=arr.slice();let x=(seed+1)*9973;for(let i=a.length-1;i>0;i--){x=(x*16807)%2147483647;const j=x%(i+1);[a[i],a[j]]=[a[j],a[i]];}return a;};
const choice=(prompt,answer,others,seed,limit=3,visual=null)=>({prompt,answer:answer.id,options:order(uniq([answer,...others]).slice(0,limit),seed),visual});
const pair=(source,target)=>({id:source.id,source,target:{...target,id:source.id}});
const vehicleGroups=[...Object.keys(groups),'mixed','mixed'];
const destinations=[['road','Đường bộ','🛣️'],['sky','Bầu trời','☁️'],['water','Mặt nước','🌊'],['rail','Đường ray','🛤️'],['farm','Cánh đồng','🌾']].map(x=>e(...x));
const where=[['fire',0],['plane',1],['boat',2],['train',3],['tractor',4],['helicopter',1],['ferry',2],['bus',0],['metro',3],['combine',4]].map(([id,d])=>pair(v(id),destinations[d]));
const action={
fire:v('fire'),ambulance:v('ambulance'),police:v('police'),hose:{id:'hose',label:'Vòi nước',art:'vehicle',vehicle:'prop_hose'},water:e('water','Nước','💧'),helmet:e('helmet','Mũ bảo hộ','⛑️'),bell:e('bell','Chuông báo','🔔'),station:e('station','Trạm cứu hỏa','🏠'),tree:e('tree','Cây xanh','🌳'),flower:e('flower','Hoa','🌻'),soap:{id:'soap',label:'Xà phòng',art:'vehicle',vehicle:'prop_soap'},towel:e('towel','Khăn lau','🧽'),brush:e('brush','Bàn chải','🪥'),car:v('car'),taxi:v('taxi'),bus:v('bus'),truck:v('truck'),dump:v('dump'),excavator:v('excavator'),loader:v('loader'),crane:v('crane'),roller:v('roller'),stone:e('stone','Đá','🪨'),sand:e('sand','Cát','⏳'),cone:e('cone','Cọc tiêu','🚧'),train:v('train'),metro:v('metro'),wagon:{id:'wagon',label:'Toa tàu',art:'vehicle',vehicle:'prop_wagon'},rail:e('rail','Đường ray','🛤️'),ticket:e('ticket','Vé','🎫'),clock:e('clock','Đồng hồ','🕒'),platform:e('platform','Nhà ga','🚉'),green:e('green','Đèn xanh','🟢'),red:e('red','Đèn đỏ','🔴'),plane:v('plane'),helicopter:v('helicopter'),cloud:e('cloud','Mây','☁️'),sun:e('sun','Mặt trời','☀️'),moon:e('moon','Mặt trăng','🌙'),airport:e('airport','Sân bay','🛬'),bag:e('bag','Vali','🧳'),boat:v('boat'),ferry:v('ferry'),sail:v('sail'),life:e('life','Phao cứu sinh','🛟'),dock:e('dock','Bến phà','⚓'),fish:e('fish','Cá','🐟'),wave:e('wave','Sóng nước','🌊'),bridge:e('bridge','Cây cầu','🌉'),star:e('star','Ngôi sao','⭐'),gift:e('gift','Quà','🎁'),apple:e('apple','Táo','🍎'),leaf:e('leaf','Lá','🍃')
};
const stories={
fireAdventure:{theme:'town',hero:'fire',rows:[
 ['Chuông reo','Chạm chiếc xe cứu hỏa.','fire','bus','taxi'],['Chuẩn bị','Chọn mũ bảo hộ.','helmet','flower','apple'],['Tới nơi','Tìm vòi nước của xe.','hose','soap','towel'],
 ['Trời nắng','Chọn nước để dập lửa.','water','stone','sand'],['Gọi cứu hộ','Chọn chuông báo.','bell','clock','ticket'],['Đường về','Tìm trạm cứu hỏa.','station','airport','dock'],
 ['Đội cứu hộ','Chọn xe chở người cần chăm sóc.','ambulance','fire','taxi','bus'],['Lắp dụng cụ','Tìm vòi nước, rồi chọn nước.','hose','water','soap','towel'],['Về trạm','Chọn trạm và xe để về đích.','station','fire','dock','airport']
]},
digAdventure:{theme:'sand',hero:'excavator',rows:[
 ['Máy xúc thức dậy','Tìm máy xúc.','excavator','bus','taxi'],['Xúc cát','Chọn cát.','sand','flower','apple'],['Chở vật liệu','Tìm xe ben.','dump','car','bus'],
 ['Dọn công trường','Chọn máy xúc lật.','loader','train','boat'],['Nâng vật liệu','Tìm xe cẩu.','crane','roller','bus'],['Làm đường','Chọn xe lu.','roller','plane','ambulance'],
 ['Đá và cát','Tìm đá để chuyển đi.','stone','water','apple','leaf'],['Cọc tiêu an toàn','Chọn cọc tiêu và mũ bảo hộ.','cone','helmet','soap','gift'],['Xong công trình','Chọn máy xúc và xe ben về bãi.','excavator','dump','taxi','boat']
]},
trainAdventure:{theme:'forest',hero:'train',rows:[
 ['Ra nhà ga','Tìm đầu tàu.','train','car','boat'],['Nối toa','Tìm toa tàu.','wagon','truck','bus'],['Lên đường','Chọn đường ray.','rail','wave','bridge'],
 ['Mua vé','Tìm vé tàu.','ticket','apple','soap'],['Đèn tín hiệu','Chọn đèn xanh để đi.','green','red','moon'],['Dừng ở ga','Tìm nhà ga.','platform','dock','airport'],
 ['Chuyến tàu mới','Tìm tàu điện.','metro','airplane','bus','car'],['Chuẩn bị khởi hành','Chọn vé rồi đèn xanh.','ticket','green','red','clock'],['Tàu về ga','Chọn đường ray rồi nhà ga.','rail','platform','wave','dock']
]},
flightAdventure:{theme:'sky',hero:'plane',rows:[
 ['Chuẩn bị bay','Tìm máy bay.','plane','train','car'],['Hành lý','Tìm vali.','bag','stone','apple'],['Qua mây','Chọn đám mây.','cloud','flower','fish'],
 ['Bay lên cao','Tìm mặt trời.','sun','moon','leaf'],['Bạn trên trời','Chọn trực thăng.','helicopter','boat','bus'],['Hạ cánh','Tìm sân bay.','airport','dock','platform'],
 ['Bay buổi tối','Tìm mặt trăng.','moon','sun','flower','water'],['Chuẩn bị du lịch','Chọn vé và vali.','ticket','bag','soap','stone'],['Hạ cánh an toàn','Chọn máy bay rồi sân bay.','plane','airport','boat','platform']
]},
ferryAdventure:{theme:'river',hero:'ferry',rows:[
 ['Xe tới bến','Tìm ô tô.','car','train','plane'],['Lên phà','Chọn phà.','ferry','bus','truck'],['Trên sông','Chọn sóng nước.','wave','rail','cloud'],
 ['An toàn','Tìm phao cứu sinh.','life','apple','soap'],['Bạn dưới nước','Tìm chú cá.','fish','flower','moon'],['Bến đến','Tìm bến phà.','dock','platform','airport'],
 ['Thuyền trên sông','Tìm thuyền buồm.','sail','bus','helicopter','roller'],['Sẵn sàng qua sông','Chọn phao và phà.','life','ferry','bag','train'],['Cập bến','Chọn phà rồi bến phà.','ferry','dock','plane','station']
]},
washAdventure:{theme:'garden',hero:'car',rows:[
 ['Xe đến tiệm','Tìm ô tô.','car','train','boat'],['Bọt xà phòng','Chọn xà phòng.','soap','apple','stone'],['Xịt rửa','Chọn vòi nước.','hose','bag','flower'],
 ['Rửa sạch','Chọn nước.','water','sand','leaf'],['Lau khô','Chọn khăn lau.','towel','ticket','apple'],['Xe lấp lánh','Chọn ngôi sao sáng.','star','stone','moon'],
 ['Xe khách mới','Tìm xe taxi.','taxi','train','plane','boat'],['Rửa và lau','Chọn xà phòng rồi khăn lau.','soap','towel','gift','sand'],['Tạm biệt xe','Chọn vòi nước rồi ô tô sạch.','hose','car','stone','leaf']
]}
};
// Use official game vocabulary consistently; the distractor is an actual vehicle.
action.airplane=action.plane;
const names={
explore:['Gara cứu hộ','Gara công trường','Gara đường phố','Những đoàn tàu','Bầu trời rộng','Bến nước vui','Nông trại nhỏ','Gara nhiều bạn','Lễ hội phương tiện'],
garage:['Gara buổi sáng','Gara cầu vồng','Gara vườn hoa','Gara thành phố','Gara hoàng hôn','Gara bên sông','Gara rừng xanh','Gara đêm sao','Gara lễ hội'],
wheels:['Xe cứu hỏa','Xe cứu thương','Kiểm tra bánh','Xưởng sáng sớm','Xưởng cầu vồng','Xe sẵn sàng','Xưởng ban đêm','Đội sửa xe','Về gara mới'],
shadow:['Xe cứu hộ','Công trường','Đường phố','Đường ray','Bầu trời','Bến sông','Nông trại','Gara lớn','Lễ hội xe'],
drive:['Về nhà','Đến công viên','Qua vườn hoa','Ghé thành phố','Ra bến sông','Đi qua rừng','Đón đèn sao','Cùng đến trường','Về đích lễ hội'],
vehiclecount:['Đếm xe cứu hộ','Đếm xe công trường','Đếm xe phố','Đếm đoàn tàu','Đếm máy bay','Đếm thuyền','Đếm máy kéo','Đếm xe nhiều màu','Đếm xe lễ hội'],
where:['Đường và trời','Sông và đường','Đường ray','Cánh đồng','Bay và bơi','Tàu và xe','Bạn ở đâu?','Đi xa hơn','Bản đồ lớn'],
traffic:['Đèn đầu tiên','Ngã tư nhỏ','Cổng trường','Đường thành phố','Qua công viên','Gần bến sông','Đường ban tối','Ngã tư cầu vồng','Về nhà an toàn'],
colors:['Hai màu thân quen','Bóng trong vườn','Bóng cầu vồng','Rổ sắc màu','Màu buổi chiều','Bóng bên sông','Rổ rừng xanh','Bóng đêm sao','Lễ hội màu sắc'],
shapes:['Tròn và vuông','Tam giác vui','Ngôi sao nhỏ','Hình trong phố','Trái tim xinh','Hình thoi','Hình rừng xanh','Hình đêm sao','Lễ hội hình'],
animals:['Bạn trong nhà','Bạn nông trại','Bạn nhỏ vui','Vườn thú','Chim và thỏ','Bạn trong rừng','Thú buổi chiều','Vườn thú lớn','Lễ hội muôn loài'],
count:['Táo ngọt','Chuối vàng','Cam tươi','Dâu đỏ','Lê xanh','Nho tím','Đào hồng','Dưa hấu','Dứa thơm'],
tidy:['Góc đọc sách','Góc để giày','Góc đồ chơi','Góc ăn nhẹ','Góc uống nước','Góc quần áo','Góc thể thao','Góc bếp','Góc học tập'],
puzzle:['Xe cứu hỏa','Máy xúc','Thế giới xe','Xe cứu hỏa nhiều mảnh','Máy xúc nhiều mảnh','Thành phố nhiều mảnh','Xe cứu hỏa thử thách','Máy xúc thử thách','Bức tranh lễ hội'],
size:['Bóng lớn nhỏ','Bóng màu vàng','Bóng trong vườn','Ba quả bóng','Bóng bên sông','Bóng cầu vồng','Bóng ban đêm','Bóng trong rừng','Bóng lễ hội'],
plant:['Hạt đậu','Mầm non','Hoa vàng','Vườn hướng dương','Chậu tulip','Vườn trái cây','Vườn buổi sáng','Vườn cầu vồng','Vườn hoa lễ hội']
};
function mission(game,index){
 if(!ids.includes(game)||!Number.isInteger(index)||index<0||index>8)throw new Error('Invalid mission');
 const l=Math.floor(index/3),k=index%3,seed=ids.indexOf(game)*97+index*13,limit=2+l,qty=2+l;
 const m={id:game+'-'+(index+1),game,index,level:l+1,number:k+1,title:names[game]?.[index]||stories[game]?.rows[index][0],theme:THEMES[index],kind:'choice',intro:'',questions:[],hero:'fire'};
 const q=(prompt,a,others,visual=null,s=0)=>choice(prompt,a,others,seed+s,limit,visual);
 const pool=Object.keys(V);
 if(stories[game]){
   const story=stories[game],row=story.rows[index], [title,prompt,a,b,...rest]=row; m.theme=story.theme+'-'+k;m.hero=story.hero;m.title=title;m.intro=prompt;
   const multi=prompt.includes(' rồi ')||prompt.includes(' và ');
   const firstPrompt=multi?'Trước tiên, tìm '+action[a].label.toLowerCase()+' nhé!':prompt;
   m.questions=[q(firstPrompt,action[a],[action[b],...rest.map(x=>action[x])],{art:'vehicle',vehicle:story.hero})];
   if(multi)m.questions.push(q('Tiếp theo, tìm '+action[b].label.toLowerCase()+' nhé!',action[b],[action[a],...rest.map(x=>action[x])],{art:'vehicle',vehicle:story.hero},1));
   else if(l>=1){const follow=story.rows[(index+1)%9],target=action[follow[2]];m.questions.push(q('Bé tìm '+target.label.toLowerCase()+' để nhận sao nhé!',target,uniq(follow.slice(3).map(x=>action[x]).concat([action[a],action[b]])).filter(x=>x.id!==target.id),{art:'vehicle',vehicle:story.hero},2))}
   if(l===2&&m.questions.length<3){const target=action[story.rows[(index+2)%9][2]];m.questions.push(q('Cuối cùng tìm '+target.label.toLowerCase()+' nhé!',target,[action[a],action[b],...rest.map(x=>action[x])].filter(x=>x.id!==target.id),{art:'vehicle',vehicle:story.hero},3))}
   return m;
 }
 switch(game){
 case 'explore':{const g=vehicleGroups[index],list=g==='mixed'?take(pool,index*4,8):groups[g];m.hero=list[0];m.intro='Tìm phương tiện được gọi tên.';m.questions=take(list,k,Math.min(l+1,list.length)).map((x,i)=>q('Tìm '+V[x].toLowerCase()+' nhé!',v(x),uniq([...list,...take(pool,seed%pool.length,8)].map(y=>v(y))).filter(y=>y.id!==x),null,i));break;}
 case 'garage':{m.kind='match';m.intro='Đưa từng xe về gara cùng màu.';m.hero='car';m.pairs=take(pal,index,qty).map(x=>pair({...x,art:'coloredCar'}, {...x,art:'garage'}));break;}
 case 'colors':{m.kind='match';m.intro='Đưa bóng vào rổ cùng màu.';m.hero='';m.pairs=take(pal,index+1,qty).map(x=>pair(x,{...x,art:'basket'}));break;}
 case 'shapes':{m.kind='match';m.intro='Ghép hình với ô cùng hình dạng.';m.hero='';m.pairs=take(shapes,index,qty).map(x=>pair(x,{...x,art:'outline'}));break;}
 case 'shadow':{m.kind='match';m.intro='Chạm hoặc kéo xe vào bóng của nó.';const list=groups[Object.keys(groups)[index%7]];const vs=uniq([...list,...take(pool,seed%pool.length,5)].map(x=>v(x))).slice(0,qty);m.hero=vs[0].id;m.pairs=vs.map(x=>pair(x,{...x,art:'silhouette',label:'Bóng '+x.label.toLowerCase()}));break;}
 case 'where':{m.kind='match';m.intro='Đưa phương tiện đến nơi di chuyển đúng.';const found=[];for(const p of take(where,index,where.length)){if(!found.some(x=>x.target.emoji===p.target.emoji))found.push(p);if(found.length===qty)break;}m.pairs=found;m.hero=found[0].id;break;}
 case 'tidy':{m.kind='match';m.intro='Cất các đồ vật về đúng chỗ.';m.hero='';m.pairs=take(tidy,index,tidy.length).filter((p,i,list)=>list.findIndex(x=>x.target.emoji===p.target.emoji)===i).slice(0,qty);break;}
 case 'wheels':{m.kind='wheels';m.intro='Chọn bánh xe tròn rồi chạm vào từng vị trí còn thiếu.';m.hero=index%2?'ambulance':'fire';m.body=m.hero==='fire'?'firebody':'ambulancebody';m.options=[{id:'round',label:'Bánh tròn',art:'wheel'},...take(shapes.filter(x=>x.id!=='circle'),k,Math.min(3,l+(k===2?1:0)))];m.options=order(m.options,seed);m.slots=2;break;}
 case 'drive':{m.kind='drive';m.intro='Chạm các điểm theo thứ tự để đưa xe tới đích.';m.hero=['fire','bus','taxi','ambulance','car','truck','police','tractor','bus'][index];m.steps=3+l+k;break;}
 case 'traffic':{m.kind='traffic';m.intro='Đèn xanh cho xe đi, đèn đỏ cho xe dừng.';m.hero=['car','bus','taxi','fire','truck','ambulance','police','car','bus'][index];m.signals=Array.from({length:3+l+k},(_,i)=>(i+k+(i>2&&index%2===1?1:0))%2===0?'green':'red');break;}
 case 'vehiclecount':case 'count':{const isVehicle=game==='vehiclecount';m.hero=isVehicle?pool[(index*5)%pool.length]:'';m.intro='Cùng đếm rồi chọn số đúng.';const max=2+l+k;const amounts=take(Array.from({length:max},(_,i)=>i+1),index,Math.min(l+1,max));m.questions=amounts.map((amount,i)=>{const obj=isVehicle?v(pool[(index*4+i)%pool.length]):fruits[(index+i)%fruits.length];return choice('Có bao nhiêu '+(isVehicle?'chiếc xe':'quả')+'?',n(amount),Array.from({length:max},(_,i)=>n(i+1)).filter(x=>x.id!==String(amount)),seed+i,max,{art:'count',item:obj,amount})});break;}
 case 'animals':{m.hero='';m.intro='Tìm bạn thú được gọi tên.';m.questions=take(animals,index,l+1).map((a,i)=>q('Bé tìm '+a.label.toLowerCase()+' nhé!',a,take(animals,index+2,animals.length).filter(x=>x.id!==a.id),null,i));break;}
 case 'size':{m.hero='';m.intro='So sánh kích thước những quả bóng.';m.questions=Array.from({length:l+1},(_,i)=>{const balls=Array.from({length:2+l},(_,j)=>({id:'size'+j,label:j===0?'Nhỏ nhất':j===l+1?'Lớn nhất':'Quả bóng',art:'size',color:pal[(index+i)%pal.length].color,size:36+j*16}));const big=(index+i)%2===0,a=balls[big?balls.length-1:0];return q('Chọn quả bóng '+(big?'lớn nhất':'nhỏ nhất')+' nhé!',a,balls.filter(x=>x.id!==a.id),null,i)});break;}
 case 'puzzle':{m.kind='match';m.hero='';m.intro='Ghép từng mảnh vào phần tranh đúng.';const img=['puzzle-fire.webp','puzzle-excavator.webp','hero-world.webp'][k];const cols=2,rows=l===0?1:l===1?2:3;m.pairs=Array.from({length:cols*rows},(_,i)=>{const o={id:'piece'+i,label:'Mảnh '+(i+1),art:'piece',img,cols,rows,i};return pair(o,{...o,label:'Ô '+(i+1),art:'ghostpiece'})});m.puzzle=true;break;}
 case 'plant':{m.kind='plant';m.hero='';m.intro='Chăm cây đủ đất, ánh sáng và nước để cây lớn lên.';m.flower=['🌱','🌿','🌻','🌻','🌷','🍓','🌼','🌺','🌸'][index];const steps=[e('soil','Đất','🪴'),e('water','Nước','💧'),e('sun','Ánh sáng','☀️'),e('seed','Hạt giống','🌰')];const recipes=[[3,1],[0,3],[1,2],[0,3,1],[3,1,2],[0,3,2],[0,3,1,2],[3,0,1,2],[0,1,3,2]];const targets=recipes[index].map(i=>steps[i]);m.questions=targets.map((target,i)=>q('Cây cần '+target.label.toLowerCase()+' ở bước này.',target,steps.filter(x=>x.id!==target.id),null,i));break;}
 }
 return m;
}
function total(m){if(m.kind==='match')return m.pairs.length;if(m.kind==='wheels')return m.slots;if(m.kind==='drive')return m.steps;if(m.kind==='traffic')return m.signals.length;return m.questions.length;}
function start(m){return {at:0,matched:[],selected:null,done:false};}
function act(m,s,kind,id){
 if(s.done)return {state:s,accepted:false};let ns={...s,matched:[...s.matched]},correct=false,changed=false;
 if(m.kind==='match'){
   if(kind==='select'&&m.pairs.some(p=>p.id===id)&&!s.matched.includes(id)){ns.selected=id;return {state:ns,accepted:true,correct:null};}
   if(kind!=='target'||!s.selected||s.matched.includes(id))return {state:s,accepted:false};
   correct=s.selected===id;if(correct){ns.matched.push(id);ns.selected=null;ns.at++;changed=true;}
 }else if(m.kind==='wheels'){
   if(kind==='select'&&m.options.some(o=>o.id===id)){ns.selected=id;return {state:ns,accepted:true,correct:null};}
   if(kind!=='slot'||!s.selected||s.matched.includes(id)||!['1','2'].includes(id))return {state:s,accepted:false};
   correct=s.selected==='round';if(correct){ns.matched.push(id);ns.at++;changed=true;}
 }else if(m.kind==='drive'){if(kind!=='point')return {state:s,accepted:false};correct=String(s.at+1)===id;if(correct){ns.at++;changed=true;}}
 else if(m.kind==='traffic'){if(kind!=='signal')return {state:s,accepted:false};correct=(m.signals[s.at]==='green'?'go':'stop')===id;if(correct){ns.at++;changed=true;}}
 else{if(kind!=='answer'||!m.questions[s.at].options.some(o=>o.id===id))return {state:s,accepted:false};correct=m.questions[s.at].answer===id;if(correct){ns.at++;changed=true;}}
 if(changed)ns.done=ns.at>=total(m);
 return {state:ns,accepted:true,correct};
}
function unlocked(completed){for(let i=0;i<9;i++)if(!completed.includes(i))return i;return 8;}
return {ids,LEVELS,THEMES,V,groups,groupNames,mission,total,start,act,unlocked,order};
});
