"""Blender background verification. Run in the build directory after exporting."""
from pathlib import Path
import bpy, json, math, struct, sys, hashlib
from mathutils import Vector as V
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from cast import CAST
report=[]
for ID,*rest in CAST:
    path=root/(ID+'.blend')
    if not path.exists():continue
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    sc=bpy.context.scene
    arms=[ob for ob in sc.objects if ob.type=='ARMATURE']
    assert len(arms)==1
    rig=arms[0]
    bones=rig.pose.bones
    meshes=[ob for ob in rig.children if ob.type=='MESH']
    hair,=[ob for ob in rig.children if ob.type=='CURVES']
    assert hair.parent_bone=='Head' and len(hair.data.curves)>1000
    assert rig.animation_data.action and len(meshes)==3
    assert len([b for b in bones if b.name.startswith(('Index','Middle','Little','Ring','Thumb'))])==30
    for ob in meshes:
        assert ob.modifiers[0].object==rig
        assert all(abs(sum(g.weight for g in v.groups)-1)<.0001 for v in ob.data.vertices)
    soles=[]
    stance=[]
    knees=[]
    for f in range(1,194):
        sc.frame_set(f)
        for L in ['.L','.R']:
            a=bones['Foot'+L]
            z=a.head.z-a.bone.head_local.z
            knees.append(math.degrees(bones['Shin'+L].rotation_euler.x))
            if f<=121 or f==193:stance.append(abs(z))
        if f in [1,43,95,127,135,147,153,165,177,193]:
            dg=bpy.context.evaluated_depsgraph_get()
            m=next(c for c in rig.children if 'Wardrobe' in c.name).evaluated_get(dg).data
            soles.append(min(p.co.z for p in m.vertices))
    binary=path.with_suffix('.glb').read_bytes()
    magic,ver,size,n,typ=struct.unpack('<4sIII4s',binary[:20])
    assert magic==b'glTF' and ver==2 and size==len(binary) and typ==b'JSON'
    raw=json.loads(binary[20:20+n])
    assert len(raw['skins'])==1 and len(raw['meshes'])==3 and raw['animations']
    assert all('WEIGHTS_0' in p['attributes'] and 'JOINTS_0' in p['attributes'] for m in raw['meshes'] for p in m['primitives'])
    for m in raw['materials']:
        if m['name'].endswith('c') and len(m['name'])==7:
            expected=[(int(m['name'][k:k+2],16)/255)**2.2 for k in (0,2,4)]
            actual=m['pbrMetallicRoughness'].get('baseColorFactor',[1]*4)
            assert all(abs(a-b)<.001 for a,b in zip(actual,expected))
    assert 'KHR_draco_mesh_compression' in raw['extensionsUsed']
    clip=raw['animations'][0]
    duration=max(raw['accessors'][s['input']]['max'][0] for s in clip['samplers'])
    rec=dict(id=ID,bones=len(bones),limited=sum(bool(b.constraints) for b in bones),joints=len(raw['skins'][0]['joints']),seconds=duration,channels=len(clip['channels']),vertices=sum(len(ob.data.vertices) for ob in meshes),strands=len(hair.data.curves),max_ankle_drift_mm=round(max(stance)*1000,3),min_shoe_z_mm=round(min(soles)*1000,3),max_lowest_shoe_z_mm=round(max(soles)*1000,3),knee_flex_deg=[round(min(knees),2),round(max(knees),2)],glb_sha256=hashlib.sha256(binary).hexdigest(),blend_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    report.append(rec)
    print(rec,flush=True)
(root/'verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
