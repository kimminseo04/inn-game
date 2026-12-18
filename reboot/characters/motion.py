"""Render the actual saved armatures at 24 fps. Native motion remains 24 fps."""
from pathlib import Path
import bpy
from mathutils import Vector as V
root=Path(__file__).resolve().parent
(root/'frames').mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.render.use_persistent_data=True
sc.render.fps=24
sc.render.image_settings.file_format="PNG"
sc.cycles.samples=2
sc.cycles.max_bounces=1
sc.cycles.use_denoising=True
sc.world=bpy.data.worlds.new('Ink')
sc.world.color=(.044,.071,.12)
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.render.resolution_percentage=100
sc.render.resolution_x=864
sc.render.resolution_y=384
def aim(o,v):o.rotation_euler=(V(v)-o.location).to_track_quat('-Z','Y').to_euler()
for j,n in enumerate(['Guest','Sori','Yeon','Yun','Mu','Dan']):
    with bpy.data.libraries.load(str(root/(n+'.blend')),link=False) as (src,dest):dest.objects=src.objects
    for ob in dest.objects:
        sc.collection.objects.link(ob)
        if ob.type=='ARMATURE':
            ob.location.x=(j-2.5)*.9
            ob.rotation_euler.z=[1.02,.48,.06,-.14,-.57,-1.04][j]
for xyz,c,p in [((-2,-3,4),(1,.7,.45),585),((3,-2,3),(.65,.8,1),340),((0,2,3),(.31,.69,1),670)]:
    bpy.ops.object.light_add(type='AREA',location=xyz)
    lamp=bpy.context.object;lamp.data.energy=p;lamp.data.size=4;lamp.data.color=c
    aim(lamp,(0,0,1))
bpy.ops.object.camera_add(location=(0,-8,1.2))
cam=bpy.context.object;sc.camera=cam
aim(cam,(0,0,1))
cam.data.type='ORTHO';cam.data.ortho_scale=5.5
for f in range(1,193):
    sc.frame_set(f)
    sc.render.filepath=str(root/'frames'/('%03d.png'%f))
    bpy.ops.render.render(write_still=True)
