# GPT 3면도(앞/옆/뒤)로 인물 3D 모델을 만든다 (hull.py 개선판, 2026-12-17 민서: "평면 이어붙인 모델").
# 바뀐 점
#  1) 모양: 해상도 256, 위아래로 더 부드럽게(층층이 계단 진 줄무늬 없앰), 표면 다듬기.
#  2) 그림: 면마다 그림 한 장을 고르던 방식(이음매·늘어짐) 대신, 표면 한 점마다 앞·뒤·양옆 그림 중
#     실제로 그 점이 보이는 그림만 골라 각도에 따라 섞어 한 장의 텍스처로 굽는다 (가려진 곳은 주변 색으로 채움).
# 실행: blender -b --factory-startup --python tools/blender/hull2.py -- <turnaround_dir> <out_dir> [name ...]
import sys; sys.path.append('/home/user/pylib')
import bpy, os, math, numpy as np
from PIL import Image
from scipy import ndimage as nd
from skimage import measure

H = {'player': 1.6, 'sori': 1.4, 'clerk': 1.75, 'boat': 2.2, 'keeper': 1.6, 'reed': 2.0, 'petal': 1.75, 'stone': 1.5, 'soot': 1.35,
     'fold': 1.85, 'spring': 4.5, 'summer': 4.5, 'autumn': 4.8, 'winter': 5.0}
RES = 256          # 키 방향 복셀 수
TRIS = 36000
T = 2048           # 텍스처 크기

def load(path):
    im = Image.open(path).convert('RGBA'); a = np.asarray(im).astype(float)
    alpha = a[..., 3] > 127
    if alpha.all(): alpha = (a[..., :3].min(-1) < 235)
    alpha = nd.binary_opening(alpha, np.ones((5, 1), bool))   # 그림 옆 가는 가로 안내선 지우기
    raw = nd.binary_erosion(alpha, iterations=4)                                          # 그림이 실제로 있는 곳 (팔과 몸 사이 흰 틈은 제외)
    alpha = nd.binary_closing(nd.binary_fill_holes(alpha), iterations=2)
    lab, n = nd.label(alpha)
    if n > 1: alpha = lab == (np.argmax(nd.sum(alpha, lab, range(1, n + 1))) + 1)
    ys, xs = np.nonzero(alpha)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgb = np.asarray(im.convert('RGB')).astype(np.float32) / 255
    return np.dstack([rgb, raw])[y0:y1, x0:x1], alpha[y0:y1, x0:x1]

def segs(row):
    d = np.diff(np.concatenate([[0], row.astype(np.int8), [0]]))
    return list(zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]))

def rounded(F, S):
    """줄마다 앞 구간(x)과 옆 구간(y)으로 타원 단면. 몸통은 옆 두께 그대로, 팔다리는 폭만큼 둥글게."""
    Z, X = F.shape; Y = S.shape[1]; occ = np.zeros((Z, X, Y), bool)
    xs = np.arange(X)[:, None] + .5; ys = np.arange(Y)[None, :] + .5
    for z in range(Z):
        sx, sy = segs(F[z]), segs(S[z])
        if not sx or not sy: continue
        for y0, y1 in sy:
            cy, ry = (y0 + y1) / 2, (y1 - y0) / 2
            for x0, x1 in sx:
                cx, rx = (x0 + x1) / 2, (x1 - x0) / 2
                r2 = ry if x0 <= X / 2 <= x1 else min(ry, max(rx, 2.5))
                dy = np.abs(ys - cy) / max(r2, .5)
                if z > .8 * Z and x0 <= X / 2 <= x1:   # 머리: 앞쪽(얼굴)은 좁게, 옆머리는 귀 쪽(가운데 깊이)에 오게
                    dy = np.where(ys < cy, dy ** 1.25, dy ** 2)
                else: dy = dy ** 2
                occ[z] |= ((xs - cx) / max(rx, .5)) ** 2 + dy <= 1.
    lab, n = nd.label(occ)
    if n > 1: occ = lab == (np.argmax(nd.sum(occ, lab, range(1, n + 1))) + 1)
    return occ

