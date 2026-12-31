// 게임과 같은 식(world.hlsl, screen.hlsl)으로 배경을 그려 본다. NODE_PATH=$(npm root -g) node preview.mjs <출력.jpg> <장소>:x,y,z,yaw,pitch[:인물,x,z,방향,때 ...] ...
// 인물은 env CAST(merge_cast.py가 합친 glb 폴더)와 POSES(motion-runner가 낸 자세 폴더)가 있어야 그린다
import fs from 'fs';import http from 'http';import path from 'path';import {createRequire} from 'module'
const here=path.dirname(new URL(import.meta.url).pathname),root=path.join(here,'../../..'),{chromium}=createRequire(import.meta.url)(process.env.NODE_PATH+'/playwright')
const [,,out,...shots]=process.argv,cols=shots.length>1?2:1,W=+process.env.W||(cols>1?960:1600),H=Math.round(W*9/16),read=f=>fs.readFileSync(path.join(here,f),'utf8')
const defs=`precision highp float;
#define float2 vec2
#define float3 vec3
#define float4 vec4
#define lerp mix
#define saturate(x) clamp(x,0.0,1.0)
#define frac fract
#define ddx dFdx
#define ddy dFdy
#define atan2 atan
#define AROUND(u,l) textureLod(tAround,vec2((u).x,1.0-(u).y),l).rgb
`
const html=`<body style="margin:0;background:#000"><script type="importmap">{"imports":{"three":"/reboot/play-web/vendor/three/build/three.module.js"}}</script><script type="module">
import * as T from 'three';import {GLTFLoader} from '/reboot/play-web/vendor/three/examples/jsm/loaders/GLTFLoader.js'
const W=${W},H=${H},shots=${JSON.stringify(shots)},R='/RawAssets/world/';const r=new T.WebGLRenderer({antialias:false,preserveDrawingBuffer:true});r.setSize(W*${cols},H*Math.ceil(shots.length/${cols}));r.outputColorSpace=T.LinearSRGBColorSpace;document.body.append(r.domElement)
const info=await (await fetch(R+'world.json')).json(),L=new GLTFLoader(),TL=new T.TextureLoader(),keep={}
const tex=(u,srgb,wrap=true)=>keep[u]??=TL.loadAsync(u).then(t=>{t.flipY=false;t.colorSpace=srgb?T.SRGBColorSpace:T.NoColorSpace;if(wrap)t.wrapS=t.wrapT=T.RepeatWrapping;t.anisotropy=8;return t})
const env=(u)=>keep[u]??=TL.loadAsync(u).then(t=>{t.colorSpace=T.NoColorSpace;t.wrapS=T.RepeatWrapping;return t})
const white=new T.DataTexture(new Uint8Array([255,255,255,255]),1,1);white.needsUpdate=true;const flat=new T.DataTexture(new Uint8Array([128,128,255,255]),1,1);flat.needsUpdate=true
const defs=${JSON.stringify(defs)},world=${JSON.stringify(read('world.hlsl'))},water=${JSON.stringify(read('water.hlsl'))},skin=${JSON.stringify(read('skin.hlsl'))},wound=${JSON.stringify(read('wound.hlsl'))},hurts=${JSON.stringify(JSON.parse(read('../wounds.json')))},HURT=${+process.env.HURT||0},screen=${JSON.stringify(read('screen.hlsl'))}
const vs='varying vec2 q0,q1,q2;varying vec3 vN,vP;uniform vec3 Eye;attribute vec2 uv2;void main(){q0=uv;q1=uv1;q2=uv2;vN=normal;vec4 w=modelMatrix*vec4(position,1.);vP=w.xyz-Eye;gl_Position=projectionMatrix*viewMatrix*w;}'
const head='#define USE_UV1\\n'
const target=new T.WebGLRenderTarget(W,H,{type:T.HalfFloatType,samples:4,depthTexture:new T.DepthTexture(W,H,T.FloatType)}),quad=new T.Mesh(new T.PlaneGeometry(2,2)),qs=new T.Scene();quad.frustumCulled=false;qs.add(quad)
let i=0
for(const s of shots){const [name,c,...folk]=s.split(':'),[x,y,z,yaw,pitch]=c.split(',').map(Number),base=name.split('_')[0],P=info.places[name],inn=base==='inn',night=!name.endsWith('day')
 const scene=new T.Scene(),cam=new T.PerspectiveCamera(68,W/H,.05,900);cam.position.set(x,y,z);cam.rotation.set(pitch,yaw,0,'YXZ')
 const around=await env(R+name+'_around.jpg'),light=await tex(R+name+'_light.jpg',false,false);light.generateMipmaps=false;light.minFilter=T.LinearFilter
 const add=async(file,lm,at=[0,0,0])=>{const g=await L.loadAsync(R+file+'.glb');g.scene.traverse(o=>{if(!o.isMesh)return;o.frustumCulled=false})
  for(const o of [...(g.scene.children[0].isMesh?[g.scene.children[0]]:g.scene.children[0].children)]){const n=o.material.name,m=info.materials[n],gl=m.glow?P.glow[n]:[0,0,0];await Promise.all([m.tex&&tex(R+'tex/'+m.tex+'_a.jpg',true),m.tex&&tex(R+'tex/'+m.tex+'_n.jpg',false)])
   const lit=!['lamp','ember','houselit','moon'].includes(n)
   o.material=new T.ShaderMaterial({uniforms:{Eye:{value:cam.position},tA:{value:m.tex?await tex(R+'tex/'+m.tex+'_a.jpg',true):white},tT:{value:m.tex?await tex(R+'tex/'+m.tex+'_n.jpg',false):flat},tS:{value:lm},tAround:{value:around},Color:{value:new T.Vector4(...m.color.map((v,i)=>v*(P.paint?.[n]?.[i]??1)),1)},Glow:{value:new T.Vector4(...gl,1)},Yun:{value:new T.Vector4(0,-99,0,0)},YunLight:{value:new T.Vector4()},K:{value:new T.Vector4(lit?P.light:0,lit?P.around:0,m.rough,m.metal)},Room:{value:inn?new T.Vector4(8,2.05,8.85,0):new T.Vector4(0,0,0,24)},Mean:{value:new T.Vector4(P.mean,.9,0,0)}},
    vertexShader:head+'attribute vec2 uv1;'+vs,fragmentShader:head+defs+'varying vec2 q0,q1,q2;varying vec3 vN,vP;uniform sampler2D tA,tT,tS,tAround;uniform vec4 Color,Glow,Yun,YunLight,K,Room,Mean;uniform vec3 Eye;void main(){vec3 A=texture2D(tA,q0).rgb,T=texture2D(tT,q0).rgb,S=texture2D(tS,q1).rgb;vec2 G=q2,Q=q0;vec3 P=vP,N=vN;\\n'+world+'gl_FragColor=vec4(result,1.);}'});}
  g.scene.position.set(...at);scene.add(g.scene)}
 await add(base,light);if(name==='inn_day')await add('door',await tex(R+'door_light.jpg',false,false));if(name==='p5')await add('gate',await tex(R+'gate_light.jpg',false,false),[0,1.3,-7.6])
 const near=(x,y,z)=>{const F=(a,v)=>{const f=Math.min(Math.max((v-a[0])/(a[1]-a[0]),0),a.length-1.0001),i=Math.floor(f);return[i,f-i]},[ix,tx]=F(P.xs,x),[iy,ty]=F(P.ys,y),[iz,tz]=F(P.zs,z),out=[...Array(6)].map(()=>[0,0,0]);for(let k=0;k<8;k++){const dx=k&1,dy=k>>1&1,dz=k>>2,w=(dx?tx:1-tx)*(dy?ty:1-ty)*(dz?tz:1-tz),o=(((iz+dz)*P.ys.length+iy+dy)*P.xs.length+ix+dx)*18;for(let q=0;q<18;q++)out[q/3|0][q%3]+=P.probes[o+q]*w}return out}
 for(const q of folk){const [who,fx,fz,rot,at]=q.split(','),g=await L.loadAsync('/cast/'+who+'.glb'),seq=await (await fetch('/poses/'+who+'.json')).json(),f=seq[Math.min(seq.length-1,+at*20|0)],b={},side=near(+fx,1.2,+fz);g.scene.traverse(o=>{b[o.name]=o;b[o.name.replace(/([LR])$/,'.$1')]=o;o.frustumCulled=false
   if(!o.isSkinnedMesh)return;const u={Eye:{value:cam.position},tAround:{value:around},K:{value:new T.Vector4(P.around,P.mean,night?.25:.5,0)},Shine:{value:new T.Vector4()}},hw=hurts[who];if(hw){u.W0={value:new T.Vector4(...hw.center,hw.kind)};u.W1={value:new T.Vector4(...hw.radius,HURT)};hw.seg.forEach((s,i)=>u['S'+i]={value:new T.Vector4(...s)})}side.forEach((v,i)=>u['C'+i]={value:new T.Vector4(...v,1)})
   o.material=new T.ShaderMaterial({uniforms:u,vertexShader:'#include <skinning_pars_vertex>\\nattribute vec2 uv1,uv2,uv3;varying vec2 a,b,c,d;varying vec3 vN,vP,vQ;uniform vec3 Eye;void main(){vQ=position;a=uv;b=uv1;c=uv2;d=uv3;vec3 objectNormal=normal;\\n#include <skinbase_vertex>\\n#include <skinnormal_vertex>\\nvec3 transformed=position;\\n#include <skinning_vertex>\\nvN=mat3(modelMatrix)*objectNormal;vec4 w=modelMatrix*vec4(transformed,1.);vP=w.xyz-Eye;gl_Position=projectionMatrix*viewMatrix*w;}',fragmentShader:defs+'varying vec2 a,b,c,d;varying vec3 vN,vP,vQ;uniform vec3 Eye;uniform sampler2D tAround;uniform vec4 C0,C1,C2,C3,C4,C5,K,Shine,W0,W1,S0,S1,S2,S3,S4,S5,S6,S7;void main(){vec3 B=vec3(a,b.x),P=vP,N=vN,Q=vQ;float M=b.y,R=c.x,F0=d.x,Flag=c.y>.32?1.:0.;\\n'+(hw?'{'+wound+'B=hurt;}':'')+skin+'gl_FragColor=vec4(result,1.);}'})})
  const h=b.Pelvis.position.y;b.Pelvis.position.set(...f.hip.map(v=>v*h));for(const k in f.q)b[k].quaternion.fromArray(f.q[k]);g.scene.position.set(+fx,0,+fz);g.scene.rotation.y=+rot;scene.add(g.scene)}
 const pond=(w,d,X,Y,Z,deep,k)=>{const m=new T.Mesh(new T.PlaneGeometry(w,d).rotateX(-Math.PI/2),new T.ShaderMaterial({uniforms:{Eye:{value:cam.position},tAround:{value:around},Time:{value:3},Deep:{value:new T.Vector4(...deep,1)},K:{value:new T.Vector4(P.around*(inn&&night?.5:1),k,inn?9:40,0)}},vertexShader:'varying vec3 vP;uniform vec3 Eye;void main(){vec4 w=modelMatrix*vec4(position,1.);vP=w.xyz-Eye;gl_Position=projectionMatrix*viewMatrix*w;}',fragmentShader:defs+'varying vec3 vP;uniform vec3 Eye;uniform sampler2D tAround;uniform float Time;uniform vec4 Deep,K;void main(){vec3 P=vP;\\n'+water+'gl_FragColor=vec4(result,1.);}'}));m.position.set(X,Y,Z);scene.add(m)}
 if(inn)pond(2.3,2.75,-6.2,.31,1,night?[.006,.012,.012]:[.03,.05,.048],.03);else pond(320,320,0,name==='p3_night'?.17:-.24,0,night?[.0015,.0035,.0045]:[.035,.055,.056],.035)
 {const sky=await env(R+(night?'sky_night':'sky_day')+'.jpg');scene.add(new T.Mesh(new T.SphereGeometry(800,48,24),new T.ShaderMaterial({side:T.DoubleSide,uniforms:{t:{value:sky},k:{value:P.sky??(night?.8:1.6)}},vertexShader:'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*viewMatrix*vec4(position+cameraPosition,1.);}',fragmentShader:'varying vec3 d;uniform sampler2D t;uniform float k;void main(){vec3 n=normalize(d);gl_FragColor=vec4(pow(textureLod(t,vec2(.5+atan(-n.z,-n.x)*.1591549,.5+asin(n.y)*.3183099),0.).rgb,vec3(2.2))*k,1.);}'})))}
 r.setRenderTarget(target);r.setViewport(0,0,W,H);r.render(scene,cam);r.setRenderTarget(null)
 quad.material=new T.ShaderMaterial({uniforms:{t:{value:target.texture},d:{value:target.depthTexture},Exposure:{value:P.mood[0]*${+process.env.EX||1}},Fog:{value:new T.Vector4(...P.mood[1],P.mood[2])},FogDensity:{value:P.mood[3]},Px:{value:new T.Vector4(W,H,0,0)}},vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:defs+'varying vec2 u;uniform sampler2D t,d;uniform float Exposure,FogDensity;uniform vec4 Fog,Px;void main(){vec3 C=texture2D(t,u).rgb;float D=texture2D(d,u).r,z=2.*.05*900./(900.05-(D*2.-1.)*899.95);vec2 U=u;float Alarm=0.,Hide=0.;\\n'+screen+'gl_FragColor=vec4(result,1.);}'})
 r.setViewport((i%${cols})*W,(Math.ceil(shots.length/${cols})-1-Math.floor(i/${cols}))*H,W,H);r.autoClear=false;r.render(qs,cam);r.autoClear=true;i++}
window.done=1</script>`
const srv=http.createServer((q,s)=>{const f=decodeURI(q.url);if(f==='/'){s.setHeader('content-type','text/html');return s.end(html)}const p=f.startsWith('/cast/')?path.join(process.env.CAST||'',f.slice(6)):f.startsWith('/poses/')?path.join(process.env.POSES||'',f.slice(7)):path.join(root,f);if(!fs.existsSync(p)){console.log('없음',f);s.statusCode=404;return s.end()}s.setHeader('content-type',p.endsWith('.js')?'text/javascript':'application/octet-stream');fs.createReadStream(p).pipe(s)}).listen(0)
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']}),p=await b.newPage({viewport:{width:W*cols,height:H*Math.ceil(shots.length/cols)}});p.on('pageerror',e=>console.log(e.message));p.on('console',m=>m.type()==='error'&&console.log(m.text().slice(0,900)))
await p.goto('http://localhost:'+srv.address().port);await p.waitForFunction(()=>window.done,null,{timeout:560000});await p.screenshot({path:out,quality:90,type:'jpeg'});await b.close();srv.close()
