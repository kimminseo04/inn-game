# 지금 인물 모델(.glb)에 뼈대를 넣고 기본 동작을 구워서 <name>_rig.glb로 내보낸다.
# 뼈 이름은 UE5 마네킹(Manny)과 같다: 나중에 UE 동작이나 GPT 리깅 모델로 바로 바꿔 끼울 수 있다.
# 동작: Idle(숨쉬기·고개), Walk, Run, Greet(인사), Talk(끄덕임). 그림(텍스처)은 그대로.
# 실행: /tmp/bl/bin/python tools/blender/rig.py <models_dir>
import bpy, sys, os, math, numpy as np
from mathutils import Vector

src = sys.argv[-1]
NAMES = ['player','sori','clerk','boat','keeper','reed','petal','stone','soot','fold','spring','summer','autumn','winter']
NAMES = [x for x in NAMES if os.path.exists(f'{sys.argv[-1]}/{x}.glb')] if len(sys.argv) > 1 else NAMES
FPS = 30

def bones_for(v):
    """실루엣 비율로 관절 위치를 잡는다 (m, Z 위, 정면 -Y)."""
    zmin, zmax = v[:,2].min(), v[:,2].max(); h = zmax - zmin
    z = lambda f: zmin + f*h
    def band(f, w=0.04):
        s = v[np.abs(v[:,2]-z(f)) < w*h]
        return (s[:,0].min(), s[:,0].max()) if len(s) else (-0.1*h, 0.1*h)
    lo, hi = band(0.15); cx = (lo+hi)/2; leg = max(0.03*h, (hi-lo)*0.22)
    sl, sr = band(0.78); sh = max(0.06*h, (sr-sl)*0.36)
    P = lambda x, f: Vector((cx+x, 0.0, z(f)))
    B = {  # 이름: (머리, 꼬리, 부모)
        'root':      (P(0,0),      P(0,0.05),   None),
        'pelvis':    (P(0,0.48),   P(0,0.54),   'root'),
        'spine_01':  (P(0,0.54),   P(0,0.62),   'pelvis'),
        'spine_02':  (P(0,0.62),   P(0,0.70),   'spine_01'),
        'spine_03':  (P(0,0.70),   P(0,0.80),   'spine_02'),
        'neck_01':   (P(0,0.80),   P(0,0.85),   'spine_03'),
        'head':      (P(0,0.85),   P(0,1.0),    'neck_01'),
    }
    for s, sx in (('l', 1), ('r', -1)):
        B[f'clavicle_{s}'] = (P(sx*0.02*h,0.78), P(sx*sh,0.78), 'spine_03')
        B[f'upperarm_{s}'] = (P(sx*sh,0.78), P(sx*sh*1.08,0.62), f'clavicle_{s}')
        B[f'lowerarm_{s}'] = (P(sx*sh*1.08,0.62), P(sx*sh*1.1,0.50), f'upperarm_{s}')
        B[f'hand_{s}']     = (P(sx*sh*1.1,0.50), P(sx*sh*1.1,0.45), f'lowerarm_{s}')
        B[f'thigh_{s}']    = (P(sx*leg,0.48), P(sx*leg,0.26), 'pelvis')
        B[f'calf_{s}']     = (P(sx*leg,0.26), P(sx*leg,0.05), f'thigh_{s}')
        B[f'foot_{s}']     = (P(sx*leg,0.05), P(sx*leg,0.01)+Vector((0,-0.06*h,0)), f'calf_{s}')
    return B

def weights(v, arm, B):
    """정점마다 가까운 뼈 3개에 1/d^4 가중치 (구멍 난 메시에서도 실패하지 않는다)."""
    names = [n for n in B if n != 'root']
    segs = [(np.array(B[n][0]), np.array(B[n][1])) for n in names]
    D = np.zeros((len(v), len(names)))
    for j, (a, b) in enumerate(segs):
        ab = b-a; t = np.clip(((v-a)@ab)/max(ab@ab,1e-9), 0, 1)
        D[:,j] = np.linalg.norm(v-(a+t[:,None]*ab), axis=1)
    W = 1.0/np.maximum(D, 1e-3)**4
    keep = np.argsort(-W, axis=1)[:, :3]
    return names, keep, np.take_along_axis(W, keep, 1)/np.take_along_axis(W, keep, 1).sum(1, keepdims=True)

def key(pb, frame, x=0.0, y=0.0, z=0.0):
    pb.rotation_mode = 'XYZ'; pb.rotation_euler = (math.radians(x), math.radians(y), math.radians(z))
    pb.keyframe_insert('rotation_euler', frame=frame)

