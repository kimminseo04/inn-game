# 인물을 부품마다 따로 만든 3D 모델 (2026-12-17 민서: "종이인형에 솜 넣은 것 말고, 그림의 요소를 하나하나 살려").
# 그림 윤곽 전체를 부풀리던 hull2.py 대신, 부품을 각각 진짜 모양으로 만들어 붙인다:
#   머리(턱·광대·코 따로), 머리카락 덩어리(얼굴 앞은 비움, 결 주름), 목, 웃옷(밑단 사선 가능), 소매(통), 손(손바닥+손가락 5개),
#   띠(허리 두름 + 늘어진 끈), 주름 치마/바지/도포, 신발, 그리고 정령용 가지(뿔)·꽃·잎·돌 덩어리.
# 부품 위치·크기는 GPT/Gemini 3면도에서 잰 값(chars.json, 원본 그림 픽셀)과 그 줄의 윤곽 폭으로 맞추고,
# 색·무늬는 그 부품 위치의 그림에서 가져와 한 장의 텍스처로 굽는다 (hull2.bake 재사용).
# 실행: blender -b --factory-startup --python tools/blender/char3d.py -- <turnaround_dir> <out_dir> [name ...]
import sys, os, math, json
sys.path.append('/home/user/pylib')
import bpy, numpy as np
from PIL import Image
from scipy import ndimage as nd
from skimage.morphology import skeletonize

HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, 'hull2.py')).read().split('def load(')[0].split('from skimage import measure')[1])   # H, RES, T
src = open(os.path.join(HERE, 'hull2.py')).read()
exec('def raster(' + src.split('def raster(')[1].split('def build(')[0])                                           # raster, bake
RES = 256

# ---------------------------------------------------------------- 그림 읽기
class View:
    def __init__(self, path, h, flip=False):
        im = Image.open(path).convert('RGBA'); a = np.asarray(im).astype(np.float32) / 255
        rgb = a[..., :3]
        al = a[..., 3] > .5
        if al.all(): al = rgb.min(-1) < .92
        al = nd.binary_opening(al, np.ones((5, 1), bool))
        raw = nd.binary_erosion(al, iterations=3)
        m = nd.binary_closing(nd.binary_fill_holes(al), iterations=2)
        lab, n = nd.label(m)
        if n > 1: m = lab == (np.argmax(nd.sum(m, lab, range(1, n + 1))) + 1)
        ys, xs = np.nonzero(m)
        self.y0, self.y1, self.x0, self.x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        self.W0 = a.shape[1]
        self.rgb, self.mask, self.raw = rgb, m, raw & m
        self.flip = flip
        self.s = h / (self.y1 - self.y0); self.h = h
        self.hw = (self.x1 - self.x0) * self.s / 2
    def z(self, py): return (self.y1 - py) * self.s
    def u(self, px): return (px - (self.x0 + self.x1) / 2) * self.s          # 앞: X, 옆: Y(앞=-)
    def py(self, z): return self.y1 - z / self.s
    def px(self, u): return u / self.s + (self.x0 + self.x1) / 2
    def seg(self, row, near, lo=None, hi=None, m=None):
        """그 줄에서 near 픽셀을 포함하는(없으면 가장 가까운) 윤곽 구간 [l, r] (픽셀)."""
        m = self.mask if m is None else m
        r = int(np.clip(round(row), 0, m.shape[0] - 1)); line = m[r].copy()
        if lo is not None: line[:max(0, int(lo))] = False
        if hi is not None: line[int(hi):] = False
        if not line.any(): return None
        lab, n = nd.label(line); k = lab[int(np.clip(near, 0, len(line) - 1))]
        if k == 0:
            xs = np.nonzero(line)[0]; k = lab[xs[np.argmin(np.abs(xs - near))]]
        xs = np.nonzero(lab == k)[0]; return xs.min(), xs.max() + 1
    def crop(self):
        return np.dstack([self.rgb, self.raw])[self.y0:self.y1, self.x0:self.x1], self.mask[self.y0:self.y1, self.x0:self.x1]

def dark(v, t=.40): return (v.rgb.max(-1) < t) & v.mask
def skin(v):
    r, g, b = v.rgb[..., 0], v.rgb[..., 1], v.rgb[..., 2]
    return (r > .45) & (r > b + .06) & (r >= g - .02) & v.mask

