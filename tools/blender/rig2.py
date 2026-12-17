# 인물 모델(.glb)에 뼈대를 넣고 동작을 구워 <name>_rig.glb로 내보낸다 (rig.py 개선판, 2026-12-17 민서: "모션 이상해").
# 바뀐 점
#  1) 팔 뼈를 실제 팔(손끝 위치)에 맞춰 잡고, 벌린 팔(A자세)을 몸 옆으로 내린다.
#  2) 회전을 화면 기준 축(앞뒤·좌우)으로 주어 다리·팔이 엉뚱한 방향으로 꺾이지 않는다.
#  3) 걷기: 발이 땅에 닿을 때 무릎 펴고, 앞으로 내딛을 때 굽힘. 골반 오르내림·좌우 흔들림, 팔 반대로 흔들기.
#     긴 옷(치마·도포)을 입은 인물은 다리 흔들림을 줄이고 옷자락이 골반을 따라간다.
#  4) 한 주기에 24장면(예전 8장면)으로 구워 끊김이 없다. 숨쉬기·무게 옮기기, 대화 손짓, 인사.
# 실행: blender -b --factory-startup --python tools/blender/rig2.py -- <models_dir>
import bpy, sys, os, math, numpy as np
from mathutils import Vector, Quaternion

src = sys.argv[-1]
NAMES = sorted(f[:-4] for f in os.listdir(src) if f.endswith('.glb') and not f.endswith('_rig.glb'))
FPS = 30
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))   # 오른쪽, 뒤(정면은 -Y), 위

def bones_for(v):
    zmin, zmax = v[:, 2].min(), v[:, 2].max(); h = zmax - zmin
    z = lambda f: zmin + f * h
    def band(f, w=.03):
        s = v[np.abs(v[:, 2] - z(f)) < w * h]
        return (s[:, 0].min(), s[:, 0].max()) if len(s) else (-.1 * h, .1 * h)
    lo, hi = band(.15); cx = (lo + hi) / 2; leg = max(.03 * h, (hi - lo) * .22)
    # 다리 사이가 막혀 있으면(긴 옷) robe
    mid = v[(np.abs(v[:, 0] - cx) < .015 * h) & (np.abs(v[:, 2] - z(.2)) < .02 * h)]
    robe = len(mid) > 0
    # 어깨 폭: 0.78 높이 몸통 폭
    sl, sr = band(.80); sh = max(.06 * h, (sr - sl) * .36)
    # 손끝: 0.40~0.76 높이에서 가장 바깥으로 나온 곳
    hand = {}
    for s, sg in (('l', 1), ('r', -1)):
        best = (0, .5)
        for f in np.arange(.40, .76, .01):
            sel = v[np.abs(v[:, 2] - z(f)) < .006 * h]
            if not len(sel): continue
            ext = (sel[:, 0] - cx).max() if sg > 0 else -(sel[:, 0] - cx).min()
            if ext > best[0]: best = (ext, f)
        ext, f = best
        hand[s] = (max(ext - .03 * h, sh * 1.05), f)
    P = lambda x, f: Vector((cx + x, 0., z(f)))
    B = {
        'root': (P(0, 0), P(0, .05), None),
        'pelvis': (P(0, .48), P(0, .54), 'root'),
        'spine_01': (P(0, .54), P(0, .62), 'pelvis'),
        'spine_02': (P(0, .62), P(0, .70), 'spine_01'),
        'spine_03': (P(0, .70), P(0, .80), 'spine_02'),
        'neck_01': (P(0, .80), P(0, .85), 'spine_03'),
        'head': (P(0, .85), P(0, 1.), 'neck_01'),
    }
    for s, sg in (('l', 1), ('r', -1)):
        hx, hf = hand[s]
        S = P(sg * sh, .79); H = P(sg * hx, hf); E = S.lerp(H, .5)
        B[f'clavicle_{s}'] = (P(sg * .02 * h, .79), S, 'spine_03')
        B[f'upperarm_{s}'] = (S, E, f'clavicle_{s}')
        B[f'lowerarm_{s}'] = (E, H, f'upperarm_{s}')
        B[f'hand_{s}'] = (H, H + (H - E).normalized() * .05 * h, f'lowerarm_{s}')
        B[f'thigh_{s}'] = (P(sg * leg, .48), P(sg * leg, .26), 'pelvis')
        B[f'calf_{s}'] = (P(sg * leg, .26), P(sg * leg, .05), f'thigh_{s}')
        B[f'foot_{s}'] = (P(sg * leg, .05), P(sg * leg, .01) + Vector((0, -.06 * h, 0)), f'calf_{s}')
    # 팔을 몸 옆으로 내릴 각도 (팔 방향이 수직에서 벌어진 만큼의 80%, 최대 40도)
    lower = {}
    for s, sg in (('l', 1), ('r', -1)):
        d = B[f'lowerarm_{s}'][1] - B[f'upperarm_{s}'][0]
        lower[s] = min(40., math.degrees(math.atan2(abs(d.x), max(-d.z, 1e-3))) * .8)
    return B, robe, lower, h, cx, leg

