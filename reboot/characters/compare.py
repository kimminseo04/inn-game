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
for j,k in enumerate((0,0,0)):
    r=make(k)
    rigs.append(r)
    r.location.x=(j-1)*.82
    r.rotation_euler.z=[.22,1.43,3.54][j]
sc.frame_set(8)
bpy.ops.object.camera_add(location=(0,-7,1.37))
cam=bpy.context.object;sc.camera=cam
aim(cam,(0,0,1.29))
cam.data.type='ORTHO';cam.data.ortho_scale=2.38
light((-1.8,-2.5,3.4),(0,0,1),(1,.79,.65),213,1.9)
light((2.4,-2,1.9),(0,0,1),(.61,.74,1),72,2.2)
light((0,1.4,2.4),(0,0,1),(.8,.9,1),245,1.45)
sc.render.resolution_x=1560;sc.render.resolution_y=800
sc.cycles.samples=7
render(args[0])