# ---------------------------------------------------------------- 메시 도구
PARTS = []   # (verts, faces)
def add(vs, fs):
    PARTS.append((np.asarray(vs, np.float64), [tuple(f) for f in fs]))

def loft(rings, close_top=False, close_bot=False):
    """rings: 같은 개수의 꼭짓점 고리 목록 (위→아래)."""
    n = len(rings[0]); vs = np.concatenate(rings); fs = []
    for i in range(len(rings) - 1):
        a, b = i * n, (i + 1) * n
        for j in range(n):
            k = (j + 1) % n; fs.append((a + j, a + k, b + k, b + j))
    if close_top: c = len(vs); vs = np.vstack([vs, rings[0].mean(0)]); fs += [(c, (j + 1) % n, j) for j in range(n)]
    if close_bot:
        c = len(vs); vs = np.vstack([vs, rings[-1].mean(0)]); o = (len(rings) - 1) * n
        fs += [(c, o + j, o + (j + 1) % n) for j in range(n)]
    return vs, fs

def ellipse_ring(z, cx, rx, cy, ryf, ryb, n=48, p=2., wob=None):
    """앞뒤 반지름이 다른 타원 고리 (앞=-Y). wob(theta)->반지름 배율(주름)."""
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.cos(th), np.sin(th)
    ry = np.where(s < 0, ryf, ryb)
    e = 2 / p
    x = np.sign(c) * np.abs(c) ** e * rx; y = np.sign(s) * np.abs(s) ** e * ry
    if wob is not None: k = wob(th); x, y = x * k, y * k
    return np.stack([cx + x, cy + y, np.full(n, z)], 1)

def tube(path, radii, n=16, depth=1., close=True, side=None):
    """path: (k,3) 중심선, radii: (k,) 반지름. side: 단면의 가로 방향 기준."""
    path = np.asarray(path, float); rings = []
    for i in range(len(path)):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; t /= np.linalg.norm(t) + 1e-9
        ref = np.array([0, 1., 0]) if abs(t[1]) < .9 else np.array([1., 0, 0])
        a = np.cross(t, ref); a /= np.linalg.norm(a); b = np.cross(t, a)
        th = np.linspace(0, 2 * np.pi, n, endpoint=False)
        r = radii[i]
        rings.append(path[i] + np.outer(np.cos(th) * r, a) + np.outer(np.sin(th) * r * depth, b))
    return loft(rings, close, close)

def solidify(vs, fs, t):
    """얇은 천: 바깥면 + 안쪽면 + 가장자리 (두께 t)."""
    vs = np.asarray(vs, float); n = len(vs)
    nrm = np.zeros_like(vs)
    for f in fs:
        p = vs[list(f)]; fn = np.cross(p[1] - p[0], p[2] - p[0])
        for i in f: nrm[i] += fn
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9
    inner = vs - nrm * t
    out = list(fs) + [tuple(reversed([i + n for i in f])) for f in fs]
    # 가장자리(한 면에만 속한 변)를 잇는다
    cnt = {}
    for f in fs:
        for i in range(len(f)):
            e = (f[i], f[(i + 1) % len(f)]); cnt[e] = cnt.get(e, 0) + 1
    for (a, b), c in cnt.items():
        if (b, a) not in cnt: out.append((b, a, a + n, b + n))
    return np.vstack([vs, inner]), out

def finish_obj(name, vs, fs):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in vs], [], fs); me.validate(); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob

