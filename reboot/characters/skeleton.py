"""New Cheondeung rig. Coordinates in cm, +Z up, -Y forward, .L = actor left."""
import bpy
from mathutils import Vector as V
from math import sin,cos,pi,radians as R,acos,atan2,sqrt
SIDES=[(-1,'.R'),(1,'.L')]
DIGITS=['Thumb','Index','Middle','Ring','Little']

def structure(width):
    spec={}
    def add(name,start,end,parent=None):
        spec[name]=(V(start),V(end),parent)
    add('Root',(0,0,0),(0,0,10))
    add('Pelvis',(0,0,90),(0,0,100),'Root')
    add('Spine',(0,0,100),(0,0,111),'Pelvis')
    add('Spine2',(0,0,111),(0,1,124),'Spine')
    add('Chest',(0,1,124),(0,0,141),'Spine2')
    add('Neck',(0,0,141),(0,0,151),'Chest')
    add('Head',(0,0,151),(0,0,169),'Neck')
    add('Jaw',(0,0,154),(0,-7,149),'Head')
    for s,L in SIDES:
        a=18*width
        add('Eye'+L,(s*3.35,-7,157.6),(s*3.35,-10,157.6),'Head')
        add('Thigh'+L,(s*9,0,90),(s*9,0,49),'Pelvis')
        add('Shin'+L,(s*9,0,49),(s*9,0,8),'Thigh'+L)
        add('Foot'+L,(s*9,0,8),(s*9,-11,3),'Shin'+L)
        add('Toe'+L,(s*9,-11,3),(s*9,-18,3),'Foot'+L)
        add('Clavicle'+L,(s*2,0,138),(s*a,0,138),'Chest')
        add('UpperArm'+L,(s*a,0,138),(s*(a+8),0,109),'Clavicle'+L)
        add('Forearm'+L,(s*(a+8),0,109),(s*(a+13),0,83),'UpperArm'+L)
        add('Hand'+L,(s*(a+13),0,83),(s*(a+14),0,74),'Forearm'+L)
        for i,n in enumerate(DIGITS):
            pt=V((s*(a+14),-2.98+(i-1)*1.96,74+(i==4)*1.2)) if i else V((s*(a+12.5),-2,80))
            prev='Hand'+L
            for j,k in enumerate([.45,.32,.23]):
                vec=V((s*.36,(i-2.5)*.35,-[0,7.5,8.2,7.75,6.2][i])) if i else V((-s*2,-4,-6.5))
                end=pt+vec*k
                b=n+str(j+1)+L
                add(b,pt,end,prev)
                pt=end
                prev=b
    return spec

def armature(name,spec,scale):
    arm=bpy.data.armatures.new(name)
    obj=bpy.data.objects.new(name,arm)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for n,(h,t,p) in spec.items():
        b=arm.edit_bones.new(n)
        b.head=h*scale
        b.tail=t*scale
        if p:
            b.parent=arm.edit_bones[p]
            b.use_connect=(h-spec[p][1]).length<.0001
        cross=V((1,0,0)).cross(t-h)
        if cross.length>.0001:b.align_roll(cross)
        b.use_deform=n!='Root'
    bpy.ops.object.mode_set(mode='POSE')
    limits={'Shin':[(0,145),(0,0),(0,0)],'Thigh':[(-120,30),(-42,42),(-50,50)],
        'Foot':[(-45,45),(-20,20),(-25,25)],'Toe':[(-55,35),(0,0),(0,0)],
        'Forearm':[(-145,0),(-85,85),(0,0)],'Hand':[(-32,32),(-12,12),(-75,75)],
        'UpperArm':[(-160,55),(-85,85),(-125,125)],'Clavicle':[(-20,20),(-28,28),(-35,35)],
        'Head':[(-35,42),(-60,60),(-35,35)],'Neck':[(-26,30),(-35,35),(-25,25)],
        'Eye':[(-20,20),(-6,6),(-35,35)],'Jaw':[(-3,30),(0,0),(0,0)]}
    for pb in obj.pose.bones:
        pb.rotation_mode='XYZ'
        key=pb.name.split('.')[0]
        lim=limits.get(key)
        if key.startswith(tuple(DIGITS)):
            lim=[(-30,30) if key.endswith('1') else (-5,5),(-20,20),(-12,100) if pb.name.endswith('.L') else (-100,12)]
        if key.startswith('Spine') or key=='Chest':lim=[(-18,23),(-22,22),(-16,16)]
        if not lim:continue
        c=pb.constraints.new('LIMIT_ROTATION')
        c.name='Pose bounds'
        c.owner_space='LOCAL'
        c.use_transform_limit=True
        for axis,(lo,hi) in zip('xyz',lim):
            setattr(c,'use_limit_'+axis,True)
            setattr(c,'min_'+axis,R(lo))
            setattr(c,'max_'+axis,R(hi))
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.display_type='STICK'
    obj.select_set(False)
    return obj