def weights(v, B, robe, h, cx, leg, zmin):
    names = [n for n in B if n != 'root']
    D = np.zeros((len(v), len(names)))
    for j, n in enumerate(names):
        a, b = np.array(B[n][0]), np.array(B[n][1]); ab = b - a
        t = np.clip(((v - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
        D[:, j] = np.linalg.norm(v - (a + t[:, None] * ab), axis=1)
    W = 1. / np.maximum(D, 1e-3) ** 4
    if robe:   # 옷자락: 다리보다 골반을 따라가게 (다리 사이가 찢어지지 않게)
        zf = (v[:, 2] - zmin) / h
        pel = names.index('pelvis'); out = np.abs(v[:, 0] - cx) > leg * 2.2
        for s in ('l', 'r'):
            for bn in ('thigh', 'calf', 'foot'):
                j = names.index(f'{bn}_{s}'); W[:, j] *= np.where(zf < .5, .25, 1.) * np.where(out, .3, 1.)
        W[:, pel] *= np.where((zf < .5) & (np.abs(v[:, 0] - cx) < leg * 2.6), 2.5, 1.)   # 손끝은 빼고
    # 팔 뼈는 팔에만: 손끝보다 아래(치마·옷자락)나 손보다 몸 안쪽은 팔을 따라가지 않는다
    for sd, sg in (('l', 1), ('r', -1)):
        H = B[f'hand_{sd}'][0]; S = B[f'upperarm_{sd}'][0]
        hz, hx, sz, sx = H.z - .04 * h, abs(H.x - cx) - .06 * h, S.z, abs(S.x - cx) * .8
        k = np.clip((v[:, 2] - hz) / max(sz - hz, 1e-3), 0, 1)
        body = ((v[:, 2] < hz) & robe) | (sg * (v[:, 0] - cx) < hx + (sx - hx) * k)
        for bn in ('upperarm', 'lowerarm', 'hand'):
            j = names.index(f'{bn}_{sd}'); W[body, j] *= 1e-4
    keep = np.argsort(-W, axis=1)[:, :4]
    Wk = np.take_along_axis(W, keep, 1)
    return names, keep, Wk / Wk.sum(1, keepdims=True)

R = math.radians

def action(arm, name, length, fn, steps=24):
    a = bpy.data.actions.new(name); arm.animation_data.action = a
    rest = {pb.name: pb.bone.matrix_local.to_3x3() for pb in arm.pose.bones}
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
    for i in range(steps + 1):
        t = (i % steps) / steps; f = 1 + round(i / steps * length * FPS)
        rots = {}; locs = {}
        fn(lambda bn, axis, deg: rots.setdefault(bn, []).append((axis, deg)), locs, t)
        for pb in arm.pose.bones:
            q = Quaternion()
            for axis, deg in rots.get(pb.name, []):
                la = (rest[pb.name].inverted() @ axis).normalized()   # 화면 축 -> 뼈 자신의 축
                q = Quaternion(la, R(deg)) @ q
            pb.rotation_quaternion = q
            dz = locs.get(pb.name, 0.)
            pb.location = rest[pb.name].inverted() @ Vector((0, 0, dz))
            pb.keyframe_insert('rotation_quaternion', frame=f); pb.keyframe_insert('location', frame=f)
    a.use_fake_user = True
    tr = arm.animation_data.nla_tracks.new(); tr.name = name; tr.strips.new(name, 1, a)
    arm.animation_data.action = None

def make(lower, robe, h):
    if robe: lower = {k: x * .6 for k, x in lower.items()}   # 긴 옷: 팔이 치마 속으로 파고들지 않게 덜 내림
    sw = .6 if robe else 1.
    def arms_down(r, extra=0.):
        r('upperarm_l', Y, lower['l'] + extra); r('upperarm_r', Y, -(lower['r'] + extra))   # +Y축 회전 = 왼팔이 몸쪽으로
        r('lowerarm_l', X, -8); r('lowerarm_r', X, -8)
    def idle(r, L, t):
        s = math.sin(2 * math.pi * t); s2 = math.sin(4 * math.pi * t)
        arms_down(r)
        r('pelvis', Y, 1.2 * s); r('spine_01', Y, -1.0 * s)               # 무게 옮기기
        r('spine_02', X, -1.2 * s2); r('spine_03', X, -.8 * s2)          # 숨쉬기
        r('neck_01', Z, 6 * math.sin(2 * math.pi * t + 1)); r('head', X, 2 * s)
        r('upperarm_l', X, 2 * s2); r('upperarm_r', X, 2 * s2)
        L['pelvis'] = .004 * h * s2
    def gait(amp, bob, lean):
        la = amp * (.35 if robe else 1.)
        def f(r, L, t):
            ph = 2 * math.pi * t
            arms_down(r, -4 * amp)
            L['pelvis'] = -bob * math.cos(2 * ph)                          # 발 디딜 때 낮고, 지나갈 때 높게
            r('pelvis', Z, 5 * amp * math.sin(ph)); r('pelvis', Y, 2.5 * amp * math.cos(ph))
            r('spine_01', X, lean)   # +X = 앞으로 숙임; r('spine_02', Z, -7 * amp * math.sin(ph))
            r('head', Z, 2 * amp * math.sin(ph))
            for s, sg in (('l', 1), ('r', -1)):
                p = ph + (0 if sg > 0 else math.pi)
                r(f'thigh_{s}', X, -26 * la * math.sin(p))                 # 음수 = 앞으로
                knee = max(0., math.sin(p + 1.9)) ** 1.5 * 55 + 5          # 앞으로 내딛는 동안 무릎 굽힘
                r(f'calf_{s}', X, knee * la)
                r(f'foot_{s}', X, -12 * la * math.cos(p + .6))
                r(f'upperarm_{s}', X, 20 * sw * amp * math.sin(p))              # 팔은 다리 반대
                r(f'lowerarm_{s}', X, -(10 + 12 * max(0., -math.sin(p))) * amp)
        return f
    def greet(r, L, t):
        b = math.sin(math.pi * t) ** 2
        arms_down(r)
        r('spine_01', X, 14 * b); r('spine_02', X, 14 * b); r('neck_01', X, 12 * b)
        r('lowerarm_l', X, -20 * b); r('lowerarm_r', X, -20 * b)
    def talk(r, L, t):
        ph = 2 * math.pi * t
        arms_down(r)
        r('head', X, 5 * abs(math.sin(1.5 * ph))); r('neck_01', Z, 5 * math.sin(ph))
        r('spine_03', Z, 3 * math.sin(ph))
        r('upperarm_r', X, -18 * math.sin(math.pi * t) ** 2); r('lowerarm_r', X, -35 * math.sin(math.pi * t) ** 2)
        r('lowerarm_r', Z, 15 * math.sin(2 * ph) * math.sin(math.pi * t))
        r('lowerarm_l', X, -14 * math.sin(math.pi * (t + .5)) ** 2)
    return idle, gait, greet, talk

for n in NAMES:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f'{src}/{n}.glb')
    ob = next(o for o in bpy.data.objects if o.type == 'MESH')
    v = np.array([tuple(ob.matrix_world @ x.co) for x in ob.data.vertices])
    B, robe, lower, h, cx, leg = bones_for(v)
    ad = bpy.data.armatures.new(n + '_skel'); arm = bpy.data.objects.new(n + '_rig', ad)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
    for bn, (hd, tl, par) in B.items():
        e = ad.edit_bones.new(bn); e.head, e.tail = hd, tl
        if par: e.parent = ad.edit_bones[par]; e.use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    names, keep, W = weights(v, B, robe, h, cx, leg, v[:, 2].min())
    groups = [ob.vertex_groups.new(name=x) for x in names]
    for i in range(len(v)):
        for k in range(4):
            if W[i, k] > .01: groups[keep[i, k]].add([i], float(W[i, k]), 'REPLACE')
    ob.parent = arm; md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = arm
    arm.animation_data_create(); bpy.context.scene.render.fps = FPS
    idle, gait, greet, talk = make(lower, robe, h)
    action(arm, 'Idle', 3.0, idle)
    action(arm, 'Walk', 1.1, gait(1.0, .012 * h, 3))
    action(arm, 'Run', .7, gait(1.5, .022 * h, 10))
    action(arm, 'Greet', 1.6, greet, 16)
    action(arm, 'Talk', 2.4, talk)
    bpy.ops.export_scene.gltf(filepath=f'{src}/{n}_rig.glb', export_format='GLB',
                              export_animations=True, export_animation_mode='NLA_TRACKS', export_skins=True)
    print('RIG', n, 'robe' if robe else 'legs', 'arms', {k: round(x) for k, x in lower.items()}, 'h', round(h, 2))
