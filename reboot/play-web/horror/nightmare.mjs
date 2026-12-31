// Dedicated hard-night 3D masks constructed from the original cast's Head-weighted mask.
import * as T from 'three';
export const profiles={
 Yeon:{base:'f9eacd',name:'Pale porcelain / split cheek',skin:0xb3aba0,shadow:0x302829,wet:0x3e080c,edge:0xb8aaa0,iris:0xb59e80,seed:1.7,eyeY:.10,eyeL:[.29,.13],eyeR:[.42,.27],mouth:[.42,.20,-.57],wound:[.48,-.16],warp:.10,teeth:5,pose:[.15,.18,.075],shards:[[[.73,.55],[.95,.44],[.91,.13],[.69,.29]],[[.64,-.10],[.92,-.18],[.68,-.51],[.51,-.34]],[[.66,-.49],[.77,-.63],[.51,-.74],[.53,-.55]]]},
 Dan:{base:'f8d8cd',name:'Ash petals / black tears',skin:0x857674,shadow:0x251821,wet:0x3d0b15,edge:0x8c6959,iris:0x978366,seed:3.4,eyeY:.12,eyeL:[.39,.27],eyeR:[.29,.16],mouth:[.32,.16,-.61],wound:[-.47,-.12],warp:.14,teeth:4,pose:[.22,.135,.075],shards:[[[-.72,.47],[-1.02,.76],[-1.15,.40],[-.89,.17]],[[-.79,.27],[-1.13,.44],[-1.10,.05],[-.87,-.09]],[[-.84,-.06],[-1.10,.13],[-1.01,-.28],[-.71,-.40]],[[-.65,-.36],[-.95,-.32],[-.78,-.65],[-.49,-.60]]]},
 Mu:{base:'9d2d20',name:'Charred oni / crooked fangs',skin:0x6b3530,shadow:0x1b1918,wet:0x4a0e0c,edge:0xb0a08b,iris:0xaa7c47,seed:5.2,eyeY:.14,eyeL:[.36,.18],eyeR:[.40,.19],mouth:[.66,.23,-.48],wound:[.23,-.43],warp:.18,teeth:7,pose:[.105,.11,.055],shards:[[[.63,.68],[.95,.56],[.84,.30],[.62,.39]],[[.68,-.10],[.95,-.15],[.87,-.48],[.61,-.39]],[[-.72,-.15],[-.94,-.43],[-.69,-.65],[-.52,-.37]]]},
 Yun:{base:'102632g',name:'Fractured sentinel / deep jaw',skin:0x3e4947,shadow:0x10191a,wet:0x53090d,edge:0x927c61,iris:0xca9870,seed:7.1,eyeY:.16,eyeL:[.38,.16],eyeR:[.37,.12],mouth:[.48,.31,-.49],wound:[-.36,.43],warp:.19,teeth:8,pose:[.13,.12,.15],shards:[[[-.46,.94],[-.18,.99],[-.22,.63],[-.58,.47]],[[-.62,.45],[-.87,.30],[-.70,.05],[-.50,.23]],[[.62,-.21],[.91,-.24],[.72,-.63],[.53,-.49]],[[-.56,-.42],[-.76,-.67],[-.40,-.80],[-.36,-.55]]]},
 Guest:{base:'f6e7cc',name:'Hollow visitor / elongated mouth',skin:0xb4b7b2,shadow:0x292c2f,wet:0x390a10,edge:0xb19c81,iris:0xa49580,seed:9.3,eyeY:.10,eyeL:[.36,.24],eyeR:[.34,.28],mouth:[.28,.39,-.43],wound:[-.35,-.23],warp:.15,teeth:2,pose:[.20,.16,.09],shards:[[[-.68,.63],[-.92,.49],[-.75,.20],[-.52,.35]],[[-.72,-.21],[-.94,-.29],[-.65,-.59],[-.45,-.45]],[[.41,-.64],[.65,-.74],[.39,-.88],[.20,-.73]]]}
};
export const activeNightmare=(key,night,mode)=>Object.hasOwn(profiles,key)&&night&&mode==='hard';
const saved=new WeakMap();
const F=n=>Number(n).toFixed(6),V=a=>'vec'+a.length+'('+a.map(F).join(',')+')';
const RGB=h=>new T.Color(h).toArray();
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
const smooth=(a,b,x)=>{const t=clamp((x-a)/(b-a),0,1);return t*t*(3-2*t)};
const ellipse=(x,y,cx,cy,rx,ry)=>Math.hypot((x-cx)/rx,(y-cy)/ry);
function maskShader(p){
 const l=p.eyeL,r=p.eyeR,m=p.mouth;
 return `
 varying vec3 vNightFace;
 float nh(vec2 p){return fract(sin(dot(p,vec2(123.34,456.21)))*43758.5453);}
 float nn(vec2 p){vec2 i=floor(p),f=fract(p),u=f*f*(3.0-2.0*f);return mix(mix(nh(i),nh(i+vec2(1.,0.)),u.x),mix(nh(i+vec2(0.,1.)),nh(i+vec2(1.,1.)),u.x),u.y);}
 float nc(vec2 p){vec2 i=floor(p),f=fract(p);float a=99.,b=99.;for(int y=-1;y<=1;y++){for(int x=-1;x<=1;x++){vec2 g=vec2(float(x),float(y));vec2 q=g+vec2(nh(i+g),nh(i+g+19.31))-f;float d=dot(q,q);if(d<a){b=a;a=d;}else if(d<b)b=d;}}return sqrt(b)-sqrt(a);}
 float el(vec2 q,vec2 c,vec2 r){return length((q-c)/r);}
 vec3 nightmareColor(vec3 incoming){
  vec2 q=vNightFace.xy;float n1=nn(q*4.0+${F(p.seed)}),n2=nn(q*19.0+${F(p.seed)}),n3=nn(q*145.0+${F(p.seed)});
  vec3 skin=${V(RGB(p.skin))},shadow=${V(RGB(p.shadow))},wet=${V(RGB(p.wet))},ivory=${V(RGB(p.edge))};
  float mottled=smoothstep(.21,.77,n1)*.67+.27*n2;
  vec3 c=mix(skin,shadow,mottled*.70);
  c*=.75+.40*n3;
  float rim=smoothstep(.69,1.13,abs(q.x))*.56+smoothstep(.68,1.02,abs(q.y))*.19;
  c=mix(c,shadow,min(.7,rim));
  vec2 wr=q+vec2(nn(q*6.0)-.5,nn(q*6.0+11.)-.5)*.12;
  float crack=1.-smoothstep(.017,.075,nc(wr*6.5+${F(p.seed)}));float chip=1.-smoothstep(.012,.029,nc(wr*14.0+${F(p.seed)}));
  c=mix(c,shadow,crack*(.22+.50*n1)*smoothstep(.16,.60,n1));
  c=mix(c,ivory,chip*.11*n3);
  float eL=el(q+vec2(0.,q.x*.08),vec2(-.43,${F(p.eyeY)}),${V(l)});
  float eR=el(q+vec2(0.,-q.x*.11),vec2(.43,${F(p.eyeY-.025)}),${V(r)});
  float e=min(eL,eR)+.15*(n2-.5);
  float eyeBed=1.-smoothstep(.75,1.65,e),eyeHole=1.-smoothstep(.80,1.03,e);
  c=mix(c,wet,eyeBed*.48);c=mix(c,shadow,eyeBed*.8);
  c=mix(c,vec3(.0025,.0015,.0014)*(1.+.6*n3),eyeHole);
  float pupilL=1.-smoothstep(.25,.80,el(q,vec2(-.43,${F(p.eyeY+.015)}),vec2(.036,.060)));
  float pupilR=1.-smoothstep(.24,.80,el(q,vec2(.46,${F(p.eyeY-.042)}),vec2(.024,.040)));
  c=mix(c,${V(RGB(p.iris))},max(pupilL*.44,pupilR*.21)*eyeHole);
  float sx=${F(p.wound[0])},sy=${F(p.wound[1])};
  float bleed=el(q+vec2(.07*sin(q.y*15.+${F(p.seed)}),0.),vec2(sx,sy),vec2(.32,.51));
  float smear=(1.-smoothstep(.24,1.12,bleed+n1*.21))*smoothstep(.25,.65,n2);
  float line=1.-smoothstep(.014,.054,abs(q.x-sx-.055*sin(q.y*19.+${F(p.seed)})));
  line*=smoothstep(-.91,-.82,q.y)*(1.-smoothstep(sy+.15,sy+.26,q.y));
  c=mix(c,wet,clamp(smear*.92+line*.83,0.,.98));
  // Thin weathered face paint and the aged broken perimeter preserve visual identity.
  float edgeLine=(1.-smoothstep(.015,.048,abs(length(vec2(q.x*.92,q.y*.90))-.88)))*smoothstep(.23,.70,n1);
  c=mix(c,ivory,edgeLine*.19);
  float accent=(1.-smoothstep(.016,.085,abs(q.y+.11+.20*abs(q.x)+.085*sin(q.x*9.+${F(p.seed)}))))*smoothstep(.30,.72,abs(q.x))*(1.-smoothstep(.70,.94,abs(q.x)));
  c=mix(c,wet,accent*.73*smoothstep(.22,.68,n2));
  float mouth=el(vec2(q.x,q.y+.065*sin(q.x*8.+${F(p.seed)})),vec2(0.,${F(m[2])}),vec2(${F(m[0])},${F(m[1])}));
  float mouthBed=1.-smoothstep(.82,1.40,mouth+.11*(n2-.5));
  float mouthHole=1.-smoothstep(.81,1.04,mouth+.12*(n2-.5));
  c=mix(c,wet,mouthBed*.83);c=mix(c,vec3(.0030,.0011,.0010),mouthHole);
  c=mix(c,shadow,crack*.16*(1.-eyeHole)*(1.-mouthHole));
  return c;
 }`;
}
function createShell(base,prof,head){
 const geo=base.geometry.clone(),pos=geo.attributes.position,norm=geo.attributes.normal;
 base.geometry.computeBoundingBox();
 const bb=base.geometry.boundingBox,c=bb.getCenter(new T.Vector3()),s=bb.getSize(new T.Vector3()).multiplyScalar(.5);
 const local=new Float32Array(pos.count*3),source=[];
 for(let i=0;i<pos.count;i++){
  const x=(pos.getX(i)-c.x)/s.x,y=(pos.getY(i)-c.y)/s.y,z=(pos.getZ(i)-c.z)/s.z;
  local.set([x,y,z],3*i);
  const e=Math.min(ellipse(x,y,-.43,prof.eyeY,...prof.eyeL),ellipse(x,y,.43,prof.eyeY-.025,...prof.eyeR));
  const mm=ellipse(x,y+.065*Math.sin(x*8+prof.seed),0,prof.mouth[2],prof.mouth[0],prof.mouth[1]);
  const gate=smooth(-.7,-.05,z);
  const rough=(Math.sin(x*43+y*71+prof.seed)*Math.sin(y*49-x*31))*.0011;
  const socket=-(1-smooth(.40,1.22,e))*.012,hollow=-(1-smooth(.34,1.14,mm))*.011;
  const ridged=(Math.sin((x+y*.9)*19+prof.seed)*.0018+Math.sin(y*29-x*9)*.0014)*smooth(.25,.82,Math.abs(x));
  const px=pos.getX(i),py=pos.getY(i),pz=pos.getZ(i),d=(rough+socket+hollow+ridged)*gate;
  pos.setXYZ(i,px+norm.getX(i)*d,py+norm.getY(i)*d-prof.warp*.008*smooth(.15,.8,-y)*smooth(.12,.85,x),pz+norm.getZ(i)*d);
  source.push([pos.getX(i),pos.getY(i),pos.getZ(i)]);
 }
 pos.needsUpdate=true;geo.setAttribute('innFace',new T.BufferAttribute(local,3));
 // Rigid Head attachment in the actual bind space, separate from every original skinned mesh.
 const j=base.skeleton.bones.indexOf(head),xf=new T.Matrix4().multiplyMatrices(base.skeleton.boneInverses[j],base.bindMatrix);
 geo.deleteAttribute('skinIndex');geo.deleteAttribute('skinWeight');geo.computeVertexNormals();geo.applyMatrix4(xf);geo.computeBoundingBox();geo.computeBoundingSphere();
 const mat=new T.MeshStandardMaterial({color:0xffffff,roughness:.86,metalness:0});
 mat.name='nightmare-sculpted-mask';
 const glsl=maskShader(prof);
 mat.onBeforeCompile=sh=>{
   sh.vertexShader=sh.vertexShader.replace('#include <common>','#include <common>\nattribute vec3 innFace; varying vec3 vNightFace;').replace('#include <begin_vertex>','#include <begin_vertex>\nvNightFace=innFace;');
   sh.fragmentShader=sh.fragmentShader.replace('#include <common>','#include <common>\n'+glsl).replace('#include <color_fragment>','#include <color_fragment>\ndiffuseColor.rgb=nightmareColor(diffuseColor.rgb);');
 };
 mat.customProgramCacheKey=()=> 'inn-nightmare-mask-v3-'+prof.base;
 const shell=new T.Mesh(geo,mat);shell.name='NightmareMaskShell';shell.castShadow=true;shell.userData.nightmarePart=true;
 const group=new T.Group();group.name='NightmareForm';group.userData.nightmarePart=true;group.userData.headToModel=xf.clone().invert().toArray();group.add(shell);
 // Surface-projected rigid sculpted fragments; frontmost close vertex avoids the back of the mask.
 function surface(x,y,offset=0){
   const xx=c.x+x*s.x,yy=c.y+y*s.y;let d=Infinity,zz=-Infinity;
   for(const p of source){
    const dx=p[0]-xx,dy=p[1]-yy,dd=dx*dx+dy*dy;
    if(dd<d-.000004||(dd<d+.000004&&p[2]>zz)){d=Math.min(d,dd);zz=p[2]}
   }
   return new T.Vector3(xx,yy,zz+offset).applyMatrix4(xf);
 }
 const shade=new T.Color(prof.shadow),edge=new T.Color(prof.edge),wet=new T.Color(prof.wet);
 const shardMaterial=new T.MeshStandardMaterial({vertexColors:true,roughness:.80,metalness:0,side:T.DoubleSide});
 const shardPos=[],shardColor=[];
 function poly(points,depth,col,bevel){
   const center=[points.reduce((a,p)=>a+p[0],0)/points.length,points.reduce((a,p)=>a+p[1],0)/points.length];
   const corners=points.map(p=>surface(...p,.0015)),inner=surface(...center,depth),lower=points.map(p=>surface(...p,-.0002));
   const colorCorner=col.clone().lerp(shade,.30),colorCenter=col.clone().lerp(edge,bevel);
   const tri=(a,b,c,ca,cb,cc)=>{shardPos.push(...a.toArray(),...b.toArray(),...c.toArray());shardColor.push(...ca.toArray(),...cb.toArray(),...cc.toArray())};
   for(let i=0;i<corners.length;i++){
    const j=(i+1)%corners.length;
    tri(corners[i],corners[j],inner,colorCorner,colorCorner,colorCenter);
    tri(lower[i],lower[j],corners[j],shade,shade,colorCorner);tri(lower[i],corners[j],corners[i],shade,colorCorner,colorCorner);
   }
 }
 // Deliberate raised plates/scorched petals, not damaged skin weights or disconnected pieces.
 for(let i=0;i<prof.shards.length;i++){
  const pp=prof.shards[i],cx=pp.reduce((a,p)=>a+p[0],0)/pp.length,cy=pp.reduce((a,p)=>a+p[1],0)/pp.length;
  const shape=pp.map(([x,y])=>[cx+(x-cx)*.80,cy+(y-cy)*.85]);
  poly(shape,.0032+(i%3)*.0014,new T.Color(prof.skin).lerp(wet,.56),.09);
 }
 const [mw,mh,my]=prof.mouth;
 for(let i=0;i<prof.teeth;i++){
  const u=(i+.5)/prof.teeth*2-1,xx=u*mw*.82;
  const w=mw/prof.teeth*(.43+.13*Math.sin(i*2.7+prof.seed)),top=my+.65*mh*Math.sqrt(1-u*u);
  const tip=top-mh*(.26+.45*(.5+.5*Math.cos(i*1.9+prof.seed)));
  poly([[xx-w,top],[xx+w*.83,top+.012],[xx+w*.57,tip+.027],[xx+w*.16,tip],[xx-w*.35,tip+.013],[xx-w*.67,tip+.035]],.0030+(i%2)*.0015,edge.clone().lerp(shade,.28+(i%3)*.08),.17);
 }
 if(prof.teeth>=7)for(let i=0;i<3;i++){const xx=(i-1)*mw*.45,y=my-mh*.67;poly([[xx-.045,y],[xx+.049,y],[xx+.03,y+mh*.38],[xx-.01,y+mh*.47]],.0038,edge.clone().lerp(wet,.29),.15)}
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(shardPos,3));g.setAttribute('color',new T.Float32BufferAttribute(shardColor,3));g.computeVertexNormals();g.computeBoundingSphere();
 const fragments=new T.Mesh(g,shardMaterial);fragments.name='NightmareSculptedFractures';fragments.castShadow=true;fragments.userData.nightmarePart=true;group.add(fragments);
 head.add(group);return group;
}
function buildForm(actor,key){
 const p=profiles[key];let base;const originals=[];
 actor.traverse(o=>{if(!o.isSkinnedMesh||!o.name.includes(key+'_Mask'))return;
  const mat=Array.isArray(o.material)?o.material[0]:o.material;
  if(mat?.name===p.base)base=o;
  // Hide all original mask paint only during the dedicated hard form; hair, horns and wardrobe stay.
  originals.push({o,visible:o.visible});
 });
 if(!base||!base.skeleton)return null;
 const head=base.skeleton.bones.find(b=>b.name==='Head');if(!head)return null;
 const newMask=createShell(base,p,head);newMask.visible=false;
 const e={key,newMask,originals,bones:{neck:actor.getObjectByName('Neck'),chest:actor.getObjectByName('Chest'),head},pose:new Map(),gaze:0,lastClock:null,active:false};
 saved.set(actor,e);return e;
}
function restorePose(e){
 for(const [bone,p] of e.pose)if(Math.abs(bone.quaternion.dot(p.result))>.999999)bone.quaternion.copy(p.start);
 e.pose.clear();
}
export function syncNightmare(actor,key,on){
 if(!profiles[key]||!actor?.getObjectByName('Head'))return false;
 let e=saved.get(actor);if(!e&&on)e=buildForm(actor,key);
 if(!e)return false;
 e.active=!!on;e.newMask.visible=e.active;
 for(const {o,visible} of e.originals)o.visible=e.active?false:visible;
 if(!e.active){restorePose(e);e.gaze=0;e.lastClock=null}
 return e.active;
}
function offset(e,bone,x,y,z){
 if(!bone)return;
 const last=e.pose.get(bone);if(last&&Math.abs(bone.quaternion.dot(last.result))>.999999)bone.quaternion.copy(last.start);
 const start=bone.quaternion.clone();
 bone.quaternion.multiply(new T.Quaternion().setFromEuler(new T.Euler(x,y,z,'XYZ')));
 e.pose.set(bone,{start,result:bone.quaternion.clone()});
}
export function poseNightmare(actor,key,clock,angle,pursuit){
 const e=saved.get(actor);if(!e?.active)return;
 const p=profiles[key],dt=e.lastClock===null?1/60:clamp(clock-e.lastClock,0,.05);e.lastClock=clock;
 e.gaze+=(clamp(angle,-.50,.50)-e.gaze)*(1-Math.exp(-dt*(key==='Yun'?7:1.8)));
 // Uneasy pauses and brief non-synchronous head twitches: no screen flash.
 const wave=Math.sin(clock*.89+p.seed),tick=Math.pow(Math.max(0,Math.sin(clock*1.32+p.seed*2)),18);
 const [roll,nod,twitch]=p.pose;
 offset(e,e.bones.neck,(pursuit?.10:nod*.25)*wave,e.gaze*.38,roll*.32*wave);
 offset(e,e.bones.head,(pursuit?-.18:-nod*.49)+nod*.31*wave,e.gaze*.62+twitch*tick,roll*(.46+.54*Math.sin(clock*.61+p.seed))+.055*tick);
 if(key==='Yun')offset(e,e.bones.chest,pursuit?.105+.04*Math.sin(clock*6.2):.025,0,pursuit?.024*Math.sin(clock*4.9):0);
}
export function nightmareInfo(actor){
 const e=saved.get(actor);return e?{active:e.active,originals:e.originals.length,meshParts:e.newMask.children.length,triangles:e.newMask.children.reduce((n,m)=>n+(m.geometry.index?.count||m.geometry.attributes.position.count)/3,0)}:null;
}

