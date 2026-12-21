# GPT 3D 인물 + 관절(56뼈)을 가져와 기존 게임 인물 설정에 맞춘다.
# 실행: blender -b --factory-startup --python tools/blender/gpt_adapt.py -- <new_dir> <old_dir> <out_dir> [role ...]
#   new_dir = gpt/reboot-character-rigs 최신 cast+candidates GLB (얼굴이 가면 아래 비어 있음)
#   old_dir = 같은 모델의 6cd72ca 판 (얼굴이 있음, 뼈 위치 같음)
# 하는 일: 가면 빼기 → 옛 얼굴 붙이기 → 설정에 없는 머리 소품 빼기 → 다른 모델 소품 옮기기 →
#          옷·머리·살 색 바꾸기 → 면 수 줄이기(가중치 유지) → 동작 나누기(Idle/Walk/Run/Greet/Talk) → GLB
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Quaternion, Euler

args = sys.argv[sys.argv.index('--') + 1:]
NEW, OLD, OUT = args[:3]
CFG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gpt_roles.json')))
ROLES = args[3:] or [k for k in CFG if not k.startswith('_')]
FPS = 24
TRI_TARGET = int(os.environ.get('TRI', 60000))         # 인물 한 명 삼각형 수 (노트북 내장 그래픽 기준)
SPIRIT_H = 2.2
EYE = {'643a24g', 'ff9d37e', 'ffe8c5e'}   # 눈동자(사람: 갈색 643a24g / 정령: 빛나는 ff9d37e), 눈 반짝임

def kind(m):
    nm = m.name.split('.')[0] if m else ''
    return 'hair' if nm.endswith('h') else 'skin' if nm.endswith('s') else 'feat' if len(nm) == 6 else 'other'

