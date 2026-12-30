"""배경 조각을 만드는 도구. 좌표는 웹판과 같다 (미터, y 위, 오른손). 삼각형을 재질별로 모은다."""
import json, os, random, urllib.request
import numpy as np
from textures import SET, grab

SIZE = {k: v[6] for k, v in SET.items()}
rnd = random.Random(42)
slip = np.random.default_rng(7)


def rot(rx=0, ry=0, rz=0):   # three.js Euler XYZ
    c, s = np.cos, np.sin
    X = np.array([[1, 0, 0], [0, c(rx), -s(rx)], [0, s(rx), c(rx)]])
    Y = np.array([[c(ry), 0, s(ry)], [0, 1, 0], [-s(ry), 0, c(ry)]])
    Z = np.array([[c(rz), -s(rz), 0], [s(rz), c(rz), 0], [0, 0, 1]])
    return X @ Y @ Z


class Kit:
    def __init__(self):
        self.parts = {}      # 재질 → [(자리, 법선, uv, 밝기, 빛, 삼각형, 밀도)]
        self.dense = 1.0     # 그림자 지도에서 차지할 밀도
        self.models = {}

    def add(self, mat, P, N, U, F, tint=1.0, glow=0.0, dense=None):
        P, N, U, F = (np.asarray(a, float) for a in (P, N, U, F))
        glow = np.broadcast_to(np.asarray(glow, float), (len(P),)).copy()
        self.parts.setdefault(mat, []).append((P, N, U, np.full(len(P), float(tint)), glow, F.astype(int), (dense or 1) * self.dense))

    # 모서리를 깎은 상자. 결은 가장 긴 쪽을 따라간다
    def box(self, x, y, z, w, h, d, mat, R=None, ch=None, tint=None, dense=None, wear=0, skip="", grain=None):
        s = np.array([w, h, d]) / 2
        s = s * (1 - .0012 * slip.random(3) / np.maximum(s, .0012) * (s > .008))   # 면이 정확히 겹치면 서로 그늘져 검게 구워진다. 1mm 안에서 어긋나게 한다
        ch = min(ch if ch is not None else .006, s.min() * .45)
        R = np.eye(3) if R is None else R
        long = grain if grain is not None else int(np.argmax(s))
        size = SIZE.get(mat, 1.0)
        off = np.array([rnd.random() * 7, rnd.random() * 7])
        tint = rnd.uniform(.86, 1.12) if tint is None else tint
        P, N, U, F = [], [], [], []
        # 면 여섯
        ids = {}
        for a in range(3):
            for sg in (-1, 1):
                name = "xyz"[a] + ("-" if sg < 0 else "+")
                b, c = [i for i in range(3) if i != a]
                v = long if long != a else (c if s[c] >= s[b] else b)
                u = b if v == c else c
                base = len(P)
                for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    p = np.zeros(3); p[a] = sg * s[a]; p[u] = du * (s[u] - ch); p[v] = dv * (s[v] - ch)
                    n = np.zeros(3); n[a] = sg
                    ids[(a, sg, tuple(np.sign(p).astype(int)))] = len(P)
                    P.append(p); N.append(n); U.append(np.array([p[u], p[v]]) / size + off + a * .37)
                q = [base, base + 1, base + 2, base + 3]
                if np.dot(np.cross(P[q[1]] - P[q[0]], P[q[2]] - P[q[0]]), N[q[0]]) < 0: q = q[::-1]
                if name not in skip: F += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
        # 깎은 모서리와 꼭짓점: 이웃 면의 점과 법선을 그대로 써서 둥글게 보인다
        def tri(*k):
            a, b, c = k
            n = N[a] + N[b] + N[c]
            F.append((a, b, c) if np.dot(np.cross(P[b] - P[a], P[c] - P[a]), n) > 0 else (a, c, b))
        for a in range(3):
            for b in range(a + 1, 3):
                c = 3 - a - b
                for sa in (-1, 1):
                    for sb in (-1, 1):
                        k = []
                        for sc in (-1, 1):
                            g = [0, 0, 0]; g[a] = sa; g[b] = sb; g[c] = sc
                            k += [ids[(a, sa, tuple(g))], ids[(b, sb, tuple(g))]]
                        if ch * 2 > .004: tri(k[0], k[1], k[2]); tri(k[1], k[3], k[2])
        if min(w, h, d) > .06:
            for g in np.ndindex(2, 2, 2):
                g = tuple(2 * i - 1 for i in g)
                tri(*[ids[(a, g[a], g)] for a in range(3)])
        P = np.array(P) @ R.T + [x, y, z]; N = np.array(N) @ R.T
        self.add(mat, P, N, U, F, tint, 0, dense)

    # 옆모습 [(반지름, 높이)]을 돌려 만든 그릇, 항아리, 종
    def lathe(self, x, y, z, prof, mat, seg=24, R=None, tint=None, glow=0, dense=None, sq=1.0, smooth=True):
        prof = np.array(prof, float); size = SIZE.get(mat, 1.0)
        if ((prof[1:, 0] + prof[:-1, 0]) ** 2 * np.diff(prof[:, 1])).sum() < -1e-9: prof = prof[::-1]   # 겉이 늘 바깥을 보게
        R = np.eye(3) if R is None else R
        d = np.diff(prof, axis=0); L = np.r_[0, np.cumsum(np.hypot(d[:, 0], d[:, 1]))]
        nn = np.stack([d[:, 1], -d[:, 0]], -1); nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-9)[:, None]
        rings = []   # (r, y, nr, ny, l)
        for i in range(len(prof) - 1):   # 30도 넘게 꺾이면 모서리로 남긴다
            for j, e in ((i, 0), (i + 1, 1)):
                n = nn[i].copy(); o = i - 1 if not e else i + 1
                if 0 <= o < len(nn) and nn[i] @ nn[o] > .8: n = n + nn[o]; n /= np.linalg.norm(n)
                rings.append((*prof[j], *n, L[j]))
        A = np.linspace(0, 2 * np.pi, seg + 1); off = rnd.random() * 5
        P, N, U, F, G = [], [], [], [], []
        rm = max(prof[:, 0].max(), 1e-3)
        g = glow if callable(glow) else (lambda t: glow)
        y0, y1 = prof[:, 1].min(), prof[:, 1].max()
        for r, yy, nr, ny, l in rings:
            for a in A:
                P.append((r * np.sin(a), yy, r * np.cos(a) * sq)); N.append((nr * np.sin(a), ny, nr * np.cos(a)))
                U.append((a * rm / size + off, l / size + off)); G.append(g((yy - y0) / max(y1 - y0, 1e-6)))
        n = seg + 1
        for i in range(0, len(rings), 2):
            for k in range(seg):
                a, b, c, e = i * n + k, i * n + k + 1, (i + 1) * n + k + 1, (i + 1) * n + k
                if rings[i][0] > 1e-6: F.append((a, b, c))
                if rings[i + 1][0] > 1e-6: F.append((a, c, e))
        self.add(mat, np.array(P) @ R.T + [x, y, z], np.array(N) @ R.T, U, F, rnd.uniform(.9, 1.1) if tint is None else tint, G, dense)

    def rod(self, x, y, z, r, h, mat, R=None, seg=10, **k):
        self.lathe(x, y, z, [(0, -h / 2), (r * .85, -h / 2), (r, -h / 2 + r * .15), (r, h / 2 - r * .15), (r * .85, h / 2), (0, h / 2)], mat, seg, R, **k)

    def tube(self, pts, r, mat, seg=8, **k):
        pts = np.array(pts, float)
        for a, b in zip(pts[:-1], pts[1:]):
            v = b - a; L = np.linalg.norm(v); v = v / L
            t = np.array([1., 0, 0]) if abs(v[0]) < .9 else np.array([0, 0, 1.])
            e = np.cross(v, t); e /= np.linalg.norm(e)
            self.lathe(*((a + b) / 2), [(r, -L / 2 - r * .2), (r, L / 2 + r * .2)], mat, seg, np.stack([e, v, np.cross(e, v)], 1), **k)

    # 고운 격자면. fn(s,t) → 자리. 물결치는 천, 흙벽, 깔개에 쓴다
    def sheet(self, fn, nu, nv, w, h, mat, tint=1, glow=0, both=False, dense=None, turn=False):
        S, T = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
        P = np.array([[fn(s, t) for s, t in zip(a, b)] for a, b in zip(S, T)], float)
        du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0)
        N = np.cross(du, dv); N /= np.maximum(np.linalg.norm(N, axis=-1), 1e-9)[..., None]
        size = SIZE.get(mat, 1.0); off = rnd.random() * 5
        U = np.stack([S * w, T * h], -1) / size + off
        if turn: U = U[..., ::-1]
        i = np.arange((nu + 1) * (nv + 1)).reshape(nv + 1, nu + 1)
        a, b, c, d = i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]
        F = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)])
        P, N, U = P.reshape(-1, 3), N.reshape(-1, 3), U.reshape(-1, 2)
        self.add(mat, P, N, U, F, tint, glow, dense)
        if both: self.add(mat, P - N * .003, -N, U, F[:, ::-1], tint, glow, dense)

    def prism(self, poly, z0, z1, mat, R=None, at=(0, 0, 0), tint=None, dense=None):
        """xy 평면의 다각형(반시계)을 z로 밀어 낸 조각"""
        poly = np.array(poly, float); n = len(poly); size = SIZE.get(mat, 1.0); R = np.eye(3) if R is None else R
        import mapbox_earcut as ec
        T = ec.triangulate_float64(poly, np.array([n], np.uint32)).reshape(-1, 3)
        P, N, U, F = [], [], [], []
        for zz, s in ((z1, 1), (z0, -1)):
            b = len(P)
            P += [(*p, zz) for p in poly]; N += [(0, 0, s)] * n; U += [p / size for p in poly]
            for t in T:
                p, q = poly[t[1]] - poly[t[0]], poly[t[2]] - poly[t[0]]; a = p[0] * q[1] - p[1] * q[0]
                F.append(tuple(b + (t if a * s > 0 else t[::-1])))
        for i in range(n):
            p, q = poly[i], poly[(i + 1) % n]; e = q - p; m = np.array([e[1], -e[0], 0]) / max(np.hypot(*e), 1e-9); b = len(P)
            P += [(*p, z0), (*q, z0), (*q, z1), (*p, z1)]; N += [m] * 4
            L = np.hypot(*e) / size; U += [(0, 0), (0, L), ((z1 - z0) / size, L), ((z1 - z0) / size, 0)]
            F += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
        self.add(mat, np.array(P) @ R.T + at, np.array(N) @ R.T, U, F, rnd.uniform(.9, 1.1) if tint is None else tint, 0, dense)

    # Poly Haven의 CC0 모델. 재질 이름은 m_<모델>
    def model(self, name, x, y, z, height=None, ry=0, width=None, tint=1.0, dense=.8, tris=4000, R=None, pick=None, squash=None):
        if (name, tris, pick) not in self.models: self.models[(name, tris, pick)] = load_model(name, tris, pick)
        for mat, P, N, U, F in self.models[(name, tris, pick)][1]:
            lo, hi = self.models[(name, tris, pick)][0]
            k = height / (hi[1] - lo[1]) if height else width / (hi[0] - lo[0]) if width else 1
            q = (P - [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]) * k * (squash or 1)
            M = rot(0, ry) if R is None else R
            self.add(mat, q @ M.T + [x, y, z], N @ M.T, U, F, tint, 0, dense)


