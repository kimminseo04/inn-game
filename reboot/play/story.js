const places=['천등여관','마지막 나루','목소리 장터','수몰 마을','종루','귀환 수문']
const notes=new Map()
let tea=0,serveTime=0,oil=3,ending=false,unlocked=false
function act(id){
 const has=k=>notes.has(k),all=(...ks)=>ks.every(has)
 function take(text){notes.set(id,text);return text}
 function quiz(q,opts,correct,success){
  panel(id,q,[...opts.map((o,i)=>[o,()=>{if(i===correct)success();else{oil=Math.max(0,oil-1);panel('…','대답이 없다. 등잔의 심지가 짧아졌다.')}}]),['물러서기',close]])
 }
 let msg='아무 일도 일어나지 않는다.'
 switch(id){
 case '연':
 if(night)msg='“명부에 없는 이름은 새벽을 못 봐.”'
 else if(has('두 찻잔')&&has('봉인지')){
 notes.set('연과 단','연은 봉인지가 두 겹이었다고 했다. 단이 지킨 곳은 복도 문뿐이다.')
 msg='연　“두 잔이 다 식은 걸 내가 봤는데…. 단 님, 뒷문도 보셨어요?”\n단　“난 여기 앉아 있었어. 복도 쪽 문만 봤지.”\n연　“어쩐지 봉인지 끝이 두 겹이더라.”'
 }
 else if(has('단'))msg=take('“빈 잔도 다 거뒀니? 칠 호실 빗장을 풀어 두마.”') 
 else msg=take('“그 당번패… 새로 온 일손이구나. 주방의 무가 내준 차를 꽃비 손님께 전해 드려.”')
 if(has('단')&&!unlocked){unlocked=true;build()}
 break
 case '찻상':
 if(tea===1||tea===2){
 tea=3-tea
 sound(745,.32)
 msg=tea===2?'찻잔을 두 손으로 받쳤다. 따뜻한 김이 오른다.':'찻잔을 다시 상 위에 내려놓았다.'
 }else msg=tea===3?'잔 받침에 둥근 자국이 남아 있다.':'비어 있는 찻상이다.'
 break
 case '무':
 if(has('연')&&!tea)tea=1
 if(tea===3){msg=night?'장작불이 꺼졌다.':'“꽃비 손님이 찻잔을 다 비우셨군.”';break}
 msg=night?'찬물만 끓고 있다.':has('연')?take('“화덕 옆 찻상에 차를 뒀어. 단에게 전해. 첫 종이 울릴 때 칠 호실에 한 주전자를 들였지. 한 번에 두 잔을 따랐어.”'):'“일손은 접수처에서 받아.”';break
 case '단':if(night){msg='단의 손가락 사이에서 꽃잎이 검게 물든다.';break}
 if(has('연과 단')){msg='“문은 열리지 않았어. 하지만 물소리가 잠시 멎었지.”';break}
 if(tea===3){msg='“국화 향이 아직 남아 있네요.”';break}
 if(tea===2){tea=3;serveTime=1.3}
 msg=tea===3?take('“고마워요. 두 번째 종 이후론 아무도 들어가지 않았어요.”\n꽃잎 아래 찢긴 해표 반쪽. 04…  동행 두 명.'): '“차가 늦네요.”';break
 case '윤':msg=night?'“거기 누구냐.”':'“해가 지면 열쇠 없는 방은 아무도 지켜주지 않아.”';break
 case '칠 호실':if(!unlocked){msg='빗장이 걸려 있다.';break}
 if(night){msg='빈 방에 이슬이 맺혔다.';break}
 if(!all('두 찻잔','봉인병','봉인지')){msg='문 안쪽에 긁힌 자국이 있다.';break}
 return quiz('해표 042에 등록된 일행은?', ['한 명','두 명','세 명'],1,()=>quiz('둘째 종 뒤의 방문을 부정한 증언과 어긋나는 것은?', ['해표의 인원','찻잔의 온도와 봉인 시각','주전자의 개수'],1,()=>{take('둘째 종 뒤 누군가 잔을 다시 채웠다. 042의 두 사람 중 한 사람의 기억이 봉인됐다.');night=true;grace=6;build();panel('황혼','숙소 명부에 내 이름이 없다.\n윤의 등불이 복도 끝에서 돌아선다.')}))
 case '두 찻잔':msg=take('셋째 종. 불씨도 볕도 닿지 않는 방. 같은 크기의 잔. 왼쪽은 차갑다. 오른쪽 잔 안에는 말라붙은 차 자국 위로 새 찻잎이 떠 있다. 아직 따뜻하다.');break
 case '봉인병':msg=take('병 속 해표 …2. 왼쪽 찢긴 섬유가 단의 해표와 맞는다. 봉인된 기억 한 사람분.');break
 case '봉인지':msg=take('둘째 종 검문 시 인원 없음. 찻잔 두 점 모두 냉각 확인. 셋째 종에 기억 한 건 입고.');break
 case '물독':msg=night?take('달빛에 드러난 문구. 계약이 없는 자에게는 방이 없다.\n“언니, 나 수영 못 하잖아.”\n소리. 내 동생의 이름이다.'): '독 안에서 물 떨어지는 소리가 난다.';break
 case '병풍':case '빨래 바구니':hidden=hidden?false:id;msg=hidden?'숨을 죽인다. E로 나오기.':'그늘에서 나왔다.';break
 case '깨진 병':msg=take('“언니, 여기야…” 파편마다 같은 숨소리가 난다. 바닥에는 세 줄의 바퀴 자국.');break
 case '매표소':msg=take('042 승객 한 명, 하선 미확인. 화물은 세 바퀴 수레로 인계.');break
 case '거래 장부':msg=take('삼륜차 화물 042. 받은 값은 목소리 하나, 내준 것은 두 사람이 탈 귀환표. 인도처는 버드나무 골목.');break
 case '소리병':msg='“언니, 여기야…”\n나루의 유리 조각과 똑같은 숨소리다.';sound(311);break
 case '골목패':return quiz('어디로 갈까?',['버드나무','매화','비파'],0,()=>{if(has('거래 장부'))go();else panel('골목','통행 기록이 없다.')})
 case '기둥의 흠집':msg=take('키보다 높은 곳에 새겨진 자매의 초승달. 손끝이 기억한다. 톡, 톡, 토옥.');break
 case '조수종':night=!night;build();sound(440);msg=night?'물이 차오른다. 지붕 사이로 종루의 불빛이 보인다.':'돌계단에서 물이 빠져나간다.';break
 case '소리':if(level===5){msg=take('소리가 높은 쪽 손잡이를 당겨 붙잡았다.');sound(660);break}
 return rhythm()
 case '서쪽 손잡이':if(has('소리')){msg=take('두 쇠사슬이 함께 팽팽해졌다. 수문이 열린다.');sound(196)}else msg='놓으면 다시 내려온다.';break
 case '귀환선':msg=has('소리')?'소리가 반대편 쇠사슬을 붙잡고 있다. 서쪽 손잡이가 아직 내려와 있다.':'발판이 물에 잠겼다. 소리와 함께 수문을 열 방법을 찾아야 한다.';if(has('서쪽 손잡이'))return panel('042　·　두 사람','찢긴 해표의 양쪽을 포개니 배에 오르는 발판이 펼쳐진다.',[['소리의 손을 잡는다',()=>{ending=true;panel('소리야','배가 안개를 벗어난다. 내 손을 잡은 동생이 두 번 짧게, 한 번 길게 손을 두드린다.\n두 사람의 이름이 여관 명부에서 지워졌다.',[['다시 시작',()=>location.reload()]])}],['잠시 기다린다',close]]);break
 default:
 if([has('물독'),all('깨진 병','매표소'),false,night&&has('기둥의 흠집'),has('손장단')][level])return go()
 msg='길이 닫혀 있다.'
 }
 panel(id,msg)
}
function go(){level++;night=level!==3;hidden=false;build();panel(places[level],'물길을 따라 등불이 하나씩 켜진다.')}
function rhythm(pattern=''){
 if(pattern.length===3){
 if(pattern==='SSL'){notes.set('손장단','소리가 내 손을 잡았다.');panel('소리','목소리 대신 익숙한 장단이 돌아온다. 소리가 수문 쪽을 가리킨다.')}
 else panel('침묵','소리가 고개를 젓는다.')
 return}
 panel('말 없는 아이',pattern.replaceAll('S','톡  ').replaceAll('L','토옥  ')||'손바닥을 내민다.',[['짧게',()=>{sound(750,.13);rhythm(pattern+'S')}],['길게',()=>{sound(480);rhythm(pattern+'L')}],['그만',close]])
}