def raster(P2, D, tris, W, Hh, attrs=None):
    """정사영 래스터라이즈: P2 (n,2) 화면 좌표(픽셀), D (n,) 깊이(작을수록 앞). 깊이 버퍼를 돌려준다."""
    zb = np.full((Hh, W), np.inf, np.float32)
    for t in tris:
        p = P2[t]; d = D[t]
        x0, y0 = np.floor(p.min(0)).astype(int); x1, y1 = np.ceil(p.max(0)).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W - 1), min(y1, Hh - 1)
        if x1 < x0 or y1 < y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        (ax, ay), (bx, by), (cx, cy) = p
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9: continue
        l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        l3 = 1 - l1 - l2
        ins = (l1 >= -1e-4) & (l2 >= -1e-4) & (l3 >= -1e-4)
        if not ins.any(): continue
        z = l1 * d[0] + l2 * d[1] + l3 * d[2]
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        upd = ins & (z < sub); sub[upd] = z[upd]
    return zb

def bake(verts, norms, tris, uvs, views, h, hw, hs):
    """텍스처의 각 점(텍셀)에 그 점의 3D 위치·방향을 구해, 보이는 그림들의 색을 각도로 섞는다."""
    pos = np.zeros((T, T, 3), np.float32); nrm = np.zeros((T, T, 3), np.float32); have = np.zeros((T, T), bool)
    UVp = uvs * T
    for ti, t in enumerate(tris):
        p = UVp[ti]
        x0, y0 = np.floor(p.min(0)).astype(int); x1, y1 = np.ceil(p.max(0)).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, T - 1), min(y1, T - 1)
        if x1 < x0 or y1 < y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        (ax, ay), (bx, by), (cx, cy) = p
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12: continue
        l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        l3 = 1 - l1 - l2
        ins = (l1 >= -1e-3) & (l2 >= -1e-3) & (l3 >= -1e-3)
        if not ins.any(): continue
        L = np.stack([l1[ins], l2[ins], l3[ins]], 1)
        yy, xx = np.nonzero(ins); yy += y0; xx += x0
        pos[yy, xx] = L @ verts[t]; nn = L @ norms[t]; nrm[yy, xx] = nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-6)
        have[yy, xx] = True
    acc = np.zeros((T, T, 3), np.float32); wsum = np.zeros((T, T), np.float32)
    P = pos[have]; N = nrm[have]; samples = []
    for img, mask, dirv, proj in views:
        Hi, Wi = mask.shape
        u, v, dep = proj(P)                       # 0~1, 0~1, 깊이(작을수록 그 그림 쪽)
        px = np.clip(u * Wi, 0, Wi - 1).astype(int); py = np.clip((1 - v) * Hi, 0, Hi - 1).astype(int)
        # 그 그림에서 보이는지: 모델을 그 방향으로 래스터라이즈한 깊이와 비교
        uu, vv, dd = proj(verts)
        zb = raster(np.stack([uu * Wi, (1 - vv) * Hi], 1), dd, tris, Wi, Hi)
        zb = nd.minimum_filter(zb, 3)
        vis = dep <= zb[py, px] + 2.5 * h / RES
        # 머리(키 80% 위)는 옆 그림을 쓰지 않는다: 옆얼굴이 볼에 겹쳐 얼굴이 둘로 보이는 것 방지 (옆머리는 앞·뒤 그림 가장자리로)
        head = np.clip((P[:, 2] / h - .77) / .05, 0, 1)
        if dirv[1]: w = np.clip(N @ dirv, 0, 1) ** (8 - 6 * head) * 1.6
        else:   # 머리 옆: 얼굴이 있는 앞쪽 절반은 앞 그림, 뒤쪽 절반(귀 뒤·머리카락)은 옆 그림
            hy = P[P[:, 2] > .8 * h, 1]; yc = (hy.min() + hy.max()) / 2 if len(hy) else 0.
            back = np.clip((P[:, 1] - yc) / (.03 * h) + .5, 0, 1)
            dark = np.clip((.42 - img[py, px, :3].max(1)) / .12, 0, 1) * np.clip(1 - np.abs(N[:, 1]) / .35, 0, 1)   # 볼(비스듬한 면)은 앞 그림 그대로   # 옆 그림에서 머리카락(어두운 곳)은 앞쪽 절반에도 씀
            w = np.clip(N @ dirv, 0, 1) ** 8 * (1 - head + head * np.maximum(back, dark))
        nowhite = 1 - head * (img[py, px, :3].min(1) > .88)          # 머리 쪽: 머리카락 사이로 보이는 흰 바탕은 쓰지 않음
        w = w * vis * img[py, px, 3] * nowhite   # 날카롭게 섞어 겹친 얼굴(이중상) 방지, 앞·뒤 그림 우선
        c = img[py, px, :3]
        sv = vis * img[py, px, 3] * (c.min(1) < .88)
        samples.append((w, c, sv, head))
    for w, c, _, _ in samples:
        a = acc[have]; a += c * w[:, None]; acc[have] = a
        ws = wsum[have]; ws += w; wsum[have] = ws
    ok = wsum > 1e-4
    out = np.zeros((T, T, 3), np.float32); out[ok] = acc[ok] / wsum[ok][:, None]
    idx = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True)   # 안 보인 곳·이음 틈 = 가까운 색
    out = out[idx[0], idx[1]]
    return out