def lin(hexs):
    c = [int(hexs[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]

def lum(c): return .2126 * c[0] + .7152 * c[1] + .0722 * c[2] + 1e-5

def bsdf(m): return m.node_tree.nodes.get('Principled BSDF') if m and m.node_tree else None

def tint(mats, hexs):
    # 여러 재질을 한 색으로: 재질끼리 밝기 차이(머리카락 가닥 명암 등)는 유지
    mats = [m for m in mats if bsdf(m)]
    if not mats: return
    T = lin(hexs); cols = [list(bsdf(m).inputs['Base Color'].default_value[:3]) for m in mats]
    mean = sum(lum(c) for c in cols) / len(cols)
    for m, c in zip(mats, cols):
        k = max(.55, min(1.6, lum(c) / mean))
        bsdf(m).inputs['Base Color'].default_value = (*[min(1, t * k) for t in T], 1)

def islands(bm, faces):
    faces = set(faces); seen = set(); out = []
    for f in faces:
        if f in seen: continue
        stack = [f]; seen.add(f); isl = []
        while stack:
            g = stack.pop(); isl.append(g)
            for v in g.verts:
                for h in v.link_faces:
                    if h in faces and h not in seen: seen.add(h); stack.append(h)
        out.append(isl)
    return out

def delete_faces(o, pred):
    bm = bmesh.new(); bm.from_mesh(o.data)
    d = [f for f in bm.faces if pred(o.data.materials[f.material_index], f)]
    bmesh.ops.delete(bm, geom=d, context='FACES'); bm.to_mesh(o.data); bm.free(); return len(d)

def strip_islands(o, pick, keep_fn):
    # 머리 위 소품: 재질 덩어리(이어진 면) 단위로 판단해 반쪽만 남는 조각이 없게 한다
    bm = bmesh.new(); bm.from_mesh(o.data); mw = o.matrix_world
    cand = [f for f in bm.faces if not keep_fn(o.data.materials[f.material_index])]
    dele = []
    for isl in islands(bm, cand):
        if pick(isl, mw): dele += isl
    bmesh.ops.delete(bm, geom=dele, context='FACES'); bm.to_mesh(o.data); bm.free(); return len(dele)

def importer(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type == 'MESH' and (o.name.startswith('Icosphere') or '_Mask' in o.name):
            bpy.data.objects.remove(o)
    return [o for o in bpy.data.objects if o not in before]

def head_z(arm): return (arm.matrix_world @ arm.data.bones['Head'].head_local).z
def head_p(arm): return arm.matrix_world @ arm.data.bones['Head'].head_local

def to_head_only(o):
    for g in list(o.vertex_groups): o.vertex_groups.remove(g)
    g = o.vertex_groups.new(name='Head'); g.add(range(len(o.data.vertices)), 1.0, 'REPLACE')

def wipe(objs):
    for o in objs:
        d = o.data if o.type in ('MESH', 'ARMATURE') else None
        bpy.data.objects.remove(o)

def decimate(o, ratio):
    if ratio >= .99: return
    md = o.modifiers.new('dec', 'DECIMATE'); md.ratio = ratio; md.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_move_to_index(modifier='dec', index=0)
    bpy.ops.object.modifier_apply(modifier='dec')

def tris(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)

# ---------- 동작 ----------
def setact(arm, act):
    arm.animation_data.action = act
    if act is not None and act.slots and arm.animation_data.action_slot is None:
        arm.animation_data.action_slot = act.slots[0]
REST = None
def sample(arm, frame):
    bpy.context.scene.frame_set(int(frame)); f = frame - int(frame)
    a = {b.name: (b.location.copy(), b.rotation_quaternion.copy()) for b in arm.pose.bones}
    if f > 1e-4:
        bpy.context.scene.frame_set(int(frame) + 1)
        for b in arm.pose.bones:
            l, q = a[b.name]; a[b.name] = (l.lerp(b.location, f), q.slerp(b.rotation_quaternion, f))
    return a

def qpow(q, k):
    # 쉼 자세 기준 회전을 k배 (뛰기에서 팔다리 크게)
    ang = 2 * math.acos(max(-1, min(1, q.w)))
    if ang < 1e-5: return q.copy()
    ax = Vector((q.x, q.y, q.z)).normalized(); return Quaternion(ax, ang * k)

def bake(arm, name, n, fn, loop=True):
    for tr in arm.animation_data.nla_tracks: tr.mute = True
    poses = [fn((i % n if loop else i) / n) for i in range(n + 1)]
    act = bpy.data.actions.new(name); setact(arm, act)
    for i, pose in enumerate(poses):
        for b in arm.pose.bones:
            l, q = pose[b.name]; b.location = l; b.rotation_quaternion = q
            b.keyframe_insert('rotation_quaternion', frame=i + 1); b.keyframe_insert('location', frame=i + 1)
    act.use_fake_user = True
    arm.animation_data.action = None
    for tr in arm.animation_data.nla_tracks: tr.mute = False
    tr = arm.animation_data.nla_tracks.new(); tr.name = name; tr.strips.new(name, 1, act)

def add_rot(pose, bone, axis, deg):
    l, q = pose[bone]; pose[bone] = (l, q @ Quaternion(axis, math.radians(deg)))

def clips(arm, src):
    for tr in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(tr)   # 가져올 때 생긴 원본 트랙
    arm.animation_data.action = src
    cache = {}
    def S(fr):
        k = round(fr * 16) / 16
        if k not in cache: setact(arm, src); cache[k] = sample(arm, k)
        return {b: (l.copy(), q.copy()) for b, (l, q) in cache[k].items()}
    W0, W1 = 135, 163              # GPT 걷기 한 주기 (제자리 걸음)
    I0, I1 = 1, 24
    G0, G1 = 25, 72
    idle = lambda t: S(I0 + t * (I1 - I0))
    # 발 미끄러짐: GPT 걸음은 발이 땅에 붙은 동안 사인 곡선으로 움직여(처음·끝 느리고 가운데 빠름)
    # 몸이 일정한 속도로 가면 발이 미끄러진다. 시간을 다시 매겨 디딘 발이 일정한 속도로 뒤로 가게 한다.
    U = np.linspace(0, 1, 113); Y = []
    for u in U:
        setact(arm, src); bpy.context.scene.frame_set(int(W0 + u * (W1 - W0)), subframe=(W0 + u * (W1 - W0)) % 1)
        Y.append((arm.matrix_world @ arm.pose.bones['Foot.L'].head).y)
    Y = np.array(Y); i0, i1 = int(Y.argmin()), int(Y.argmax())
    def inv(t):
        # t∈[0,1) → u: [u_min, u_max] 구간은 y가 직선으로 오르고, 나머지는 직선으로 내린다
        span = (i1 - i0) % 112; a, b = (i0, i0 + span)
        idx = np.arange(a, b + 1) % 112 if t < .5 else np.arange(b, a + 112 + 1) % 112
        ys = Y[idx]; tt = (t * 2) % 1
        target = ys[0] + (ys[-1] - ys[0]) * tt
        j = np.searchsorted(ys if ys[-1] > ys[0] else -ys, target if ys[-1] > ys[0] else -target)
        j = min(max(j, 1), len(ys) - 1); y0, y1 = ys[j - 1], ys[j]
        fr = 0 if y1 == y0 else (target - y0) / (y1 - y0)
        uu = (idx[j - 1] + fr * (((idx[j] - idx[j - 1]) % 112) or 0)) / 112
        return uu % 1
    def walk(t, k=1.15):
        # GPT 걸음은 보폭이 짧아 게임 속도(0.7~1.2 m/s)에서 빨리 감기처럼 보이므로 다리·팔을 1.15배로
        u = inv(t)
        p = S(W0 + u * (W1 - W0))
        for b in ('Thigh.L', 'Thigh.R', 'Shin.L', 'Shin.R', 'UpperArm.L', 'UpperArm.R', 'Foot.L', 'Foot.R'):
            l, q = p[b]; p[b] = (l, qpow(q, k))
        return p
    def run(t):
        p = walk(t, 1.0)
        for b in ('Thigh.L', 'Thigh.R', 'Shin.L', 'Shin.R', 'UpperArm.L', 'UpperArm.R', 'Forearm.L', 'Forearm.R', 'Foot.L', 'Foot.R'):
            l, q = p[b]; p[b] = (l, qpow(q, 1.4))
        add_rot(p, 'Spine', (1, 0, 0), 7); add_rot(p, 'Chest', (1, 0, 0), 4)
        l, q = p['Pelvis']; p['Pelvis'] = (l * 1.5, q)
        return p
    def greet(t):
        return S(G0 + t * (G1 - G0))
    def talk(t):
        p = idle((t * 2) % 1)
        s = math.sin(t * 2 * math.pi * 3)
        add_rot(p, 'Head', (1, 0, 0), 3.5 * s); add_rot(p, 'Neck', (0, 0, 1), 4 * math.sin(t * 2 * math.pi))
        g = .5 - .5 * math.cos(t * 2 * math.pi * 2)
        add_rot(p, 'Forearm.R', (1, 0, 0), -18 * g); add_rot(p, 'Hand.R', (0, 0, 1), 10 * g)
        return p
    for b in arm.pose.bones: b.rotation_mode = 'QUATERNION'
    bake(arm, 'Idle', I1 - I0, idle)
    bake(arm, 'Walk', W1 - W0, walk)
    bake(arm, 'Run', 17, run)
    bake(arm, 'Greet', G1 - G0, greet, loop=False)
    bake(arm, 'Talk', 58, talk)
    return (W1 - W0) / FPS

def stride_speed(arm, clip, n):
    # 걷기 중 발이 땅에 붙어 있을 때 뒤로 가는 속도 = 앞으로 걸어야 할 속도 (발 미끄러짐 방지)
    act = bpy.data.actions[clip]
    for tr in arm.animation_data.nla_tracks: tr.mute = True
    setact(arm, act)
    vs = []
    for foot in ('Foot.L', 'Foot.R'):
        pts = []
        for f in range(1, n + 1):
            bpy.context.scene.frame_set(f)
            pts.append(arm.matrix_world @ arm.pose.bones[foot].head)
        zmin = min(p.z for p in pts); seg = []
        # 반복 경계에 걸친 디딤 구간이 둘로 쪼개지지 않게 가장 높이 든 장면부터 시작해 한 바퀴 돈다
        k0 = max(range(len(pts) - 1), key=lambda i: pts[i].z); ring = pts[k0:-1] + pts[:k0]
        # 발이 땅에 붙은 구간마다 앞뒤 위치를 직선으로 맞춰 그 기울기(뒤로 가는 속도)를 쓴다
        # 디딘 발 = 땅 가까이(3 cm)에서 뒤로(+Y) 가는 장면 (검사 gpt_check.py와 같은 기준)
        for i, p in enumerate(ring + [None]):
            if p is not None and i + 1 < len(ring) and p.z < zmin + .03 and ring[i + 1].y > p.y:
                seg.append((i / FPS, p.y)); continue
            if len(seg) >= 4:
                t = np.array([x for x, _ in seg]); y = np.array([y for _, y in seg])
                vs.append(abs(np.polyfit(t, y, 1)[0]))
            seg = []
    arm.animation_data.action = None
    for tr in arm.animation_data.nla_tracks: tr.mute = False
    return float(np.median(vs)) if vs else .8

# ---------- 치마·겉옷 가중치 ----------
def seg_dist(p, a, b):
    ab = b - a; t = max(0, min(1, (p - a).dot(ab) / ab.length_squared)); return (a + ab * t - p).length

def getw(o):
    gname = {vg.index: vg.name for vg in o.vertex_groups}
    return [{gname[g.group]: g.weight for g in v.groups if g.weight > 1e-4} for v in o.data.vertices]

def putw(o, W, idx):
    for i in idx:
        v = o.data.vertices[i]
        for gi in [ge.group for ge in v.groups]: o.vertex_groups[gi].remove([i])   # 지우기 전에 번호만 모아 둔다
        tot = sum(W[i].values()) or 1
        for nm, w in W[i].items():
            if w / tot > 1e-3:
                if nm not in o.vertex_groups: o.vertex_groups.new(name=nm)
                o.vertex_groups[nm].add([i], w / tot, 'REPLACE')

def space_smooth(P, W, idx, r, iters=2):
    # 위치 기준으로 섞는다: 겹쳐 붙은 천(장식 띠·안감·겉감)은 이어져 있지 않아도 같은 가중치를 받아 서로 벌어지지 않는다
    from mathutils import kdtree
    kd = kdtree.KDTree(len(P))
    for i, p in enumerate(P): kd.insert(p, i)
    kd.balance()
    for _ in range(iters):
        new = {}
        for i in idx:
            acc = {}; tw = 0
            for co, j, d in kd.find_range(P[i], r):
                g = math.exp(-(d / (r * .5)) ** 2); tw += g
                for nm, w in W[j].items(): acc[nm] = acc.get(nm, 0) + w * g
            new[i] = {nm: w / tw for nm, w in acc.items()}
        for i in idx: W[i] = new[i]

def vislands(me):
    par = list(range(len(me.vertices)))
    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for e in me.edges:
        a, b = find(e.vertices[0]), find(e.vertices[1])
        if a != b: par[a] = b
    out = {}
    for i in range(len(me.vertices)): out.setdefault(find(i), []).append(i)
    return list(out.values())

def fix_weights(o, arm, k=.5, half=.10):
    # GPT 겉옷은 두 다리 사이(앞뒤 트임, 안감)가 한쪽 허벅지·정강이를 100% 따라가서
    # 걸을 때 다리 사이 천이 2~19배 늘어나고 뒤 트임 안감이 다리 사이로 처진다.
    # 다리 사이(좌우 가운데 ±half m, 두 다리 축에서 떨어진 곳)만 골반 + 두 허벅지 평균으로 바꾼다. 가운데에서 멀수록 원래 가중치.
    B = lambda n: arm.matrix_world @ arm.data.bones[n].head_local
    legs = {s: (B(f'Thigh.{s}'), B(f'Foot.{s}')) for s in 'LR'}
    pz = B('Pelvis').z + .02; fz = max(B('Foot.L').z, B('Foot.R').z) + .14
    cx = (B('Thigh.L').x + B('Thigh.R').x) / 2
    mw = o.matrix_world; P = [mw @ v.co for v in o.data.vertices]; W = getw(o); idx = []
    # 다리 축에서 떨어진 자락(앞·뒤·옆)은 정강이를 따라가지 않는다: 정강이·발 가중치를 같은 쪽 허벅지로 (8→13 cm 사이 서서히)
    # 바지·각반은 넓어도 정강이를 따라가야 하므로 뺀다: 이어진 천 조각 중 무릎 아래에서 다리 축 7.5 cm 안에 닿는 곳이 있으면 바지
    kz = min(B('Shin.L').z, B('Shin.R').z) - .05
    skirt_v = set()
    for isl in vislands(o.data):
        if not any(P[i].z < kz and min(seg_dist(P[i], *legs['L']), seg_dist(P[i], *legs['R'])) < .075 for i in isl):
            skirt_v.update(isl)
    for i, p in enumerate(P):
        if not (fz < p.z < pz) or i not in skirt_v: continue
        for sd in 'LR':
            f = min(1, max(0, (seg_dist(p, *legs[sd]) - .08) / .05))
            w = W[i]; mv = 0
            for nm in (f'Shin.{sd}', f'Foot.{sd}', f'Toe.{sd}'):
                if nm in w: mv += w[nm] * f; w[nm] *= (1 - f)
            if mv: w[f'Thigh.{sd}'] = w.get(f'Thigh.{sd}', 0) + mv; idx.append(i)
    for i, p in enumerate(P):
        if not (fz < p.z < pz) or i not in skirt_v: continue
        dx = abs(p.x - cx)
        if dx > half: continue
        dmin = min(seg_dist(p, *legs['L']), seg_dist(p, *legs['R']))
        f = (1 - dx / half) ** 1.5 * min(1, max(0, (dmin - .05) / .05)) * min(1, (pz - p.z) / .08)
        if f <= 0: continue
        new = {'Pelvis': 1 - k, 'Thigh.L': k / 2, 'Thigh.R': k / 2}
        W[i] = {nm: (1 - f) * W[i].get(nm, 0) + f * new.get(nm, 0) for nm in set(W[i]) | set(new)}
        idx.append(i)
    # 무릎: 바지(다리 축 가까이)의 무릎 앞뒤 10 cm 안만 허벅지↔정강이 가중치를 위치 기준으로 섞어 접힘·찢어짐을 줄인다
    knee = []
    for s in 'LR':
        c = B(f'Shin.{s}')
        knee += [i for i, p in enumerate(P) if (p - c).length < .11 and seg_dist(p, *legs[s]) < .11]
    if os.environ.get('KNEE'): space_smooth(P, W, sorted(set(knee)), .035, 2)
    else: knee = []
    idx = sorted(set(idx) | set(knee)); putw(o, W, idx)
    return len(idx)

# ---------- 인물 하나 ----------
def build(role):
    c = CFG[role]; n = c['base']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # 1) 옛 판 얼굴 (살·눈·눈썹·입)
    old = importer(f'{OLD}/{n}.glb')
    oldP = [o for o in old if o.name.endswith('_Portrait')][0]
    ohz = head_z([o for o in old if o.type == 'ARMATURE'][0])
    delete_faces(oldP, lambda m, f: not (kind(m) in ('skin', 'feat') or
                 (m and m.name.split('.')[0] in EYE and (oldP.matrix_world @ f.calc_center_median()).z > ohz + .03)))
    for md in list(oldP.modifiers): oldP.modifiers.remove(md)
    mw = oldP.matrix_world.copy(); oldP.parent = None; oldP.matrix_world = mw
    wipe([o for o in old if o is not oldP]); oldP.name = 'FACE'
    # 2) 새 판 몸
    new = importer(f'{NEW}/{n}.glb')
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    src = arm.animation_data.action
    P = [o for o in new if o.name.endswith('_Portrait')][0]
    Wd = [o for o in new if o.name.endswith('_Wardrobe')][0]
    hz = head_z(arm)
    delete_faces(P, lambda m, f: kind(m) in ('skin', 'feat') and (P.matrix_world @ f.calc_center_median()).z > hz - .01)
    keep = set(c.get('keep', [])) | {'17141ac'}
    thr = hz + c.get('strip_above', .1)
    nstrip = strip_islands(P, lambda isl, mw: max((mw @ v.co).z for f in isl for v in f.verts) > thr,
                           lambda m: kind(m) in ('hair', 'skin', 'feat') or (m and m.name.split('.')[0] in keep))
    # 3) 다른 모델 머리 소품
    parts = []
    for pr in c.get('props', []):
        don = importer(f'{NEW}/{pr["from"]}.glb')
        darm = [o for o in don if o.type == 'ARMATURE'][0]; dP = [o for o in don if o.name.endswith('_Portrait')][0]
        dz = head_z(darm) + pr.get('above', .1); want = set(pr['mats'])
        delete_faces(dP, lambda m, f: m.name.split('.')[0] not in want)
        strip_islands(dP, lambda isl, mw: max((mw @ v.co).z for f in isl for v in f.verts) < dz, lambda m: False)
        off = head_p(arm) - head_p(darm); s = pr.get('scale', 1.0); hp = head_p(darm)
        for md in list(dP.modifiers): dP.modifiers.remove(md)
        mwd = dP.matrix_world.copy(); dP.parent = None; dP.matrix_world = mwd
        bpy.context.view_layer.objects.active = dP; dP.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); dP.select_set(False)
        for v in dP.data.vertices: v.co = hp + (v.co - hp) * s + off
        newmats = []
        for i, m in enumerate(dP.data.materials):
            m2 = m.copy(); m2.name = 'prop_' + m.name.split('.')[0]; dP.data.materials[i] = m2; newmats.append(m2)
        tint(newmats, pr['color'])
        to_head_only(dP); parts.append(dP)
        wipe([o for o in don if o is not dP])
    # 4) 색
    mats = {m for o in (P, Wd, oldP) for m in o.data.materials if m}
    base = lambda m: m.name.split('.')[0]
    if 'hair' in c: tint([m for m in mats if kind(m) == 'hair'], c['hair'])
    if 'skin' in c:
        tint([m for m in mats if kind(m) == 'skin'], c['skin'])
    cloth = {}
    for p in Wd.data.polygons:
        m = Wd.data.materials[p.material_index]
        if m and base(m).endswith('c') and base(m) not in ('332326c', 'dbc7a2c'): cloth[m] = cloth.get(m, 0) + 1
    rank = sorted(cloth, key=lambda m: -cloth[m])
    for i, key in enumerate(('coat', 'under', 'trim')):
        if i < len(rank) and key in c: tint([rank[i]], c[key])
    if 'trim' in c and len(rank) > 3: tint(rank[3:], c['trim'])
    if 'inner' in c: tint([m for m in mats if base(m) == 'dbc7a2c'], c['inner'])
    if c.get('eyes') == 'human':   # 사람 인물(연·윤·무·소리)은 검은 흰자·빛나는 눈동자 대신 사람 눈
        for m in mats:
            b = base(m)
            if b == '211723': tint([m], 'f6e7d7')
            if b == 'ff9d37e':
                tint([m], '3a2618'); bs = bsdf(m)
                if bs and 'Emission Strength' in bs.inputs: bs.inputs['Emission Strength'].default_value = 0
    if 'metal' in c: tint([m for m in mats if base(m).endswith('m') and base(m) != 'e7b660m'], c['metal'])
    # 5) 면 수 줄이기 → 합치기
    total = tris(P) + tris(Wd) + tris(oldP) + sum(tris(o) for o in parts)
    r = min(1, TRI_TARGET / total)
    decimate(oldP, min(1, r * 1.8)); decimate(P, r * .9); decimate(Wd, r)
    for o in parts: decimate(o, min(1, r * 1.5))
    bpy.ops.object.select_all(action='DESELECT')
    for o in [oldP] + parts:
        o.select_set(True)
    P.select_set(True); bpy.context.view_layer.objects.active = P; bpy.ops.object.join()
    P.name = role + '_Head'; Wd.name = role + '_Body'; arm.name = role
    nsk = fix_weights(Wd, arm, **c.get('skirt', {})) if not os.environ.get('NOFIX') else 0
    # 6) 동작
    cyc = clips(arm, src)
    bpy.data.actions.remove(src)
    # 7) 정령은 2.2 m
    zs = [(o.matrix_world @ Vector(b)).z for o in (P, Wd) for b in o.bound_box]
    h = max(zs) - min(zs); s = SPIRIT_H / h if c.get('spirit') else 1.0
    arm.scale = (s, s, s)
    bpy.context.view_layer.update()
    v = stride_speed(arm, 'Walk', 29); rv = stride_speed(arm, 'Run', 18)
    sc = bpy.context.scene; sc['walkV'] = round(v, 3); sc['runV'] = round(rv, 3); sc['height'] = round(h * s, 3)
    sc['tris'] = tris(P) + tris(Wd); sc['source'] = f'gpt/reboot-character-rigs {n}'
    print(f'ROLE {role} base={n} stripped={nstrip} skirt={nsk} tris={sc["tris"]} h={h*s:.2f} walkV={v:.3f} runV={rv:.3f}')
    bpy.ops.export_scene.gltf(filepath=f'{OUT}/{role}.glb', export_format='GLB', export_extras=True,
                              export_animations=True, export_animation_mode='NLA_TRACKS', export_skins=True,
                              export_draco_mesh_compression_enable=False, export_yup=True)

os.makedirs(OUT, exist_ok=True)
for r in ROLES: build(r)