def loc(pb, frame, dz):
    pb.location = (0, dz, 0); pb.keyframe_insert('location', frame=frame)   # 뼈 Y축 = 위

def action(arm, name, length, fn):
    a = bpy.data.actions.new(name); arm.animation_data.action = a
    for pb in arm.pose.bones: pb.rotation_mode = 'XYZ'
    steps = 8
    for i in range(steps+1):
        t = i/steps; f = 1 + round(t*length*FPS)
        for pb in arm.pose.bones:
            pb.rotation_euler = (0,0,0); pb.location = (0,0,0)
        fn(arm.pose.bones, t)
        for pb in arm.pose.bones:
            pb.keyframe_insert('rotation_euler', frame=f); pb.keyframe_insert('location', frame=f)
    a.use_fake_user = True
    tr = arm.animation_data.nla_tracks.new(); tr.name = name; tr.strips.new(name, 1, a)
    arm.animation_data.action = None

R = math.radians
def rot(pb, x=0, y=0, z=0): pb.rotation_euler = (R(x), R(y), R(z))

def idle(P, t):
    s = math.sin(2*math.pi*t)
    rot(P['spine_02'], x=1.2*s); rot(P['spine_03'], x=0.8*s)
    rot(P['neck_01'], z=4*math.sin(2*math.pi*t+1)); rot(P['head'], x=-1.5*s)
    for side, sg in (('l',1),('r',-1)): rot(P[f'upperarm_{side}'], z=sg*1.0*s)

def gait(amp, bob):
    def f(P, t):
        s = math.sin(2*math.pi*t); c = math.cos(4*math.pi*t)
        P['pelvis'].location = (0, bob*(0.5-0.5*c), 0)
        rot(P['pelvis'], y=3*s*amp); rot(P['spine_02'], y=-5*s*amp, x=-3*amp)
        rot(P['head'], y=2*s*amp)
        for side, sg in (('l',1),('r',-1)):
            ph = sg*s
            rot(P[f'thigh_{side}'], x=-28*ph*amp)
            rot(P[f'calf_{side}'], x=max(0, 35*math.sin(2*math.pi*t+(0 if sg>0 else math.pi)+1.2))*amp)
            rot(P[f'foot_{side}'], x=10*ph*amp)
            rot(P[f'upperarm_{side}'], x=18*ph*amp)
            rot(P[f'lowerarm_{side}'], x=-10*amp)
    return f

def greet(P, t):
    b = math.sin(math.pi*t)**2
    rot(P['spine_01'], x=-12*b); rot(P['spine_02'], x=-14*b); rot(P['neck_01'], x=-10*b)

def talk(P, t):
    rot(P['head'], x=-5*abs(math.sin(3*math.pi*t))); rot(P['spine_03'], z=3*math.sin(2*math.pi*t))
    rot(P['lowerarm_r'], x=-12*math.sin(math.pi*t)**2)

for n in NAMES:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f'{src}/{n}.glb')
    ob = next(o for o in bpy.data.objects if o.type == 'MESH')
    v = np.array([tuple(ob.matrix_world @ x.co) for x in ob.data.vertices])
    B = bones_for(v)
    ad = bpy.data.armatures.new(n+'_skel'); arm = bpy.data.objects.new(n+'_rig', ad)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
    for bn, (hd, tl, par) in B.items():
        e = ad.edit_bones.new(bn); e.head, e.tail = hd, tl
        if par: e.parent = ad.edit_bones[par]; e.use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    names, keep, W = weights(v, arm, B)
    groups = [ob.vertex_groups.new(name=x) for x in names]
    for i in range(len(v)):
        for k in range(3):
            if W[i,k] > 0.01: groups[keep[i,k]].add([i], float(W[i,k]), 'REPLACE')
    ob.parent = arm; md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = arm
    arm.animation_data_create()
    bpy.context.scene.render.fps = FPS
    action(arm, 'Idle', 3.0, idle)
    action(arm, 'Walk', 1.0, gait(1.0, 0.012*(v[:,2].max())))
    action(arm, 'Run', 0.66, gait(1.5, 0.02*(v[:,2].max())))
    action(arm, 'Greet', 1.6, greet)
    action(arm, 'Talk', 2.0, talk)
    bpy.ops.export_scene.gltf(filepath=f'{src}/{n}_rig.glb', export_format='GLB',
                              export_animations=True, export_animation_mode='NLA_TRACKS', export_skins=True)
    print('RIG', n, len(v), 'verts', len(B), 'bones')
