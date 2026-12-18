"""Export a portable skinned character using the saved Blender master."""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from form import Mesh,mat
from groom import shade

def export(rig,out):
    # Sample one in four groom curves as tapered strand ribbons fixed to the head.
    # Their points are in armature rest space, already expressed in metres.
    hair,=[o for o in rig.children if o.type=='CURVES']
    portrait,=[o for o in rig.children if '_Portrait' in o.name]
    tone=hair.data.materials[0].name.split(' ')[-1]
    shades=[shade(tone,f) for f in (.74,.91,1.11,1.35)]
    g=Mesh()
    for j in range(0,len(hair.data.curves),4):
        curve=hair.data.curves[j]
        path=[p.position.copy() for p in curve.points]
        rows=[]
        side=Vector((math.cos(j*2.4),math.sin(j*2.4),.24))
        for k,p in enumerate(path):
            tangent=(path[min(k+1,len(path)-1)]-path[max(0,k-1)]).normalized()
            side-=side.dot(tangent)*tangent
            if side.length<.0001:side=tangent.orthogonal()
            side.normalize()
            radius=min(.00075,curve.points[k].radius*4.9)
            rows.append([p-side*radius,p+side*radius])
        g.grid(rows,shades[(j//4)%4],'Head',False,False)
    ribbons=g.finish('Fibre detail',1,rig)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in [portrait,ribbons]:ob.select_set(True)
    bpy.context.view_layer.objects.active=portrait
    bpy.ops.object.join()
    for poly in portrait.data.polygons:
        if portrait.data.materials[poly.material_index].name.endswith('h'):poly.use_smooth=True
    for ob in [rig,*rig.children]:ob.select_set(ob.type!='CURVES')
    bpy.context.view_layer.objects.active=rig
    for m in bpy.data.materials:
        if not m.node_tree:continue
        p=m.node_tree.nodes.get('Principled BSDF')
        if p:
            p.inputs['Sheen Weight'].default_value=0
            if m.name.endswith('h'):p.inputs['Roughness'].default_value=.62
            for port in ('Base Color','Normal'):
                for link in list(p.inputs[port].links):m.node_tree.links.remove(link)
    bpy.ops.export_scene.gltf(filepath=str(out/(rig.name+'.glb')),use_selection=True,export_format='GLB',export_animation_mode='SCENE',export_frame_step=1,export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6,export_draco_position_quantization=16,export_draco_generic_quantization=14,export_optimize_animation_size=True)

if __name__=='__main__':
    for name in sys.argv[sys.argv.index('--')+1:]:
        bpy.ops.wm.open_mainfile(filepath=str(root/(name+'.blend')),load_ui=False)
        export(bpy.data.objects[name],root)
