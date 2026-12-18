import sys,os,bpy
from pathlib import Path
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out))
from cast import *
args=sys.argv[sys.argv.index('--')+1:]
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.fps=24
sc.frame_end=193
for f,label in [(1,'Breathing'),(25,'Welcome'),(73,'Hide'),(121,'Stride')]:sc.timeline_markers.new(label,frame=f)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        view=area.spaces.active
        view.shading.color_type='MATERIAL'
        view.overlay.show_floor=False
        view.overlay.show_extras=False
        view.region_3d.view_location=(0,0,1)
        view.region_3d.view_distance=3.25
        view.region_3d.view_rotation=(.737,.675,0,0)
        view.region_3d.view_perspective='ORTHO'

sc.render.engine='CYCLES'
sc.cycles.samples=5
sc.cycles.max_bounces=3
sc.cycles.use_denoising=True
sc.world=bpy.data.worlds.new('Teal mist')
sc.world.color=(.12,.17,.24)
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.render.image_settings.file_format='JPEG'
sc.render.image_settings.quality=95
sc.render.resolution_percentage=100
sc.render.resolution_x=1600;sc.render.resolution_y=780
def aim(ob,to):ob.rotation_euler=(V(to)-ob.location).to_track_quat('-Z','Y').to_euler()
def light(o,to,color,power,r):
    bpy.ops.object.light_add(type='AREA',location=o)
    ob=bpy.context.object
    ob.data.color=color;ob.data.energy=power;ob.data.shape='DISK';ob.data.size=r
    aim(ob,to)
def render(name):
    sc.render.filepath=str(out/(name+'.jpg'))
    bpy.ops.render.render(write_still=True)
rigs=[]
for j in map(int,args[0].split(',')):
    print('Building',j,flush=True)
    if 'export' in args and rigs:
        for ob in [*rigs[-1].children,rigs[-1]]:bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.orphans_purge(do_recursive=True)
        rigs.clear()
    rig=make(j);rigs.append(rig)
    sc.frame_set(1)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in [rig,*rig.children]:ob.select_set(ob.type!='CURVES')
    bpy.context.view_layer.objects.active=rig
    if 'export' in args:
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(out/(rig.name+'.blend')),compress=True,copy=True)
        # Procedural textile nodes stay in the master. Keep PBR factors in glTF.
        for m in bpy.data.materials:
            if not m.node_tree:continue
            p=m.node_tree.nodes.get('Principled BSDF')
            if p:
                for port in ('Base Color','Normal'):
                    for link in list(p.inputs[port].links):m.node_tree.links.remove(link)
        bpy.ops.export_scene.gltf(filepath=str(out/(rig.name+'.glb')),use_selection=True,export_format='GLB',export_animation_mode='SCENE',export_frame_step=1,export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6,export_draco_position_quantization=16,export_draco_generic_quantization=14,export_optimize_animation_size=True)
for j,r in enumerate(rigs):r.location.x=(j-(len(rigs)-1)/2)*.9
sc.frame_set(1)
bpy.ops.object.camera_add(location=(0,-8,1.36))
cam=bpy.context.object;sc.camera=cam
aim(cam,(0,0,1.0))
cam.data.type='ORTHO';cam.data.ortho_scale=max(2.4,len(rigs)*.92)
light((-2,-3,4),(0,0,1),(1,.72,.49),405,3)
light((3,-3,3),(0,0,1),(.59,.78,1),230,3)
light((0,1,3),(0,0,1),(.55,.74,1),530,2.8)
if 'view' in args:render('first')

if 'poses' in args:
    for j,r in enumerate(rigs):
        r.rotation_euler.z=[.15,.68,1.57][j%3]
    cam.data.ortho_scale=4.7
    for f in [43,95,147]:
        sc.frame_set(f);render('pose'+str(f))
    sc.frame_set(1)
    cam.location.z=1.59
    aim(cam,(0,0,1.59))
    cam.data.ortho_scale=1.02
    render('face')
