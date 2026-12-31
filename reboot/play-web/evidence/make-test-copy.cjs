// 시험용 사본 만들기: node evidence/make-test-copy.cjs <출력폴더>
// index.html의 'let dayClock=0' 줄 뒤에 window.__t 시험 고리만 붙인다. 게임 코드는 바꾸지 않는다.
const fs=require('fs'),path=require('path');const src=path.join(__dirname,'..');const out=process.argv[2]||'/tmp/gt3';
const hook="window.__t={setDay:v=>dayClock=v,pos:k=>{let t=targets.find(t=>t.key===k);return t&&{x:t.x,z:t.z,walk:!!t.walk}},targets:()=>targets.map(t=>({id:t.id,x:t.x,z:t.z,npc:!!t.group})),go:(x,z,y)=>{P.set(x,1.55,z);yaw=y;pitch=-.12},near:()=>near?.id,act:id=>act(id),face:y=>{yaw=y;pitch=-.12},me:()=>({x:P.x,z:P.z}),route:(x,z)=>route({x:P.x,z:P.z},x,z),obj:k=>targets.find(t=>t.key===k)?.group,solid:()=>solid,calm:()=>{grace=999;exposed=0},px:()=>r.getPixelRatio(),g:()=>({alarm,chase:+chase.toFixed(2),next:!!guard?.next,last:!!guard?.last,walk:!!guard?.walk,x:guard?.x,z:guard?.z,h:guard?.heading||0}),blocked:(x,z)=>blocked(x,z),vis:(x,z,n)=>visible(x,z,n?.1:.72),st:()=>({level,night,oil,ending,over,hidden,tea,unlocked,exposed:+exposed.toFixed(1),notes:[...notes.keys()],h1:document.querySelector('h1').textContent,ui:!document.querySelector('section').hidden,btn:[...document.querySelectorAll('section button')].map(b=>b.textContent)})}";
fs.mkdirSync(out,{recursive:true});
const html=fs.readFileSync(path.join(src,'index.html'),'utf8').replace(/^let dayClock=0$/m,'let dayClock=0;'+hook);
if(!html.includes('window.__t'))throw Error('hook line not found');
fs.writeFileSync(path.join(out,'index.html'),html);
for(const d of ['cast','vendor','horror'])fs.cpSync(path.join(src,d),path.join(out,d),{recursive:true});
console.log('test copy ->',out);
