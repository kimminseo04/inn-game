const fs=require('fs')
const http=require('http')
const s=http.createServer((req,res)=>{
res.setHeader('Content-Type','text/html;charset=utf-8')
let html=fs.readFileSync('index.html','utf8')
res.setHeader('Cache-Control','no-store')
let mode=req.url.split('?')[0].slice(1)
if(mode==='scenes'){
  return res.end('<html lang="ko"><title>천등여관 점검</title><body style="background:#191510;color:wheat;padding:8%;font:22px/2 sans-serif"><h1>천등여관</h1>장면마다 진행 상태가 초기화됩니다.'+Object.entries({'':'처음부터',kitchen:'주방',tea:'차 전달',night:'순찰',chase:'추격'}).map(([path,label])=>'<br><a style="color:wheat" href="/'+path+'">'+label+'</a>').join('')+'</body></html>')
}
if(mode && !['tea','night','chase','kitchen'].includes(mode)){
  res.statusCode=404
  return res.end('<a href="/scenes">장면 목록</a>')
}
if(['tea','night','chase','kitchen'].includes(mode)){
let setup={tea:"tea=2;notes.set('무','차');",night:'night=unlocked=true;grace=35;',chase:'night=unlocked=true;grace=1;',kitchen:"tea=1;notes.set('무','차');"}[mode]
let pose={tea:'P.set(5,1.55,6.5);pitch=-.18',night:'P.set(0,1.55,3)',chase:'P.set(0,1.55,1)',kitchen:'P.set(-4.38,1.55,-1.55);pitch=-.45'}[mode]
if(!html.includes("\nbuild()\npanel('천등여관'")){
  res.statusCode=500
  return res.end('장면 초기화 실패 · index.html의 시작 코드를 확인하세요.')
}
html=html.replace("\nbuild()\npanel('천등여관'",'\n'+setup+'build();'+pose+";\npanel('천등여관'")}
res.end(html)})
s.on('error',err=>{console.error(err.code==='EADDRINUSE'?'8050 포트 사용 중 · 기존 미리보기 서버를 확인하세요.':err.message);process.exit(1)})
s.listen(8050,'127.0.0.1',()=>console.log(process.pid,'http://127.0.0.1:8050/scenes · 10분 후 종료'));setTimeout(()=>s.close(),600000)