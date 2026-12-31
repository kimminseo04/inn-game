// Original night-only, rest-space horror art. Current cast has no UVs/maps.
// Coordinates are meters from the actual exported GLB POSITION accessors.
// Material names restrict the projection to the intended surface (no hair/eyes).
// 보통 밤 인물별 세기: Gemini PR #43 재조정(언리얼 실물 사진에서 .42가 너무 옅음). 손님은 .42
const normalStrength={Yeon:.65,Yun:.60,Mu:.70,Dan:.55};
export const woundStrength=(key,night,mode)=>key==='Sori'||!night||mode==='easy'?0:mode==='hard'?1:mode==='normal'?(normalStrength[key]??.42):0;
export const placements={
 Dan:{part:'Wardrobe',materials:['91607bc','532442c','4d283fc'],label:'frayed/stained lower hem',center:[.09,.36,.105],radius:[.085,.125,.14],axis:'xy',kind:'cloth',paths:[[[.036,.28],[.067,.34],[.058,.39],[.09,.46]],[[.107,.27],[.095,.35],[.13,.40]],[[.15,.29],[.137,.36],[.159,.41]]]},
 Yun:{part:'Mask',materials:['102632g'],label:'fractured forehead and dried blood',center:[-.024,1.816,.105],radius:[.068,.066,.049],axis:'xy',kind:'crack',paths:[[[.011,1.855],[-.007,1.836],[-.004,1.82],[-.034,1.804],[-.048,1.783]],[[-.004,1.82],[.022,1.808],[.033,1.789]],[[-.007,1.836],[-.033,1.842],[-.046,1.853]]]},
 Yeon:{part:'Mask',materials:['f9eacd'],label:'asymmetric cheek abrasion',center:[.057,1.550,.098],radius:[.041,.052,.044],axis:'xy',kind:'skin',paths:[[[.038,1.58],[.053,1.567],[.063,1.547],[.079,1.538]],[[.046,1.59],[.062,1.575],[.071,1.557]],[[.054,1.546],[.061,1.537],[.078,1.529]]]},
 Mu:{part:'Wardrobe',materials:['af4934s'],label:'hand abrasion',center:[.39,.729,0],radius:[.047,.071,.07],axis:'xy',kind:'skin',paths:[[[.363,.759],[.382,.741],[.398,.714]],[[.38,.77],[.399,.749],[.411,.731]],[[.36,.724],[.382,.711]]]},
 Guest:{part:'Mask',materials:['f6e7cc'],label:'chipped lower cheek and seepage',center:[-.048,1.476,.093],radius:[.037,.055,.038],axis:'xy',kind:'crack',paths:[[[-.049,1.52],[-.032,1.495],[-.057,1.48],[-.041,1.452],[-.044,1.438]],[[-.057,1.48],[-.077,1.467]],[[-.041,1.452],[-.025,1.443]]]}
};
const f=n=>Number(n).toFixed(5);
const v=(a)=>'vec'+a.length+'('+a.map(f).join(',')+')';
const state=new WeakMap();
function artGLSL(p){
 const segments=p.paths.flatMap(path=>path.slice(1).map((q,i)=>'d=min(d,innSeg(q,'+v(path[i])+','+v(q)+'));')).join('\n');
 const isCloth=p.kind==='cloth',isCrack=p.kind==='crack';
 const w=isCloth?.0026:isCrack?.00165:.0019;
 return `
varying vec3 vInnRest;
uniform float uInnWound;
float innHash(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453);}
float innNoise(vec3 p){vec3 i=floor(p),a=fract(p);a=a*a*(3.0-2.0*a);return mix(mix(mix(innHash(i),innHash(i+vec3(1,0,0)),a.x),mix(innHash(i+vec3(0,1,0)),innHash(i+vec3(1,1,0)),a.x),a.y),mix(mix(innHash(i+vec3(0,0,1)),innHash(i+vec3(1,0,1)),a.x),mix(innHash(i+vec3(0,1,1)),innHash(i+vec3(1,1,1)),a.x),a.y),a.z);}
float innSeg(vec2 p,vec2 a,vec2 b){vec2 h=b-a;return length(p-a-h*clamp(dot(p-a,h)/dot(h,h),0.0,1.0));}
vec3 innArt(vec3 base){
 if(uInnWound<=0.0)return base;
 vec3 p=vInnRest;
 vec3 rel=(p-${v(p.center)})/${v(p.radius)};
 float coarse=innNoise(p*76.0),fine=innNoise(p*370.0);
 float region=1.0-smoothstep(.55,1.12,length(rel)+.23*(coarse-.5));
 vec2 q=p.xy+vec2(coarse-.5,fine-.5)*${f(w*.8)};
 float d=10.0;
 ${segments}
 float aa=max(.0004,min(.0018,fwidth(d)));
 float core=(1.0-smoothstep(${f(w*.5)},${f(w)}+aa,d))*region;
 float edge=(1.0-smoothstep(${f(w*1.5)},${f(w*4.4)}+aa,d))*region;
 float stain=region*clamp((coarse-.29)*1.4,0.0,1.0)*(.55+.45*fine);
 vec3 blood=mix(vec3(.045,.004,.004),vec3(.23,.025,.012),fine);
 vec3 bruise=${isCloth?'vec3(.055,.021,.015)':isCrack?'vec3(.12,.028,.015)':'vec3(.24,.045,.052)'};
 vec3 result=mix(base,bruise,stain*(.6+.25*uInnWound));
 result=mix(result,blood,edge*.74);
 ${isCloth?'result=mix(result,vec3(.12,.048,.033),core*(.42+.42*fine));':isCrack?'result=mix(result,vec3(.19,.034,.023),core*(.60+.36*fine));':'result=mix(result,blood,core*(.72+.28*fine));'}
 return mix(base,result,uInnWound);
}
`;
}
export function applyWound(material,key,meshName,amount){
 const p=placements[key];
 if(!material||!p||!meshName.includes(key+'_'+p.part)||!p.materials.includes(material.name))return false;
 let entry=state.get(material);
 if(!entry){
  const oldHook=material.onBeforeCompile, oldKey=material.customProgramCacheKey;
  const uniform={value:amount};
  const glsl=artGLSL(p);
  material.onBeforeCompile=function(shader,renderer){
   oldHook.call(this,shader,renderer);
   shader.uniforms.uInnWound=uniform;
   shader.vertexShader=shader.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vInnRest;').replace('#include <begin_vertex>','#include <begin_vertex>\nvInnRest=position;');
   shader.fragmentShader=shader.fragmentShader.replace('#include <common>','#include <common>\n'+glsl).replace('#include <color_fragment>','#include <color_fragment>\ndiffuseColor.rgb=innArt(diffuseColor.rgb);');
  };
  material.customProgramCacheKey=function(){return oldKey.call(this)+'|inn-wound-v1-'+key;};
  entry={uniform};state.set(material,entry);material.needsUpdate=true;
 }
 entry.uniform.value=amount;
 return true;
}
