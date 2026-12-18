"""Import each GLB into a new empty scene. Compare wrist movement and vertical excursion."""
import bpy,json
from pathlib import Path
root=Path(__file__).resolve().parent
data=json.loads((root/'verification.json').read_text(encoding='utf8'))
for item in data:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.render.fps=24
    bpy.ops.import_scene.gltf(filepath=str(root/(item['id']+'.glb')))
    rig,=[ob for ob in sc.objects if ob.type=='ARMATURE']
    assert len(rig.pose.bones)==item['joints']
    def points(f):
        sc.frame_set(f)
        return [rig.matrix_world@rig.pose.bones[b].head for b in ['Hand.R','Head','Foot.L','Foot.R']]
    a,b,c=map(points,[1,44,96])
    wrist=(b[0]-a[0]).length
    drop=a[1].z-c[1].z
    lift=[max(points(f)[i].z-a[i].z for f in range(135,181,2)) for i in [2,3]]
    assert wrist>.15 and drop>.12 and min(lift)>.05,(item['id'],wrist,drop,lift)
    item['glb_reimport_cm']={'wrist_change':round(wrist*100,2),'head_drop':round(drop*100,2),'foot_lift':[round(x*100,2) for x in lift]}
    print('PASS',item['id'],item['glb_reimport_cm'],flush=True)
(root/'verification.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