# ---------------------------------------------------------------- 부품
class Char:
    def __init__(self, name, tdir, spec):
        self.name, self.spec = name, spec
        h = self.h = spec.get('h', H.get(name, 1.7))
        self.F = View(f'{tdir}/{name}_front.png', h); self.S = View(f'{tdir}/{name}_side.png', h)
        self.B = View(f'{tdir}/{name}_back.png', h)
        self.cyS = spec.get('side_center')    # 옆 그림에서 몸 중심 픽셀 (없으면 허리 줄 중심)
        if self.cyS is None:
            l, r = self.S.seg(self.S.py(self.h * .55), (self.S.x0 + self.S.x1) / 2); self.cyS = (l + r) / 2
    # 앞 그림 픽셀 (x, y) -> 세계 좌표 (X, Z)
    def fx(self, px): return self.F.u(px)
    def fz(self, py): return self.F.z(py)
    def srow(self, z): return self.S.py(z)
    def depth(self, z, lo=None, hi=None, m=None, near=None):
        """그 높이에서 옆 그림 윤곽의 앞(-)·뒤(+) 끝 (세계 Y)."""
        near = self.cyS if near is None else near
        sg = self.S.seg(self.srow(z), near, lo, hi, m)
        if sg is None: return None
        return self.S.u(sg[0]), self.S.u(sg[1])

    def shell(self, p):
        """몸통·치마·도포 같은 통 모양 옷. y0~y1 (앞 그림 픽셀), x 제한, 밑단(사선), 주름."""
        y0, y1 = p['y']; lo, hi = p.get('x', [None, None]); slo, shi = p.get('sx', [None, None])
        n = p.get('n', 64); folds = p.get('folds', 0); fa = p.get('fold_amp', .012); pw = p.get('p', 2.2)
        rows = np.linspace(y0, y1, p.get('rows', max(8, int((y1 - y0) / 12))))
        cx = self.fx((lo + hi) / 2) if lo is not None else 0.
        if 'xlim' in p: lo = hi = None
        sm = dark(self.S, .0) if False else None
        rings, ext = [], []
        xl = np.array(p['xlim']) if 'xlim' in p else None
        for py in rows:
            if xl is not None: lo, hi = np.interp(py, xl[:, 0], xl[:, 1]), np.interp(py, xl[:, 0], xl[:, 2])
            sg = self.F.seg(py, self.F.px(cx) if xl is None else (lo + hi) / 2, lo, hi)
            d = self.depth(self.fz(py), slo, shi, None if not p.get('side_nodark') else (self.S.mask & ~dark(self.S, .30)))
            if sg is None or d is None: continue
            ext.append((py, self.fx(sg[0]), self.fx(sg[1]), d[0], d[1]))
        ext = np.array(ext)
        k = p.get('smooth', 2)
        if k and len(ext) > 4: ext[:, 1:] = nd.uniform_filter1d(ext[:, 1:], 2 * k + 1, axis=0, mode='nearest')
        hd = (ext[:, 4] - ext[:, 3]) / 2; md = np.median(hd); cy_ = np.median((ext[:, 4] + ext[:, 3]) / 2)
        for e in ext:                                   # 옆 그림에서 팔·손에 가려 너무 얇게 잰 줄은 중앙값 쪽으로
            if (e[4] - e[3]) / 2 < .65 * md: e[3], e[4] = cy_ - .65 * md, cy_ + .65 * md
        for i, (py, l, r, f, b) in enumerate(ext):
            t = i / max(1, len(ext) - 1)
            amp = fa * (p.get('fold_grow', 1.) * t + (1 - p.get('fold_grow', 1.)))
            wob = (lambda th, a=amp, rr=(r - l) / 2: 1 + a / max(rr, .05) * np.maximum(0, np.sin(folds * th)) ** 1.5) if folds else None
            ds = p.get('dscale', 1.) * p.get('scale', 1.)
            rings.append(ellipse_ring(self.fz(py), (l + r) / 2, (r - l) / 2 * p.get('scale', 1.), (f + b) / 2,
                                      (b - f) / 2 * ds, (b - f) / 2 * ds, n, pw, wob))
        # 밑단 사선: hem=[[x픽셀, y픽셀], ...] 왼쪽→오른쪽 높이
        if 'hem' in p:
            hx = np.array([self.fx(a) for a, _ in p['hem']]); hz = np.array([self.fz(b) for _, b in p['hem']])
            last = rings[-1]
            for rg in rings:
                lim = np.interp(rg[:, 0], hx, hz)
                rg[:, 2] = np.maximum(rg[:, 2], lim)
        vs, fs = loft(rings, p.get('cap_top', False), p.get('cap_bot', False))
        if p.get('thick', .006): vs, fs = solidify(vs, fs, p.get('thick', .006))
        add(vs, fs); return ext

    def head(self, p):
        """머리: 정수리~턱. 얼굴 폭은 살색 구간, 깊이는 옆모습(코는 빼고), 코는 따로 붙인다."""
        top, chin = p['y']; brow = p.get('brow', top + (chin - top) * .45)
        fl, fr = p['face_x']; cxp = (fl + fr) / 2; cx = self.fx(cxp)
        sl, sr = p['side_x']                    # 옆 그림에서 머리 앞(이마)·뒤(뒤통수) 픽셀
        rows = np.linspace(top, chin, 26); rings = []
        W = self.fx(fr) - self.fx(fl); Dp = self.S.u(sr) - self.S.u(sl)
        fy = self.S.u(sl); by = self.S.u(sr)
        D = by - fy
        for py in rows:
            t = (py - top) / (chin - top)                           # 0 정수리 → 1 턱
            wx = W / 2 * np.interp(t, [0, .06, .15, .3, .45, .6, .75, .88, 1], [.25, .62, .84, .97, 1, .95, .82, .6, .3])
            f = fy + D * np.interp(t, [0, .05, .14, .3, .55, .7, .82, .92, 1], [.62, .3, .1, .02, 0, .03, .07, .13, .22])
            b = by - D * np.interp(t, [0, .05, .14, .3, .5, .65, .8, .9, 1], [.62, .3, .1, 0, .04, .16, .33, .42, .5])
            mid = (f + b) / 2
            rings.append(ellipse_ring(self.fz(py), cx, max(wx, .004), mid, max((mid - f), .004), max(b - mid, .004), 40, 2.0))
        vs, fs = loft(rings, True, True); add(vs, fs)
        # 코: 옆모습 앞 끝에서 얼굴면보다 튀어나온 만큼
        ny0, ny1 = p['nose_y']
        prof = []
        for py in np.linspace(ny0, ny1, 7):
            sg = self.S.seg(self.srow(self.fz(py)), sl + 5); prof.append(self.S.u(sg[0]))
        z = [self.fz(py) for py in np.linspace(ny0, ny1, 7)]
        face_f = self.S.u(sl) + (by - fy) * .02
        path = [[cx, min(pf, face_f) + .003, zz] for pf, zz in zip(prof, z)]
        tip = np.argmin([q[1] for q in path])
        rad = np.interp(np.arange(7), [0, tip, 6], [.004, W * .07, W * .09])
        vs, fs = tube([[q[0], (q[1] + face_f) / 2, q[2]] for q in path], rad, 12, depth=1., close=True)
        add(vs, fs)
        # 귀
        for sg in (-1, 1):
            ez = self.fz(brow + (chin - brow) * .25); ey = (fy + by) / 2 + (by - fy) * .05
            vs, fs = tube([[cx + sg * (W / 2 - .002), ey, ez + .022], [cx + sg * (W / 2 + .006), ey + .004, ez], [cx + sg * (W / 2), ey, ez - .02]],
                          [.006, .011, .006], 10, depth=.45); add(vs, fs)
        self.headinfo = dict(cx=cx, W=W, fy=fy, by=by, top=self.fz(top), chin=self.fz(chin))

    def hair(self, p):
        """머리카락 덩어리: 그 줄의 머리카락 윤곽(앞·뒤 그림 폭, 옆 그림 깊이)으로 감싸고, 얼굴 앞은 비운다. 결 주름."""
        top, end = p['y']; n = 56
        dF, dB, dS = dark(self.F, p.get('t', .40)), dark(self.B, p.get('t', .40)), dark(self.S, p.get('t', .40))
        lo, hi = p.get('x', [None, None]); slo, shi = p.get('sx', [None, None])
        face = p.get('face')                     # [y0, y1, l, r] 얼굴(살) 구간: 이 높이에서 앞쪽은 비움
        hi_ = self.headinfo
        rows = np.linspace(top, end, max(10, int((end - top) / 10))); rings = []; keep = []
        for py in rows:
            z = self.fz(py)
            sgF = self.F.seg(py, self.F.px(hi_['cx']), lo, hi, dF | (skin(self.F) if py < (face or [0, 0])[1] else False))
            bpy_ = self.B.py(z); sgB = self.B.seg(bpy_, (self.B.x0 + self.B.x1) / 2, None, None, dB)
            sgS = self.S.seg(self.srow(z), (self.S.px(hi_['by'])), slo, shi, dS | (skin(self.S) if py < (face or [0, 0])[1] else False))
            if sgS is None or (sgF is None and sgB is None): continue
            xs = [self.fx(sgF[0]), self.fx(sgF[1])] if sgF else []
            if sgB: xs += [-self.B.u(sgB[0]), -self.B.u(sgB[1])]   # 뒤 그림은 좌우가 반대
            l, r = min(xs), max(xs)
            f, b = self.S.u(sgS[0]), self.S.u(sgS[1])
            # 머리 옆에서는 두피보다 조금 크게
            if hi_['chin'] - .01 < z < hi_['top'] + .02:
                l = min(l, hi_['cx'] - hi_['W'] / 2 - .006); r = max(r, hi_['cx'] + hi_['W'] / 2 + .006)
                b = max(b, hi_['by'] + .006); f = min(f, hi_['fy'] + .004) if py < (face or [0, 0])[0] else f
            amp = p.get('strand', .004)
            wob = lambda th: 1 + amp / .08 * np.sin(th * 23) ** 2
            rings.append(ellipse_ring(z, (l + r) / 2, (r - l) / 2, (f + b) / 2, (b - f) / 2, (b - f) / 2, n, 2.0, wob)); keep.append(py)
        rings = np.array(rings); keep = np.array(keep)
        rings = nd.uniform_filter1d(rings, 3, axis=0, mode='nearest')
        vs, fs = loft(list(rings), True, False)
        # 얼굴 앞 비우기: 얼굴 높이에서 앞쪽(얼굴 폭 안) 면 지우기
        if face:
            fy0, fy1, fl, fr = face; sk = nd.binary_dilation(skin(self.F), iterations=2)
            drop = set()
            for i, py in enumerate(keep[:-1]):
                if fy0 - 15 <= py <= fy1:
                    for j in range(n):
                        v = rings[i][j]
                        if v[1] > hi_['fy'] + (hi_['by'] - hi_['fy']) * .5: continue
                        X, Y = int(self.F.px(v[0])), int(py)
                        if fl - 10 <= X <= fr + 10 and sk[Y, X]: drop.add(i * n + j)
            fs = [f for f in fs if not (len(f) == 4 and f[0] in drop)]
        vs, fs = solidify(vs, fs, p.get('thick', .008)); add(vs, fs)

    def limb(self, p):
        """소매·팔·다리: 시작점→끝점, 반지름은 그 자리에서 잰 윤곽 폭의 반."""
        (ax, ay), (bx, by) = p['from'], p['to']; k = p.get('k', 12)
        A = np.array([ax, ay], float); Bv = np.array([bx, by], float); d = (Bv - A) / np.linalg.norm(Bv - A); nrm = np.array([-d[1], d[0]])
        path, rad = [], []
        m = self.F.mask if not p.get('skin') else skin(self.F)
        for t in np.linspace(0, 1, k):
            c = A + (Bv - A) * t
            w = []
            for sgn in (1, -1):
                q = c.copy(); steps = 0
                while steps < 200:
                    q2 = q + nrm * sgn
                    if not (0 <= q2[1] < m.shape[0] and 0 <= q2[0] < m.shape[1]) or not m[int(q2[1]), int(q2[0])]: break
                    q = q2; steps += 1
                w.append(q)
            mid = (w[0] + w[1]) / 2; wid = np.linalg.norm(w[0] - w[1]) * self.F.s
            if p.get('center', True) and wid > .01: c = mid
            path.append([self.fx(c[0]), self.S.u(p['sy']) if 'sy' in p else self.S.u(self.cyS), self.fz(c[1])]); rad.append(max(wid / 2 * p.get('scale', 1.), p.get('min_r', .015)))
        rad = np.array(rad); med = np.median(rad[int(k * .3):int(k * .9) + 1])
        rad = np.minimum(rad, med * p.get('max_ratio', 1.35))           # 어깨·손목에서 몸통 폭까지 재지 않게
        rad = nd.uniform_filter1d(rad, 3, mode='nearest')
        if 'r' in p: rad = np.interp(np.linspace(0, 1, k), np.linspace(0, 1, len(p['r'])), p['r'])
        vs, fs = tube(path, rad, p.get('n', 20), p.get('depth', 1.), close=not p.get('open'))
        if p.get('open'): vs, fs = solidify(vs, fs, .005)
        add(vs, fs); return np.array(path), rad

    def hand(self, p):
        """손: 손목→손끝 방향으로 손바닥과 손가락 다섯 (A자세, 손바닥이 몸쪽)."""
        (ax, ay), (bx, by) = p['from'], p['to']; side = p.get('side', 1)
        Y = self.S.u(p['sy']) if 'sy' in p else self.S.u(self.cyS)
        A = np.array([self.fx(ax), Y, self.fz(ay)]); Bp = np.array([self.fx(bx), Y, self.fz(by)])
        L = np.linalg.norm(Bp - A); d = (Bp - A) / L; fwd = np.array([0, -1., 0]); lat = np.cross(d, fwd); lat /= np.linalg.norm(lat)
        pw = p.get('w', L * .42)
        palm = [A + d * L * t for t in np.linspace(0, .5, 5)]
        vs, fs = tube(palm, [pw * .38, pw * .48, pw * .52, pw * .5, pw * .45], 14, depth=.42); add(vs, fs)
        for i, (off, ln) in enumerate([(-.36, .47), (-.12, .52), (.12, .5), (.34, .42)]):
            base = A + d * L * .5 + fwd * 0 + np.cross(fwd, d) * 0 + (np.cross(d, np.array([0, 1., 0])) / (np.linalg.norm(np.cross(d, np.array([0, 1., 0]))) + 1e-9)) * off * pw
            pts = [base + d * L * ln * t * .9 for t in np.linspace(0, 1, 5)]
            pts = [q + np.array([0, -.004 * t * t, 0]) for q, t in zip(pts, np.linspace(0, 1, 5))]
            vs, fs = tube(pts, np.linspace(pw * .11, pw * .085, 5), 10, depth=1.); add(vs, fs)
        side_v = np.cross(d, np.array([0, 1., 0])); side_v /= np.linalg.norm(side_v) + 1e-9
        tb = A + d * L * .18 + side_v * pw * .45 * -side * -1 + np.array([0, -pw * .2, 0])
        pts = [tb + (d * .7 + np.array([0, -.5, 0])) / 1.22 * L * .3 * t for t in np.linspace(0, 1, 4)]
        vs, fs = tube(pts, np.linspace(pw * .14, pw * .1, 4), 10); add(vs, fs)

    def band(self, p):
        """허리띠: 웃옷 바깥을 두르는 띠 (y0~y1 높이, 몸통보다 조금 크게)."""
        y0, y1 = p['y']; lo, hi = p.get('x', [None, None])
        rings = []
        for py in np.linspace(y0, y1, 4):
            sg = self.F.seg(py, (lo + hi) / 2 if lo else self.F.px(0), lo, hi); d = self.depth(self.fz(py), *p.get('sx', [None, None]))
            l, r = self.fx(sg[0]), self.fx(sg[1]); f, b = d
            rings.append(ellipse_ring(self.fz(py), (l + r) / 2, (r - l) / 2 + .004, (f + b) / 2, (b - f) / 2 + .004, (b - f) / 2 + .004, 48, 2.6))
        vs, fs = loft(rings); vs, fs = solidify(vs, fs, .006); add(vs, fs)

    def plank(self, p):
        """늘어진 띠 끈·앞치마 같은 납작한 천: 위→아래 중심선, 폭은 그 줄의 윤곽(x 제한 안), 앞쪽 깊이 y."""
        (ax, ay), (bx, by) = p['from'], p['to']; lo, hi = p.get('x', [None, None])
        yy = p.get('y_front')
        pts, left, right = [], [], []
        for t in np.linspace(0, 1, p.get('k', 14)):
            px_, py_ = ax + (bx - ax) * t, ay + (by - ay) * t
            sg = self.F.seg(py_, px_, lo, hi, dark(self.F, .3) if p.get('mask') == 'dark' else None)
            l, r = (sg if sg else (px_ - 10, px_ + 10))
            z = self.fz(py_)
            if yy is None:
                d = self.depth(z); y = d[0] - .008
            else: y = yy
            wave = .004 * math.sin(t * 9)
            left.append([self.fx(l), y + wave, z]); right.append([self.fx(r), y + wave, z])
        n = len(left); vs = np.array(left + right); fs = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
        vs, fs = solidify(vs, fs, p.get('thick', .006)); add(vs, fs)

    def shoe(self, p):
        x0, x1 = p['x']; y0, y1 = p['y']
        cx = self.fx((x0 + x1) / 2); w = (x1 - x0) * self.F.s; hgt = (y1 - y0) * self.F.s
        sg = self.S.seg(self.srow(self.fz(y1 - 3)), self.cyS); f, b = self.S.u(sg[0]), self.S.u(sg[1])
        rings = []
        for t in np.linspace(0, 1, 7):
            z = self.fz(y1) + hgt * (1 - t) * .9
            rings.append(ellipse_ring(z, cx, w / 2 * (1 - .25 * t ** 2), (f + b) / 2 + (b - f) * .1 * t, (b - f) / 2 * (1 - .45 * t), (b - f) / 2 * (1 - .7 * t), 32, 2.4))
        vs, fs = loft(rings[::-1], True, True); add(vs, fs)

    def branches(self, p):
        """뿔·가지·관 장식: 그 상자 안 윤곽을 뼈대(가는 선)로 줄여 가지마다 통으로 만든다. 깊이는 옆 그림 중심."""
        x0, y0, x1, y1 = p['box']; m = self.F.mask.copy()
        if p.get('color'): m &= colmask(self.F, p['color'])
        sub = np.zeros_like(m); sub[int(y0):int(y1), int(x0):int(x1)] = m[int(y0):int(y1), int(x0):int(x1)]
        sk = skeletonize(sub); dt = nd.distance_transform_edt(sub)
        ys, xs = np.nonzero(sk); yc = p.get('y', self.headinfo['fy'] * .3 + self.headinfo['by'] * .7 if hasattr(self, 'headinfo') else 0)
        # 이웃끼리 짧은 통으로 잇는다
        idx = {(y, x): i for i, (y, x) in enumerate(zip(ys, xs))}
        P = np.array([[self.fx(x), yc, self.fz(y)] for y, x in zip(ys, xs)]); R = np.array([max(dt[y, x] * self.F.s, .002) for y, x in zip(ys, xs)])
        step = p.get('step', 3)
        for i, (y, x) in enumerate(zip(ys, xs)):
            if (x + y) % step: continue
            for dy, dx in ((0, step), (step, 0), (step, step), (step, -step)):
                j = idx.get((y + dy, x + dx))
                if j is None: continue
                vs, fs = tube([P[i], P[j]], [R[i], R[j]], 8); add(vs, fs)

    def blobs(self, p):
        """꽃·돌·잎 뭉치: 상자 안 색 영역의 덩어리마다 작은 입체(꽃=꽃잎 다섯, 돌=울퉁불퉁 공)."""
        x0, y0, x1, y1 = p['box']; m = self.F.mask.copy()
        if p.get('color'): m &= colmask(self.F, p['color'])
        sub = np.zeros_like(m); sub[int(y0):int(y1), int(x0):int(x1)] = m[int(y0):int(y1), int(x0):int(x1)]
        lab, n = nd.label(sub); rng = np.random.default_rng(len(PARTS))
        for k, sl in enumerate(nd.find_objects(lab), 1):
            if sl is None: continue
            area = (lab[sl] == k).sum()
            if area < p.get('min_area', 12): continue
            cy, cxp = nd.center_of_mass(lab == k)
            r = math.sqrt(area / math.pi) * self.F.s
            z = self.fz(cy); X = self.fx(cxp)
            d = self.depth(z); Y = (d[0] if p.get('front', True) else (d[0] + d[1]) / 2) - r * .3
            if p.get('kind') == 'flower': flower(np.array([X, Y, z]), r)
            else: rock(np.array([X, Y, z]), r * p.get('scale', 1.), rng)

