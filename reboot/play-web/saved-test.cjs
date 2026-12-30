// saved() 타입 검증 시험 (브라우저 불필요): node saved-test.cjs
const fs=require('fs');const h=fs.readFileSync(__dirname+'/index.html','utf8');
const profiles=h.slice(h.indexOf('const DIFFICULTY='),h.indexOf('const EFFECT_OPTIONS='));
const src=profiles+h.match(/function saved\(\)\{.*\}\n/)[0];
const places=new Array(6),SAVE='k';let raw;const store={getItem:()=>raw};
const saved=new Function('places','SAVE','store',src+';return saved')(places,SAVE,store);
const ok={level:2,night:true,notes:[['연','메모']],tea:3,oil:2,unlocked:true};
const bad={null값:{...ok,notes:[['연',null]]},객체키:{...ok,notes:[[{},'x']]},oil문자열:{...ok,oil:'2'},oil범위:{...ok,oil:9},tea범위:{...ok,tea:-1},night문자:{...ok,night:'yes'},unlocked없음:{...ok,unlocked:undefined},범위밖장소:{...ok,level:6},notes객체:{...ok,notes:{}}};
let f=0;
for(let l=0;l<6;l++)for(const n of[false,true]){raw=JSON.stringify({...ok,level:l,night:n});if(!saved()){f++;console.log('FAIL ok',l,n)}}
for(const[k,v]of Object.entries(bad)){raw=JSON.stringify(v);if(saved()){f++;console.log('FAIL bad',k)}}
for(const [mode,cap] of Object.entries({easy:5,normal:3,hard:2})){for(let oil=0;oil<=cap;oil++){raw=JSON.stringify({...ok,difficulty:mode,oil});if(!saved()){f++;console.log('FAIL mode',mode,oil)}}raw=JSON.stringify({...ok,difficulty:mode,oil:cap+1});if(saved()){f++;console.log('FAIL cap',mode)}}
raw=JSON.stringify({...ok,difficulty:'unknown'});if(saved())f++;
raw='{깨진';if(saved())f++;raw=null;if(saved())f++;
console.log(f?'실패 '+f:'통과: 기존 저장·난이도별 저장·손상 데이터 검사');process.exit(f?1:0);