function objective(){
 const has=k=>notes.has(k)
 if(!level){
  if(night)return has('물독')?'윤을 피해 주방 물길로 나가자.':'달빛이 닿은 물독을 조사하자.'
  if(!has('연'))return '접수대의 연에게 당번 일을 묻자.'
  if(!tea)return '주방에서 무를 만나자.'
  if(tea===1)return '화덕 옆 찻상에서 국화차를 들자.'
  if(tea===2)return '꽃비 손님 단에게 차를 건네자.'
  if(!unlocked)return '연에게 돌아가 칠 호실의 빗장을 열자.'
  const missing=['두 찻잔','봉인병','봉인지'].filter(k=>!has(k))
  return missing.length?'칠 호실에서 더 살펴볼 것　'+missing.join(' · '):'칠 호실 문에서 증언과 기록을 대조하자.'
 }
 if(level===1)return !has('깨진 병')?'나루의 깨진 병을 살펴보자.':!has('매표소')?'매표소에서 하선 기록을 찾자.':'수레길을 따라가자.'
 if(level===2)return has('거래 장부')?'장부의 인도처와 골목패를 대조하자.':'거래 장부에서 042를 찾자.'
 if(level===3)return !has('기둥의 흠집')?'기둥에 남은 흠집을 살펴보자.':night?'불빛을 따라 종루로 가자.':'조수종을 울려 보자.'
 if(level===4)return has('손장단')?'소리와 수문으로 가자.':'기둥에서 떠올린 장단을 소리에게 들려주자.'
 return !has('소리')?'소리와 함께 수문을 살펴보자.':!has('서쪽 손잡이')?'서쪽 손잡이를 당기자.':'귀환선에서 소리의 손을 잡자.'
}