def colmask(v, c):
    rgb = v.rgb; c = np.array(c[:3]); tol = c[3] if len(c) > 3 else .18
    return np.linalg.norm(rgb - c, axis=-1) < tol

def flower(c, r, petals=5):
    for i in range(petals):
        a = i / petals * 2 * np.pi; d = np.array([math.cos(a), 0, math.sin(a)])
        vs, fs = tube([c, c + d * r * .9], [r * .35, r * .3], 8, depth=.35); add(vs, fs)
    vs, fs = tube([c + np.array([0, -r * .1, 0]), c + np.array([0, -r * .3, 0])], [r * .25, r * .15], 8); add(vs, fs)

def rock(c, r, rng):
    th = np.linspace(0, np.pi, 9); ph = np.linspace(0, 2 * np.pi, 14, endpoint=False); rings = []
    bump = rng.uniform(.8, 1.15, (9, 14))
    for i, t in enumerate(th[1:-1], 1):
        rr = np.sin(t) * r * bump[i]; rings.append(np.stack([c[0] + rr * np.cos(ph), c[1] + rr * np.sin(ph) * .8, np.full(14, c[2] + r * math.cos(t))], 1))
    vs, fs = loft(rings, True, True); add(vs, fs)

# ---------------------------------------------------------------- 굽기
def build(name, tdir, out, spec):
    PARTS.clear()
    c = Char(name, tdir, spec)
    for p in spec['parts']:
        getattr(c, p['type'])(p)
        if p.get('mirror'):
            q = dict(p); q.pop('mirror')
            W0 = c.F.x0 + c.F.x1
            for key in ('from', 'to'):
                if key in q: q[key] = [W0 - q[key][0], q[key][1]]
            if 'x' in q and q['type'] == 'shoe': q['x'] = [W0 - q['x'][1], W0 - q['x'][0]]
            if 'side' in q: q['side'] = -q['side']
            getattr(c, q['type'])(q)
    vs, fs, off = [], [], 0
    for v, f in PARTS:
        vs.append(v); fs += [tuple(i + off for i in ff) for ff in f]; off += len(v)
    V = np.concatenate(vs)
    ob = finish_obj(name, V, fs)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    sd = ob.modifiers.new('sub', 'SUBSURF'); sd.levels = 1; sd.render_levels = 1
    bpy.ops.object.modifier_apply(modifier='sub')
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=.003)
    bpy.ops.object.mode_set(mode='OBJECT'); bpy.ops.object.shade_smooth()
    me = ob.data; me.calc_loop_triangles()
    Vv = np.array([tuple(p.co) for p in me.vertices], np.float32); Nv = np.array([tuple(p.normal) for p in me.vertices], np.float32)
    tris = np.array([tuple(t.vertices) for t in me.loop_triangles])
    uvl = me.uv_layers.active.data
    uvs = np.array([[tuple(uvl[li].uv) for li in t.loops] for t in me.loop_triangles], np.float32); uvs[..., 1] = 1 - uvs[..., 1]
    # 굽기: 그림 좌표계 = 각 그림의 윤곽 상자 (hull2와 같음). 옆 그림은 몸 중심(cyS)이 Y=0이 되도록 맞춘다.
    fi, fm = c.F.crop(); bi, bm = c.B.crop(); si, sm = c.S.crop(); bi, bm = bi[:, ::-1], bm[:, ::-1]
    h = c.h; hw = c.F.hw; hs = (c.S.x1 - c.S.x0) * c.S.s / 2
    sh = 0.
    zc = lambda P: np.clip(P[:, 2] / h, 0, 1)
    hwb = c.B.hw
    views = [
        (fi, fm, np.array([0, -1, 0]), lambda P: ((P[:, 0] + hw) / (2 * hw), zc(P), P[:, 1])),
        (bi, bm, np.array([0, 1, 0]), lambda P: ((P[:, 0] + hwb) / (2 * hwb), zc(P), -P[:, 1])),
        (si, sm, np.array([1, 0, 0]), lambda P: ((P[:, 1] + hs - sh) / (2 * hs), zc(P), -P[:, 0])),
        (si[:, ::-1], sm[:, ::-1], np.array([-1, 0, 0]), lambda P: (1 - (P[:, 1] + hs - sh) / (2 * hs), zc(P), P[:, 0])),
    ]
    tex = bake(Vv, Nv, tris, uvs, views, h, hw, hs)
    os.makedirs(f'{out}/tex', exist_ok=True); tpath = f'{out}/tex/{name}_parts.jpg'
    Image.fromarray((np.clip(tex, 0, 1) * 255).astype(np.uint8)).save(tpath, quality=88)
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    bsdf = mat.node_tree.nodes['Principled BSDF']; bsdf.inputs['Roughness'].default_value = .75
    tx = mat.node_tree.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(tpath)
    mat.node_tree.links.new(tx.outputs['Color'], bsdf.inputs['Base Color']); me.materials.append(mat)
    bpy.ops.export_scene.gltf(filepath=f'{out}/{name}.glb', export_format='GLB', export_image_format='JPEG')
    print('CHAR3D', name, len(PARTS), 'parts', len(me.vertices), 'verts')

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    tdir, out = args[:2]
    specs = json.load(open(os.path.join(HERE, 'chars.json')))
    names = args[2:] or list(specs)
    for n in names:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        build(n, tdir, out, specs[n])
