# 인물 GLB 검증: 모든 동작의 모든 장면에서 찢어짐·늘어짐·면 뒤집힘·관절 꺾임·반복 끊김·발 미끄러짐을 잰다.
# 실행: blender -b --factory-startup --python tools/blender/gpt_check.py -- <glb_dir> <report.json> [role ...]
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
DIR, REPORT = args[:2]
ROLES = args[2:] or sorted(f[:-4] for f in os.listdir(DIR) if f.endswith('.glb'))
FPS = 24
LIM = dict(stretch=1.35, pinch=0.6, flip=0.0, knee_max=150, elbow_max=150, pop_deg=3.0, slide_cm=4.0, abs_m=.005)

def setact(arm, act):
    ad = arm.animation_data or arm.animation_data_create()
    for tr in ad.nla_tracks: tr.mute = True
    ad.action = act
    if act.slots: ad.action_slot = act.slots[0]

def verts(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh()
    a = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', a); e.to_mesh_clear()
    return a.reshape(-1, 3)

def tri_normals(v, tri):
    n = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
    l = np.linalg.norm(n, axis=1, keepdims=True); return n / np.maximum(l, 1e-12), l[:, 0]

def bone_rot(arm, names):
    # 각 뼈의 쉼→현재 회전 (면 방향 비교용)
    return np.array([np.array((arm.pose.bones[b].matrix @ arm.data.bones[b].matrix_local.inverted()).to_3x3()) for b in names])

def check(role):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f'{DIR}/{role}.glb')
    sc = bpy.context.scene
    arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    walkV = sc.get('walkV') or 0; runV = sc.get('runV') or 0
    names = [b.name for b in arm.data.bones]
    # 쉼 자세 기준
    arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
    base = {}
    for o in meshes:
        me = o.data
        e = np.empty(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2)
        me.calc_loop_triangles()
        t = np.empty(len(me.loop_triangles) * 3, dtype=np.int64); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3)
        v = verts(o); L0 = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1)
        n0, a0 = tri_normals(v, t)
        # 꼭짓점마다 가장 큰 가중치 뼈
        gi = {g.index: g.name for g in o.vertex_groups}
        top = np.zeros(len(me.vertices), dtype=np.int64)
        for vx in me.vertices:
            if vx.groups:
                g = max(vx.groups, key=lambda g: g.weight); top[vx.index] = names.index(gi[g.group]) if gi[g.group] in names else 0
        ok = (L0 > 3e-3)   # 면 수 줄이기로 생긴 1~2 mm 짧은 변은 비율이 흔들려서 뺀다
        good = a0 > 1e-8   # 넓이 0인 면은 방향 없음
        base[o.name] = (e[ok], L0[ok], t[good], n0[good], top[t[good][:, 0]])
    arm.data.pose_position = 'POSE'
    out = {'walkV': walkV, 'runV': runV, 'clips': {}}
    acts = [a for a in bpy.data.actions]
    for act in acts:
        setact(arm, act)
        f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
        R = dict(frames=f1 - f0 + 1, stretch_max=0, stretch_p999=0, pinch_min=9, bad_edges=0, flipped=0,
                 knee_max=0, knee_backward=0, elbow_max=0, elbow_backward=0)
        feet = {'Foot.L': [], 'Foot.R': []}; first = last = None
        for f in range(f0, f1 + 1):
            sc.frame_set(f)
            rot = bone_rot(arm, names)
            for o in meshes:
                e, L0, t, n0, top = base[o.name]
                v = verts(o)
                L = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1); r = L / L0
                vis = np.abs(L - L0) > LIM['abs_m']          # 눈에 보일 만큼(5 mm 넘게) 변한 변만 판정
                r = np.where(vis, r, 1.0)
                R['stretch_max'] = max(R['stretch_max'], float(r.max())); R['pinch_min'] = min(R['pinch_min'], float(r.min()))
                R['stretch_p999'] = max(R['stretch_p999'], float(np.quantile(r, .999)))
                R['bad_edges'] = max(R['bad_edges'], int(((r > LIM['stretch']) | (r < LIM['pinch'])).sum()))
                n1, a1 = tri_normals(v, t)
                want = np.einsum('kij,kj->ki', rot[top], n0)
                R['flipped'] = max(R['flipped'], int(((np.einsum('ki,ki->k', n1, want) < LIM['flip']) & (a1 > 1e-8)).sum()))
            P = lambda b, tail=False: arm.matrix_world @ (arm.pose.bones[b].tail if tail else arm.pose.bones[b].head)
            for s in ('L', 'R'):
                hip, knee, ank = P(f'Thigh.{s}'), P(f'Shin.{s}'), P(f'Foot.{s}')
                ang = math.degrees((knee - hip).angle(ank - knee, 0)); R['knee_max'] = max(R['knee_max'], ang)
                # 무릎은 앞(-Y)으로 굽어야 한다: 엉덩이-발목 선보다 무릎이 뒤(+Y)면 역관절
                k = (knee - hip).dot((ank - hip).normalized()); line = hip + (ank - hip).normalized() * k
                if ang > 8 and knee.y - line.y > .015: R['knee_backward'] += 1
                sh, el, wr = P(f'UpperArm.{s}'), P(f'Forearm.{s}'), P(f'Hand.{s}')
                ang = math.degrees((el - sh).angle(wr - el, 0)); R['elbow_max'] = max(R['elbow_max'], ang)
                # 팔꿈치는 뒤(+Y)나 바깥으로 굽고 손이 앞·안으로 온다: 팔꿈치가 어깨-손목 선보다 앞(-Y)이면 역관절
                k = (el - sh).dot((wr - sh).normalized()); line = sh + (wr - sh).normalized() * k
                if ang > 12 and line.y - el.y > .02: R['elbow_backward'] += 1
                feet[f'Foot.{s}'].append(P(f'Foot.{s}'))
            pose = {b.name: b.matrix_basis.to_quaternion() for b in arm.pose.bones}
            if f == f0: first = pose
            last = pose
        R['loop_pop_deg'] = max(math.degrees(first[b].rotation_difference(last[b]).angle) for b in first)
        v = walkV if act.name.startswith('Walk') else runV if act.name.startswith('Run') else 0
        if v:
            slide = 0
            for pts in feet.values():
                zmin = min(p.z for p in pts); seg = []
                # 디딘 발 = 땅 가까이(3 cm)에서 뒤로(+Y) 가는 장면
                for i, p in enumerate(pts + [None]):
                    if p is not None and i + 1 < len(pts) and p.z < zmin + .03 and pts[i + 1].y > p.y:
                        seg.append(p.y - v * i / FPS); continue
                    if len(seg) > 1: slide = max(slide, max(seg) - min(seg))
                    seg = []
            R['slide_cm'] = round(slide * 100, 1)
        R = {k: (round(x, 3) if isinstance(x, float) else x) for k, x in R.items()}
        R['ok'] = (R['stretch_max'] <= LIM['stretch'] and R['pinch_min'] >= LIM['pinch'] and R['flipped'] == 0 and
                   R['knee_max'] <= LIM['knee_max'] and R['elbow_max'] <= LIM['elbow_max'] and R['knee_backward'] == 0 and
                   R['elbow_backward'] == 0 and (act.name.startswith('Greet') or R['loop_pop_deg'] <= LIM['pop_deg']) and
                   R.get('slide_cm', 0) <= LIM['slide_cm'])
        out['clips'][act.name] = R
        print('CHK', role, act.name, json.dumps(R))
    return out

rep = {'limits': LIM}
for r in ROLES: rep[r] = check(r)
json.dump(rep, open(REPORT, 'w'), indent=1, ensure_ascii=False)
