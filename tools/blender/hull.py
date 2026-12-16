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
SIDE_BIAS = np.array([1, 1, 0.55, 0.55])   # 옆 그림은 거의 옆을 볼 때만(|nx|>0.88)
RES = 192                  # 키 방향 복셀 수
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

def rounded(F, S):
    """줄마다 앞 그림 구간(x)과 옆 그림 구간(y)으로 타원 단면을 만든다.
    몸통(가운데 구간)은 옆 그림 두께 그대로, 팔·다리처럼 가장자리 구간은 두께를 폭만큼으로 줄여 둥근 팔다리로."""
    Z, X = F.shape; Y = S.shape[1]; occ = np.zeros((Z, X, Y), bool)
    xs = np.arange(X)[:, None] + 0.5; ys = np.arange(Y)[None, :] + 0.5
    for z in range(Z):
        sx, sy = segs(F[z]), segs(S[z])
        if not sx or not sy: continue
        for y0, y1 in sy:
            cy, ry = (y0+y1)/2, (y1-y0)/2
            for x0, x1 in sx:
                cx, rx = (x0+x1)/2, (x1-x0)/2
                r2 = ry if x0 <= X/2 <= x1 else min(ry, max(rx, 1.5))
                occ[z] |= ((xs-cx)/max(rx, .5))**2 + ((ys-cy)/max(r2, .5))**2 <= 1.0
    lab, n = nd.label(occ)              # 떠 있는 조각(땋은 머리 끝 등) 제거: 가장 큰 덩어리만
    if n > 1: occ = lab == (np.argmax(nd.sum(occ, lab, range(1, n+1))) + 1)
    return occ

def build(name, tdir, out):
    fi, fm = load(f'{tdir}/{name}_front.png'); si, smk = load(f'{tdir}/{name}_side.png'); bi, bm = load(f'{tdir}/{name}_back.png')
    if name in SIDE_FACES_RIGHT: si, smk = si.transpose(Image.FLIP_LEFT_RIGHT), smk[:, ::-1]
    bi, bm = bi.transpose(Image.FLIP_LEFT_RIGHT), bm[:, ::-1]   # 뒤 그림을 앞과 같은 좌우로
    h = H.get(name, 1.7); vox = h / RES
    def grid(mask, cols):   # 그림을 복셀 해상도로: (z, cols)
        im = Image.fromarray(mask.astype(np.uint8)*255).resize((cols, RES), Image.BILINEAR)
        return np.asarray(im)[::-1] > 127
    fw = max(2, round(fm.shape[1] * RES / fm.shape[0])); sw = max(2, round(smk.shape[1] * RES / smk.shape[0]))
    F = grid(fm, fw) & grid(bm, fw); S = grid(smk, sw)
    occ = rounded(F, S)                          # (z, x, y): 단면을 타원으로(네모난 옆면 → 옆 그림 얼굴이 겹쳐 보이는 문제)
    occ = np.pad(occ, 3)
    d = nd.distance_transform_edt(occ) - nd.distance_transform_edt(~occ)
    d = nd.gaussian_filter(d, 1.6)
    # 상자 같은 모서리를 둥글게: 단면 모서리일수록 조금 깎는다
    v, f, _, _ = measure.marching_cubes(d, 0.8)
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
    for k, im in enumerate(views):
        r = im.resize((T, T)); atlas.paste(r, ((k % 2)*T, (k//2)*T))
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
    for poly in me.polygons:
        k = int(np.argmax((dirs @ np.array(poly.normal)) * SIDE_BIAS))   # 앞/뒤 그림을 우선: 45도에서 얼굴이 두 개로 보이지 않게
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
