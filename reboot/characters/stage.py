"""Lantern walk, a standalone lighting test for the generated cast."""
import bpy,sys,os,random
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from cast import *
random.seed(203)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.render.fps=24;sc.frame_end=193
sc.cycles.samples=9
sc.cycles.max_bounces=4
sc.cycles.use_denoising=True
sc.world=bpy.data.worlds.new('Mist')
sc.world.color=(.023,.043,.093)
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.render.image_settings.file_format='JPEG'
sc.render.image_settings.quality=93
sc.render.resolution_percentage=100
sc.render.resolution_x=1920;sc.render.resolution_y=1000
def aim(ob,to):ob.rotation_euler=(V(to)-ob.location).to_track_quat('-Z','Y').to_euler()
def light(o,to,color,power,r):
    bpy.ops.object.light_add(type='AREA',location=o)
    ob=bpy.context.object
    ob.data.color=color;ob.data.energy=power;ob.data.shape='DISK';ob.data.size=r
    aim(ob,to)
def render(name):
    sc.render.filepath=str(root/(name+'.jpg'))
    bpy.ops.render.render(write_still=True)
g=Mesh()
def board(x,y,z,a,b,c,m):g.box((x,y,z),(a,b,c),m,None)
def lantern(x,y,z,r):
    g.loft([(z+h*r,x,y,f*r,f*r) for h,f in [(-1.42,.48),(-1.18,.85),(-.77,1),(.77,1),(1.18,.85),(1.42,.48)]],'ff9f50e',None,24)
    for j in range(-6,7):
        f=1.015 if abs(j)<4 else [.978,.874,.711][abs(j)-4]
        g.loft([(z+j*.22*r+t,x,y,r*f,r*f) for t in [-.31,.31]],'993116',None,24)
    for s in [-1,1]:g.loft([(z+s*h*r,x,y,.56*r,.56*r) for h in [1.29,1.57]],bronze,None,20)
    g.tube([(x,y,z),(x,y,410)],.92,bronze,None)
    g.tube([(x,y,z-1.5*r),(x,y,z-2.1*r),(x,y,z-2.4*r)],[1.3,2.6,.14],coral,None)
for j in range(-23,24):
    board(26*j,400,-4,12.94,1010,4,random.choice(['30252aw','32232aw','36282ew','30232aw']))
for s in [-1,1]:
    for j in range(-1,8):
        y=172*j+60
        x=s*335
        board(x,y,215,12,12,215,'521e19w')
        for z in (12,27,280,294):board(x,y,z,14,14,2,bronze)
        board(x,y,90,5,86,6,'6d2017w')
        for k in range(9):board(x,y+19*k,47,1.8,1.8,43,'371716w')
        board(0,y,345,355,10,13,'551d18w')
        if j>=0:lantern(s*291,y,203+12*(j%2),17)
for j in range(5):
    for s in [-1,1]:lantern(s*(72+j*99),496+50*j,318+j%2*60,17)
for j in range(-26,27):
    board(j*24,785,186,11.3,8,178,'142438')
    if j%3!=0:
        for z in range(55,318,36):board(j*24,773,z,9,2,16,'ffaf62e' if random.random()<.095 else '3c4c5b')
for j in range(440):
    x=random.uniform(-510,510);y=random.uniform(70,700);z=random.uniform(0,320)
    g.oval((x,y,z),(.48,.48,.48) if j%5 else (.86,.86,.86),'ffbb69e' if j%4 else '92edffe',None,6,4)
g.finish('Lantern walk • lighting test',.01)
light((-3,-3.3,3.8),(0,0,1),(1,.54,.28),440,3.5)
light((2.7,-3.6,2.4),(0,0,1.1),(.53,.73,1),235,3.7)
light((0,1.7,3.2),(0,0,1),(.32,.72,1),720,2.8)
light((0,-4.6,2.8),(0,0,1),(1,.84,.72),120,4.5)
for s in [-1,1]:
    light((s*3,.65,2.2),(s*1,0,1),(1,.29,.068),185,1.35)
    light((s*2,5,2.8),(s*1,2,0),(.15,.54,1),540,2.5)
bpy.ops.object.camera_add(location=(0,-8.6,1.24))
cam=bpy.context.object;sc.camera=cam
aim(cam,(0,0,1.025))
cam.data.lens=54
cam.data.dof.use_dof=True
cam.data.dof.focus_distance=8.6
cam.data.dof.aperture_fstop=.83
def add(ids):
    rigs=[]
    for j,k in enumerate(ids):
        with bpy.data.libraries.load(str(root/(CAST[k][0]+'.blend')),link=False) as (src,dest):
            dest.objects=src.objects
        for ob in dest.objects:
            sc.collection.objects.link(ob)
            if ob.type=='ARMATURE':rigs.append(ob)
        r=rigs[-1]
        r.location.x=(j-(len(ids)-1)/2)*.89
        r.rotation_euler.z=-r.location.x*.12
    return rigs
rigs=add([0,1,2,3,4,5])
sc.frame_set(9)
render('Lanterns')
cam.location=(0,-5.6,1.64)
cam.data.lens=58;cam.data.dof.focus_distance=5.6
aim(cam,(0,0,1.5))
for j,r in enumerate(rigs):
    r.location.x=(j-2.5)*.53
    r.location.y=abs(j-2.5)*.074
    r.rotation_euler.z=(2.5-j)*.15
sc.frame_set(15)
render('Portraits')
# Two groups under the same lights for close inspection.
cam.location=(0,-4.3,1.71)
cam.data.lens=86
cam.data.dof.focus_distance=4.31
cam.data.dof.aperture_fstop=2.65
sc.render.resolution_x=1800
sc.render.resolution_y=900
for group in range(2):
    for j,r in enumerate(rigs):
        r.location.x=(j-group*3-1)*.535 if j//3==group else 12+j
        r.location.z=1.62-CAST[j][2]*1.565
        r.location.y=0
        r.rotation_euler.z= [.57,-.16,-.45,.39,-.16,-.58][j]
    aim(cam,(0,0,1.66))
    render('Masks'+str(group+1))
# Tight three-quarter portrait to check the binding, fibre detail and sleeve.
for j,r in enumerate(rigs):
    r.location=(0 if not j else 12+j,0,0)
rigs[0].rotation_euler.z=.66
sc.frame_set(23)
cam.location=(0,-2.08,1.565);cam.data.lens=83
cam.data.dof.focus_distance=2.02;cam.data.dof.aperture_fstop=3.9
sc.render.resolution_x=1200;sc.render.resolution_y=1350
sc.cycles.samples=20
aim(cam,(0,0,1.305))
render('Guest')
sc.cycles.samples=7
cam.data.dof.aperture_fstop=2.65
sc.render.resolution_x=1600
sc.render.resolution_y=840
for r in rigs:
    for ob in [*r.children,r]:bpy.data.objects.remove(ob,do_unlink=True)
cam.location=(0,-8.6,1.24);cam.data.lens=54;cam.data.dof.focus_distance=8.6
aim(cam,(0,0,1.025))
for group in [6,11]:
    rigs=add(range(group,group+5))
    sc.frame_set(9)
    render('Candidates'+str(group))
    for r in rigs:
        for ob in [*r.children,r]:bpy.data.objects.remove(ob,do_unlink=True)