def build(name, tdir, out):
    fi, fm = load(f'{tdir}/{name}_front.png'); si, smk = load(f'{tdir}/{name}_side.png'); bi, bm = load(f'{tdir}/{name}_back.png')
    bi, bm = bi[:, ::-1], bm[:, ::-1]                 # 뒤 그림을 앞과 같은 좌우로
    h = H.get(name, 1.7); vox = h / RES
    def grid(mask, cols):
        im = Image.fromarray(mask.astype(np.uint8) * 255).resize((cols, RES), Image.BILINEAR)
        return np.asarray(im)[::-1] > 127
    fw = max(2, round(fm.shape[1] * RES / fm.shape[0])); sw = max(2, round(smk.shape[1] * RES / smk.shape[0]))
    F = grid(fm, fw) & grid(bm, fw); S = grid(smk, sw)
    # 옅은 옷자락에 생긴 작은 틈 메우기 (줄마다 끊겼다 붙었다 하면 층층 줄무늬가 생김)
    st = np.ones((5, 7), bool); F = nd.binary_closing(np.pad(F, 8), st)[8:-8, 8:-8]; S = nd.binary_closing(np.pad(S, 8), st)[8:-8, 8:-8]
    # 옆모습의 물결 머리카락이 몸 전체를 층층이 출렁이게 하지 않도록 옆 윤곽은 위아래로 고르게
    S = nd.gaussian_filter(np.pad(S, 8).astype(float), (6, .5))[8:-8, 8:-8] > .5
    occ = rounded(F, S)
    # 머리카락 따로: 얼굴 양옆으로 늘어진 머리카락이 볼 앞을 채우지 않게,
    # 머리 줄에서는 얼굴(가운데 살색 구간) 폭으로 몸을 만들고, 옆머리는 앞 그림·옆 그림 모두 머리카락인 곳(귀 옆·뒤)에만 둔다
    hairF = grid(((fi[..., :3].max(-1) < .40) & (fi[..., 3] > 0)) | ~fm, fw) & F
    hairS = grid(((si[..., :3].max(-1) < .40) & (si[..., 3] > 0)), sw) & S
    Fb = F.copy(); Z = F.shape[0]; z0 = int(.74 * Z); c = fw // 2
    for z in range(z0, Z):
        row = F[z] & ~hairF[z]
        if not row[max(c - 1, 0):c + 2].any(): continue           # 정수리 등 얼굴이 없는 줄은 그대로
        lab, _ = nd.label(row); k = lab[max(c - 1, 0):c + 2].max()
        Fb[z] = lab == k
    if (Fb != F).sum() > .002 * F.size:
        body = rounded(Fb, S)
        hair3 = hairF[:, :, None] & hairS[:, None, :]
        occ[z0:] = body[z0:] | (occ[z0:] & hair3[z0:])
        lab, n = nd.label(occ)
        if n > 1: occ = lab == (np.argmax(nd.sum(occ, lab, range(1, n + 1))) + 1)
        print('HAIR', name, int((Fb != F).sum()))
    occ = np.pad(occ, 4)
    d = nd.distance_transform_edt(occ) - nd.distance_transform_edt(~occ)
    d = nd.gaussian_filter(d, (4.0, 1.7, 1.7))        # 위아래로 더 부드럽게: 층층 줄무늬 없앰
    v, f, _, _ = measure.marching_cubes(d, .3)
    z, x, y = (v[:, 0] - 4) * vox, (v[:, 1] - 4 - fw / 2) * vox, (v[:, 2] - 4 - sw / 2) * vox
    verts = np.stack([x, y, z], 1)
    me = bpy.data.meshes.new(name); me.from_pydata(verts.tolist(), [], f[:, ::-1].tolist()); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    # 떨어져 떠다니는 조각(가는 손끝 등) 지우기: 가장 큰 덩어리만 남김
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.separate(type='LOOSE')
    bpy.ops.object.mode_set(mode='OBJECT')
    parts = sorted([o for o in bpy.context.scene.objects if o.type == 'MESH'], key=lambda o: -len(o.data.vertices))
    for o in parts[1:]: bpy.data.objects.remove(o)
    ob = parts[0]; me = ob.data; bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    dm = ob.modifiers.new('d', 'DECIMATE'); dm.ratio = min(1., TRIS / max(1, len(f)))
    bpy.ops.object.modifier_apply(modifier='d')
    sm = ob.modifiers.new('s', 'SMOOTH'); sm.factor = .5; sm.iterations = 12
    bpy.ops.object.modifier_apply(modifier='s')
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.004)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.shade_smooth()
    me = ob.data; me.calc_loop_triangles()
    V = np.array([tuple(p.co) for p in me.vertices], np.float32)
    Nv = np.array([tuple(p.normal) for p in me.vertices], np.float32)
    tris = np.array([tuple(t.vertices) for t in me.loop_triangles])
    uvl = me.uv_layers.active.data
    uvs = np.array([[tuple(uvl[li].uv) for li in t.loops] for t in me.loop_triangles], np.float32)
    uvs[..., 1] = 1 - uvs[..., 1]                      # 그림 행(위→아래)
    hw, hs = fw * vox / 2, sw * vox / 2
    zc = lambda P: np.clip(P[:, 2] / h, 0, 1)
    views = [
        (fi, fm, np.array([0, -1, 0]), lambda P: ((P[:, 0] + hw) / (2 * hw), zc(P), P[:, 1])),            # 앞 (-Y)
        (bi, bm, np.array([0, 1, 0]), lambda P: ((P[:, 0] + hw) / (2 * hw), zc(P), -P[:, 1])),            # 뒤 (+Y)
        (si, smk, np.array([1, 0, 0]), lambda P: ((P[:, 1] + hs) / (2 * hs), zc(P), -P[:, 0])),           # 왼옆 (+X)
        (si[:, ::-1], smk[:, ::-1], np.array([-1, 0, 0]), lambda P: (1 - (P[:, 1] + hs) / (2 * hs), zc(P), P[:, 0])),   # 오른옆
    ]
    tex = bake(V, Nv, tris, uvs, views, h, hw, hs)
    os.makedirs(f'{out}/tex', exist_ok=True); tpath = f'{out}/tex/{name}_baked.jpg'
    Image.fromarray((np.clip(tex, 0, 1) * 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(tpath, quality=90)
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    bsdf = mat.node_tree.nodes['Principled BSDF']; bsdf.inputs['Roughness'].default_value = .8
    tx = mat.node_tree.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(tpath)
    mat.node_tree.links.new(tx.outputs['Color'], bsdf.inputs['Base Color'])
    me.materials.append(mat)
    bpy.ops.export_scene.gltf(filepath=f'{out}/{name}.glb', export_format='GLB', export_image_format='JPEG')
    print('HULL2', name, len(me.vertices), 'verts', len(me.polygons), 'faces')

args = sys.argv[sys.argv.index('--') + 1:]
tdir, out = args[:2]
names = args[2:] or sorted({f.rsplit('_', 1)[0] for f in os.listdir(tdir) if f.endswith('_front.png')})
for n in names:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build(n, tdir, out)
