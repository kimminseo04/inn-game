# GPT 3면도(앞/옆/뒤)로 진짜 3D 모델을 만든다. 그림을 부풀리는 방식(build.py)을 대체.
# 1) 세 장의 실루엣을 교차해 부피를 만들고(visual hull), 부드럽게 다듬은 뒤 표면을 뽑는다.
# 2) 면마다 가장 정면으로 보이는 그림(앞/뒤/왼옆/오른옆)을 텍스처로 쓴다: 그림체 그대로, 앞·옆·뒤 모두 있음.
# 입력: docs/art/turnaround/<name>_front.png, _side.png(캐릭터 왼쪽면, 얼굴이 그림 왼쪽), _back.png
#       흰 배경 또는 투명 배경. 같은 크기·같은 포즈(A포즈).
# 출력: game/assets/models/<name>.glb  → 이어서 rig.py 로 뼈대+동작
# 실행: /tmp/bl/bin/python tools/blender/hull.py <turnaround_dir> <out_dir> [name ...]
import bpy, sys, os, numpy as np
from PIL import Image
from scipy import ndimage as nd
from skimage import measure

H = {'player':1.6,'sori':1.4,'clerk':1.75,'boat':2.2,'keeper':1.6,'reed':2.0,'petal':1.75,'stone':1.5,'soot':1.35,'fold':1.85,
     'spring':4.5,'summer':4.5,'autumn':4.8,'winter':5.0}
SIDE_FACES_RIGHT = set()   # 옆모습 얼굴이 그림 오른쪽을 보면 여기에 이름을 넣는다
SIDE_BIAS = np.array([1, 1, 0.25, 0.25])   # 옆 그림은 정말 옆일 때만: 옆 그림 속 팔·옆얼굴이 몸통에 겹쳐 칠해지는 유령 방지
RES = 288                  # 키 방향 복셀 수 (192에선 손목·손가락이 끊겨 사라졌다)
TRIS = 40000

def load(path):
    im = Image.open(path).convert('RGBA'); a = np.asarray(im).astype(float)
    alpha = a[..., 3] > 127
    if alpha.all():   # 투명 배경이 아니면 흰 배경을 지운다
        alpha = (a[..., :3].min(-1) < 235)
    alpha = nd.binary_closing(nd.binary_fill_holes(alpha), iterations=2)
    lab, n = nd.label(alpha)
    if n > 1:   # 가장 큰 덩어리만
        alpha = lab == (np.argmax(nd.sum(alpha, lab, range(1, n+1))) + 1)
    ys, xs = np.nonzero(alpha)
    y0, y1, x0, x1 = ys.min(), ys.max()+1, xs.min(), xs.max()+1
    return im.crop((x0, y0, x1, y1)), alpha[y0:y1, x0:x1]

def segs(row):
    d = np.diff(np.concatenate([[0], row.astype(np.int8), [0]]))
    return list(zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]))

def align_back(fm, bi, bm):
    """뒤 그림을 앞 그림 크기로 맞춘 뒤, 줄마다 실루엣 구간 끝점을 앞 그림 구간에 맞춰 가로로 늘이고 줄인다."""
    H, W = fm.shape
    b = np.asarray(bi.convert('RGB').resize((W, H), Image.BILINEAR))
    m = np.asarray(Image.fromarray(bm.astype(np.uint8)*255).resize((W, H), Image.NEAREST)) > 127
    out = b.copy(); om = m.copy(); cols = np.arange(W)
    for r in range(H):
        sf, sb = segs(fm[r]), segs(m[r])
        if not sf or len(sf) != len(sb): continue
        src = [0] + [v for t in sb for v in t] + [W]; dst = [0] + [v for t in sf for v in t] + [W]
        x = np.interp(cols, dst, src).astype(int).clip(0, W-1)
        out[r] = b[r, x]; om[r] = fm[r]
    return Image.fromarray(out), om

