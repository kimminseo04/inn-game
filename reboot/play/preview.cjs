const fs=require('fs')
const http=require('http')
const s=http.createServer((req,res)=>{
res.setHeader('Content-Type','text/html;charset=utf-8')
let html=fs.readFileSync('index.html','utf8')
let mode=req.url.slice(1)
if(['tea','night','chase','kitchen'].includes(mode)){
let setup={tea:"tea=2;notes.set('무','차');",night:'night=unlocked=true;grace=35;',chase:'night=unlocked=true;grace=1;',kitchen:"tea=1;notes.set('무','차');"}[mode]
let pose={tea:'P.set(5,1.55,6.5);pitch=-.18',night:'P.set(0,1.55,3)',chase:'P.set(0,1.55,1)',kitchen:'P.set(-4.38,1.55,-1.55);pitch=-.45'}[mode]
html=html.replace("\nbuild()\npanel('천등여관'",'\n'+setup+'build();'+pose+";\npanel('천등여관'")}
res.end(html)})
s.listen(8050,'127.0.0.1',()=>console.log(process.pid));setTimeout(()=>s.close(),600000)