const fs=require('node:fs'),source=fs.readFileSync('index.html','utf8').split('<script type=module>')[1]
const round={},places=[];let level=0,night=false
const P={set(x,y,z){Object.assign(this,{x,y,z})}},dist=(x,z)=>Math.hypot(P.x-x,P.z-z)
class Dummy{constructor(){this.position={set(){}};this.rotation={}} add(){}}
const T=new Proxy({},{get:()=>Dummy}),scene=new Dummy()
let world,targets,solid,guard,gate,water,moon,alarm,chase,dir,near,yaw,pitch,sky,amb,unlocked

let objects=[]
function mesh(x,y,z,w,h,d,c,g){
 let o={x,y,z,w,h,d,c,cyl:!!g,rotation:{x:0,y:0,z:0}}
 objects.push(o);return o
}
function finishRoom(){} function light(){} function sign(){} function npc(){}
function code(a,b){return source.slice(source.indexOf('function '+a+'('),source.indexOf(b,source.indexOf('function '+a+'(')))}

eval(source.slice(source.indexOf('const wood='),source.indexOf('function light('))+code('prop','let guard')+code('dressInn','function build')+code('build','function blocked')+"\nunlocked=false;build()")
fs.writeFileSync('room.json',JSON.stringify(objects))