def rounded(F, S):
    """줄마다 앞 그림 구간(x)과 옆 그림 구간(y)으로 타원 단면을 만든다.
    몸통(가운데 구간)은 옆 그림 두께 그대로, 팔·다리처럼 가장자리 구간은 두께를 폭만큼으로 줄여 둥근 팔다리로."""
    Z, X = F.shape; Y = S.shape[1]; occ = np.zeros((Z, X, Y), bool)
    xs = np.arange(X)[:, None] + 0.5; ys = np.arange(Y)[None, :] + 0.5
    for z in range(Z):
        sx, sy = segs(F[z]), segs(S[z])
        if not sx or not sy: continue
        wide = max(sy, key=lambda t: t[1]-t[0])
        for x0, x1 in sx:
            cx, rx = (x0+x1)/2, (x1-x0)/2
            centre = x0 <= X/2 <= x1
            for y0, y1 in sy:
                if not centre and (y0, y1) != wide: continue   # 팔다리는 옆 그림의 가장 큰 덩어리 하나에만 (유령 팔 방지)
                cy, ry = (y0+y1)/2, (y1-y0)/2
                main = (y0, y1) == wide
                r2 = ry if centre else min(ry, max(rx, 1.5))
                rxe = rx if main else min(rx, max(ry, 1.5))   # 뒤로 늘어진 머리채 등은 가늘게 (두 번째 머리 방지)
                occ[z] |= ((xs-cx)/max(rxe, .5))**2 + ((ys-cy)/max(r2, .5))**2 <= 1.0
    lab, n = nd.label(occ)              # 떠 있는 조각(땋은 머리 끝 등) 제거: 가장 큰 덩어리만
    if n > 1: occ = lab == (np.argmax(nd.sum(occ, lab, range(1, n+1))) + 1)
    return occ