// Hard-night costume distress, in rest coordinates; no alterations to skinning or silhouettes.
const bodyProfiles={
 Yeon:{adorn:['fcdfb9c','b83931c','d8a858m'],cloth:['892633c','302032c','203634c','dbc7a2c','f5dfb4c'],skin:'f5e3ces',color:0x231419,stain:0x3a080b},
 Dan:{adorn:['ffc6adc','ed9a9fc','ed8986g'],cloth:['91607bc','532442c','4d283fc','c98985c','edbfb5c'],skin:'edd0d4s',color:0x24191f,stain:0x3c0810},
 Mu:{adorn:['f5dfb4c'],cloth:['423433c','21202ac','d08539c','dbc7a2c'],skin:'af4934s',color:0x171617,stain:0x3c0e0d},
 Yun:{adorn:['925127m','d8a858m'],cloth:['163343c','131c2bc','478e8dg','c17332c'],skin:'577481s',color:0x101b1b,stain:0x310709},
 Guest:{adorn:['b83931c','59bdb4g'],cloth:['26465ac','1e2333c','b23a26c','dbc7a2c','56362bc'],skin:'f2bd9as',color:0x1e252b,stain:0x380a10}
};
const bodyState=new WeakMap();
export function applyNightmareBody(material,key,meshName,on){
 const p=bodyProfiles[key];if(!p||!material)return false;
 const adorn=meshName.includes(key+'_Portrait')&&p.adorn.includes(material.name),wardrobe=meshName.includes(key+'_Wardrobe');
 const isSkin=wardrobe&&material.name===p.skin;if(!adorn&&!isSkin&&!(wardrobe&&p.cloth.includes(material.name)))return false;
 let b=bodyState.get(material);
 if(!b){
  const uniform={value:on?1:0},hook=material.onBeforeCompile,oldKey=material.customProgramCacheKey;
  const source=`
   varying vec3 vInnRot; uniform float uInnRot;
   float rh(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453);}
   float rn(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(rh(i),rh(i+vec3(1,0,0)),f.x),mix(rh(i+vec3(0,1,0)),rh(i+vec3(1,1,0)),f.x),f.y),mix(mix(rh(i+vec3(0,0,1)),rh(i+vec3(1,0,1)),f.x),mix(rh(i+vec3(0,1,1)),rh(i+vec3(1,1,1)),f.x),f.y),f.z);}
   vec3 rotCostume(vec3 original){
    if(uInnRot<.5)return original;
    vec3 p=vInnRot;float n=rn(p*12.),detail=rn(p*96.),grain=rn(p*360.);
    vec3 ash=${V(RGB(p.color))},blood=${V(RGB(p.stain))};
    ${adorn?`
    vec3 c=mix(original,ash,.52+.36*n);
    c=mix(c,blood,smoothstep(.36,.77,detail)*.48);
    return c*(.82+.20*grain);
    `:isSkin?`
    float area=max(smoothstep(.14,.31,abs(p.x)),smoothstep(1.23,1.48,p.y));
    float branches=1.-smoothstep(.018,.095,abs(sin(p.y*108.+p.x*72.+n*7.+detail*2.2)));
    vec3 c=mix(original,ash,area*(.32+.44*n));
    c=mix(c,blood,area*branches*smoothstep(.38,.76,detail)*.76);
    c=mix(c,blood,area*smoothstep(.57,.78,n)*.56);
    return c*(.85+.18*grain);
    `:`
    float hem=1.-smoothstep(.15,.48,p.y);
    float cuffs=smoothstep(.22,.35,abs(p.x))*smoothstep(.53,.68,p.y)*(1.-smoothstep(.96,1.13,p.y));
    float patches=smoothstep(.47,.83,n)*( .45+.55*detail );
    float mask=clamp(.72*hem+.58*cuffs+.6*patches,0.,.94);
    vec3 c=mix(original,ash,mask*.85);
    float flow=1.-smoothstep(.016,.09,abs(sin(p.x*44.+p.z*29.+n*5.)));
    c=mix(c,blood,clamp((hem*.44+cuffs*.34+patches*.36)*flow,0.,.6));
    return c*(.81+.22*grain);
    `}
   }`;
  material.onBeforeCompile=function(sh,renderer){
   hook.call(this,sh,renderer);sh.uniforms.uInnRot=uniform;
   sh.vertexShader=sh.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vInnRot;').replace('#include <begin_vertex>','#include <begin_vertex>\nvInnRot=position;');
   sh.fragmentShader=sh.fragmentShader.replace('#include <common>','#include <common>\n'+source).replace('#include <color_fragment>','#include <color_fragment>\ndiffuseColor.rgb=rotCostume(diffuseColor.rgb);');
  };
  material.customProgramCacheKey=function(){return oldKey.call(this)+'|inn-rot-v1-'+key+'-'+material.name};
  b={uniform};bodyState.set(material,b);material.needsUpdate=true;
 }
 b.uniform.value=on?1:0;return true;
}

// Used by the portable hard-mask export renderer; same art shader as gameplay.
export function nightmareTextureSource(key){return profiles[key]?maskShader(profiles[key]):null}
