"""Left: authored .blend. Right: decompressed .glb. One camera and lighting setup."""
import bpy, math
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.fps=24
sc.world=bpy.data.worlds.new('Slate')
sc.world.color=(.046,.065,.09)
sc.render.engine='CYCLES'
sc.cycles.samples=10
sc.cycles.use_denoising=True
sc.cycles.max_bounces=3
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.render.resolution_percentage=100
sc.render.resolution_x=1440
sc.render.resolution_y=960
sc.render.image_settings.file_format='JPEG'
sc.render.image_settings.quality=95
bpy.ops.import_scene.gltf(filepath=str(root/'Guest.glb'))
game,=[o for o in sc.objects if o.type=='ARMATURE']
with bpy.data.libraries.load(str(root/'Guest.blend'),link=False) as (src,dst):
    dst.objects=src.objects
for o in dst.objects:sc.collection.objects.link(o)
master,=[o for o in dst.objects if o.type=='ARMATURE']
for frame in [1,23,43,95,147,191]:
    sc.frame_set(frame)
    distances=[]
    for bone in master.pose.bones:
        p=game.matrix_world@game.pose.bones[bone.name].head
        distances.append((master.matrix_world@bone.head-p).length)
    print('Joint difference (mm)',frame,max(distances)*1000,flush=True)
sc.frame_set(12)
for rig,x in [(master,-.38),(game,.38)]:
    rig.location.x=x
    rig.rotation_mode='XYZ'
    rig.rotation_euler.z=.72
def aim(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(0,-6,1.68))
cam=bpy.context.object
cam.data.type='ORTHO';cam.data.ortho_scale=1.52
sc.camera=cam
aim(cam,(0,0,1.27))
for xyz,colour,power,size in [((-2,-3,3.9),(1,.75,.54),260,2.7),((2,-2,1.7),(.53,.75,1),94,2.8),((0,1,3),(.66,.8,1),280,2.4)]:
    bpy.ops.object.light_add(type='AREA',location=xyz)
    o=bpy.context.object
    o.data.energy=power;o.data.color=colour;o.data.size=size
    aim(o,(0,0,1.3))
sc.render.filepath=str(root/'Formats.jpg')
bpy.ops.render.render(write_still=True)