def build(name, tdir, out):
    fi, fm = load(f'{tdir}/{name}_front.png'); si, smk = load(f'{tdir}/{name}_side.png'); bi, bm = load(f'{tdir}/{name}_back.png')
    if name in SIDE_FACES_RIGHT: si, smk = si.transpose(Image.FLIP_LEFT_RIGHT), smk[:, ::-1]
    bi, bm = bi.transpose(Image.FLIP_LEFT_RIGHT), bm[:, ::-1]   # 뒤 그림을 앞과 같은 좌우로
    bi, bm = align_back(fm, bi, bm)   # 뒤 그림 팔·다리를 앞 그림 위치에 맞춤 (어긋나면 몸통에 유령 팔이 칠해짐)
    h = H.get(name, 1.7); vox = h / RES
    def grid(mask, cols):   # 그림을 복셀 해상도로: (z, cols)
        im = Image.fromarray(mask.astype(np.uint8)*255).resize((cols, RES), Image.BILINEAR)
        return np.asarray(im)[::-1] > 60   # 낮은 문턱: 가는 팔다리가 축소하며 사라지지 않게
    fw = max(2, round(fm.shape[1] * RES / fm.shape[0])); sw = max(2, round(smk.shape[1] * RES / smk.shape[0]))
    # 앞 그림만 쓴다: 앞∩뒤로 하면 두 그림의 팔 위치가 조금만 달라도 팔뚝이 통째로 깎였다. 가는 부분이 끊기지 않게 한 칸 두껍게.
    F = nd.binary_dilation(grid(fm, fw)); S = nd.binary_dilation(grid(smk, sw))
    occ = rounded(F, S)                          # (z, x, y): 단면을 타원으로(네모난 옆면 → 옆 그림 얼굴이 겹쳐 보이는 문제)
    occ = np.pad(occ, 3)
    d = nd.distance_transform_edt(occ) - nd.distance_transform_edt(~occ)
    d = nd.gaussian_filter(d, 1.1)
    # 상자 같은 모서리를 둥글게: 단면 모서리일수록 조금 깎는다
    v, f, _, _ = measure.marching_cubes(d, 0.3)
    z, x, y = (v[:, 0]-3)*vox, (v[:, 1]-3-fw/2)*vox, (v[:, 2]-3-sw/2)*vox
    verts = np.stack([x, y, z], 1)
    me = bpy.data.meshes.new(name); me.from_pydata(verts.tolist(), [], f[:, ::-1].tolist()); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    dm = ob.modifiers.new('d', 'DECIMATE'); dm.ratio = min(1.0, TRIS / max(1, len(f)))
    bpy.ops.object.modifier_apply(modifier='d')
    # 텍스처 아틀라스 2x2: 앞 | 뒤 / 왼옆 | 오른옆(왼옆 좌우반전)
    T = 1024; atlas = Image.new('RGBA', (2*T, 2*T), (0, 0, 0, 0))
    views = [fi, bi, si, si.transpose(Image.FLIP_LEFT_RIGHT)]
    masks = [fm, bm, smk, smk[:, ::-1]]
    for k, im in enumerate(views):
        # 실루엣 밖(흰 배경)은 가장 가까운 몸 색으로 채운다: 경계 면이 흰색을 집어 '구멍'처럼 보이던 문제
        a = np.asarray(im.convert("RGB")).copy()
        # 배경색(테두리 중앙값)과 비슷한 픽셀, 가장자리 5px는 버리고 몸 안쪽 색으로 채운다: 머리카락 끝의 회색·흰 줄 방지
        edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]); bgc = np.median(edge, 0)
        far = np.abs(a.astype(int) - bgc).sum(-1) > 60
        m = nd.binary_erosion(masks[k] & far, iterations=5)
        if m.sum() < 100: m = masks[k]
        _, (iy, ix) = nd.distance_transform_edt(~m, return_indices=True)
        a = a[iy, ix]
        r = Image.fromarray(a).resize((T, T)); atlas.paste(r, ((k % 2)*T, (k//2)*T))
    inner = [nd.binary_erosion(m, iterations=1) for m in masks]
    os.makedirs(f'{out}/tex', exist_ok=True); tpath = f'{out}/tex/{name}_atlas.png'; atlas.save(tpath)
    hw, hs = fw*vox/2, sw*vox/2
    def uv(k, p):
        if k == 0:   u = (p[0]+hw)/(2*hw)            # 앞: 그림 왼쪽 = -X
        elif k == 1: u = (p[0]+hw)/(2*hw)            # 뒤(좌우 맞춘 것)
        elif k == 2: u = (p[1]+hs)/(2*hs)            # 왼옆(+X): 그림 왼쪽 = 앞(-Y)
        else:        u = 1-(p[1]+hs)/(2*hs)          # 오른옆(-X)
        vv = p[2]/h
        return ((k % 2) + np.clip(u, 0, 1))/2, (1 - (k//2) + np.clip(vv, 0, 1))/2
    me = ob.data; layer = me.uv_layers.new()
    dirs = np.array([[0, -1, 0], [0, 1, 0], [1, 0, 0], [-1, 0, 0]])
    solid = nd.binary_erosion(occ, iterations=1)
    def visible(k, p):   # 그 그림의 카메라 쪽으로 몸의 다른 부분(팔 등)이 가리고 있지 않나: 가려진 몸통 옆에 팔 무늬가 번지던 문제
        iz = int(round(p[2]/vox + 3)); ix = int(round(p[0]/vox + 3 + fw/2)); iy = int(round(p[1]/vox + 3 + sw/2))
        Z, X, Y = solid.shape
        if not (0 <= iz < Z and 0 <= ix < X and 0 <= iy < Y): return True
        g = 4
        if k == 0: ray = solid[iz, ix, :max(0, iy-g)]
        elif k == 1: ray = solid[iz, ix, iy+g:]
        elif k == 2: ray = solid[iz, ix+g:, iy]
        else: ray = solid[iz, :max(0, ix-g), iy]
        return not ray.any()
    def inside(k, p):   # 이 면의 중심이 그 그림의 실루엣 안에 들어오나 (가려진 곳을 다른 그림으로 칠하지 않게)
        (u, vv) = uv(k, p); u = u*2 - (k % 2); vv = vv*2 - (1 - k//2)
        m = inner[k]; r = int((1-vv)*(m.shape[0]-1)); c = int(u*(m.shape[1]-1))
        return 0 <= r < m.shape[0] and 0 <= c < m.shape[1] and m[r, c]
    for poly in me.polygons:
        sc = (dirs @ np.array(poly.normal)) * SIDE_BIAS
        cen = poly.center
        k = next((int(j) for j in np.argsort(-sc) if sc[j] > -0.2 and inside(int(j), cen) and visible(int(j), cen)),
                 next((int(j) for j in np.argsort(-sc) if sc[j] > -0.2 and inside(int(j), cen)), int(np.argmax(sc))))
        for li in poly.loop_indices:
            layer.data[li].uv = uv(k, me.vertices[me.loops[li].vertex_index].co)
    bpy.ops.object.shade_smooth()
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    bsdf = mat.node_tree.nodes['Principled BSDF']; bsdf.inputs['Roughness'].default_value = 0.85
    tex = mat.node_tree.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(tpath)
    mat.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    me.materials.append(mat)
    bpy.ops.export_scene.gltf(filepath=f'{out}/{name}.glb', export_format='GLB')
    print('HULL', name, len(me.vertices), 'verts', len(me.polygons), 'faces')

tdir, out = sys.argv[sys.argv.index('--')+1:][:2] if '--' in sys.argv else sys.argv[1:3]
names = (sys.argv[sys.argv.index('--')+3:] if '--' in sys.argv else sys.argv[3:]) or \
        sorted({f.rsplit('_', 1)[0] for f in os.listdir(tdir) if f.endswith('_front.png')})
for n in names:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build(n, tdir, out)