def animate(obj,idx,scale):
    """24fps timeline. Analytical two-segment legs reach ankle targets."""
    bones=obj.pose.bones
    phase=idx*.65
    for frame in range(1,194):
        t=frame-1
        def ease(f):
            x=min(1,max(0,f))
            return x*x*x*(10+x*(-15+6*x))
        def key(n,x=0,y=0,z=0):
            pb=bones[n]
            pb.rotation_euler=tuple(map(R,(x,y,z)))
            pb.keyframe_insert('rotation_euler',frame=frame)
        breath=sin(pi*t/24+phase)
        bow=ease((t-24)/14)*ease((70-t)/18)
        low=ease((t-72)/20)*ease((120-t)/18)
        walk=ease((t-120)/14)*ease((192-t)/14)
        cycle=(t-128)/28
        shift=cos(cycle*2*pi)
        alert=ease((t-66)/16)*ease((132-t)/15)
        rise=1.2+low*24+walk*(2.75+1.42*cos(4*pi*cycle))
        back=low*12+3*bow
        hip=bones['Pelvis']
        # Shift weight over the stance leg. Compensate at both legs.
        lateral=-2.55*walk*sin(2*pi*cycle)
        hip.location=(lateral*scale,-rise*scale,-back*scale)
        hip.keyframe_insert('location',frame=frame)
        key('Spine',bow*7+low*8+walk*3,walk*shift*3)
        key('Spine2',.7*breath+bow*7+low*9,alert*6)
        key('Chest',.55*breath+bow*5+low*8,walk*shift*4)
        key('Neck',-low*9+bow*3,alert*9)
        key('Head',-low*12-bow*2+breath*1.5,-alert*37+sin(pi*t/48+phase)*7,3*cos(t*pi/48+phase))
        key('Jaw',4*bow if idx in [2,4] else 0)
        for s,L in SIDES:
            key('Eye'+L,2*breath,0,-6*alert+2*sin(pi*t/16))
            u=(cycle+(.5 if s==1 else 0))%1
            progress=.5-.5*cos(2*pi*u)
            lift=walk*(0 if u<.5 else 9.4*sin((u-.5)*2*pi)**3)
            dy=(2*progress-1)*18*walk-back
            dz=82-rise-lift
            radial=sqrt(dz*dz+lateral*lateral)
            roll=atan2(lateral,dz)*180/pi
            half=acos(min(1,sqrt(dy*dy+radial*radial)/82))
            thigh=atan2(dy,radial)-half
            key('Thigh'+L,thigh*180/pi,0,roll)
            key('Shin'+L,2*half*180/pi)
            # Counter-rotate the ankle into the foot's own rest basis.
            from mathutils import Matrix
            orient=Matrix.Rotation(-R(roll),3,'Z') @ Matrix.Rotation(thigh+2*half,3,'X')
            rest=bones['Foot'+L].bone.matrix_local.to_3x3()
            rot=rest.transposed() @ orient.transposed() @ Matrix.Rotation(R(lift*.84),3,'X') @ rest
            key('Foot'+L,*[v*180/pi for v in rot.to_euler('XYZ')])
            key('Toe'+L,-lift*.9)
            sign=-s*cos(cycle*2*pi-.17)*walk
            reach=ease((t-26)/17)*ease((71-t)/17)*(1 if s==-1 else .15)
            key('Clavicle'+L,0,-s*reach*8,s*(breath*.7+reach*7))
            key('UpperArm'+L,-4+sign*16-25*reach-14*low, -s*6,s*(7.2-low*10-reach*4-(4 if idx==4 else 0)))
            key('Forearm'+L,-12-42*reach-28*low-8*walk+breath+sign*4,-s*(8+reach*34))
            key('Hand'+L,3*reach,0,s*(4-14*reach))
            for i,n in enumerate(DIGITS):
                for j in range(3):
                    curl=(10+i*2+alert*24+walk*5)*(1-.78*reach)
                    key(n+str(j+1)+L,(-4 if i==0 else 0),0,s*curl*[.8,1.25,.68][j])
    obj.animation_data.action.name=obj.name+'_Welcome_Search_Stride'