CACHE = os.environ.get("PH_CACHE", "/tmp/ph/cache")
USED = {}


def load_model(name, tris, pick=None):
    import bpy, pickle
    keep = os.path.join(CACHE, "models", "%s_%d_%s.pkl" % (name, tris, pick))
    if os.path.exists(keep):
        box, out, used = pickle.load(open(keep, "rb")); USED.update(used); return box, out
    folder = os.path.join(CACHE, "models", name); gltf = os.path.join(folder, name + ".gltf")
    if not os.path.exists(gltf):
        info = json.loads(grab("https://api.polyhaven.com/files/" + name))["gltf"]["1k"]["gltf"]
        os.makedirs(folder, exist_ok=True)
        for rel, f in info["include"].items():
            p = os.path.normpath(os.path.join(folder, rel))
            if not p.startswith(folder): raise RuntimeError(rel)
            os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(grab(f["url"]))
        open(gltf, "wb").write(grab(info["url"]))
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=gltf)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH" and (not pick or pick in o.name)]
    total = sum(len(o.data.loop_triangles) or len(o.data.polygons) * 2 for o in meshes)
    out = []; lo = np.full(3, 1e9); hi = -lo
    for o in meshes:
        if total > tris:
            m = o.modifiers.new("d", "DECIMATE"); m.ratio = tris / total
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); me.calc_loop_triangles()
        W = np.array(o.matrix_world)
        n = len(me.loops)
        vi = np.zeros(n, int); me.loops.foreach_get("vertex_index", vi)
        co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
        nn = np.array([tuple(c.vector) for c in me.corner_normals]) @ np.linalg.inv(W[:3, :3]); nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-9)[:, None]
        uv = np.zeros(n * 2); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
        T = np.array([t.loops[:] for t in me.loop_triangles]); mi = np.array([t.material_index for t in me.loop_triangles])
        yup = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], -1)
        P, N = yup(co[vi]), yup(nn)
        lo = np.minimum(lo, P.min(0)); hi = np.maximum(hi, P.max(0))
        for s in np.unique(mi):
            key = o.material_slots[s].material.name.split(".")[0]
            mat = "m_" + key; t = T[mi == s]; ids, inv = np.unique(t, return_inverse=True)
            # 같은 점은 다시 합친다
            q = np.round(np.concatenate([P[ids], N[ids], uv[ids]], 1), 5); _, a, b = np.unique(q, axis=0, return_index=True, return_inverse=True)
            out.append((mat, P[ids][a], N[ids][a], uv[ids][a], b.reshape(-1)[inv.reshape(-1)].reshape(-1, 3)))
            USED[mat] = images(o.material_slots[s].material)
        e.to_mesh_clear()
    for o in new: bpy.data.objects.remove(o)
    pickle.dump(((lo, hi), out, {m: USED[m] for m, *_ in out}), open(keep, "wb"))
    print("모델", name, sum(len(f) for *_, f in out), "면", np.round(hi - lo, 2))
    return (lo, hi), out


def images(mat):
    """재질이 쓰는 그림 파일: 색, 법선, 거칠기·금속"""
    got = {}
    for n in mat.node_tree.nodes:
        if n.type == "TEX_IMAGE" and n.image:
            p = os.path.basename(n.image.filepath).lower()
            k = "a" if any(s in p for s in ("_diff", "_col", "albedo")) else "n" if "_nor" in p else "r" if any(s in p for s in ("_arm", "rough", "metal")) else None
            if k: got[k] = os.path.abspath(__import__("bpy").path.abspath(n.image.filepath))
    return got
