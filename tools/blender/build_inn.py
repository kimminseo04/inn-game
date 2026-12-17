# 천등여관 여관 건물 + 소품을 블렌더로 만들어 web/assets/inn.glb 로 내보낸다.
# 배치: UE판 InnLayout(= docs/art/interior/layout.md, Gemini)과 같은 방 목록. 소품: Gemini PR #26 댓글 7765013634.
# 실행: blender -b --factory-startup --python tools/blender/build_inn.py
# 좌표: 방 목록은 UE와 같은 cm (X=북, Y=동). 블렌더로는 x=동, y=북, z=위 (m).
# 게임(three.js)에서 쓰는 충돌 상자·등불·숨을 곳·잠금 위치는 web/assets/inn.json 에 함께 쓴다 (three 좌표: x=동, y=위, z=-북).
import bpy, bmesh, json, math, os, random
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "web", "assets")
WALL_H, WALL_T, DOOR_W, DOOR_H = 4.4, 0.2, 2.3, 2.85
UP = WALL_H + WALL_T                      # 한 층 높이 4.6m
rng = random.Random(1042)

# ---------------------------------------------------------------- 재질 (그림 파일 없이 코드로 만든 무늬)
NORMALS = {}   # 그림 이름 -> 요철(노멀) 지도
def save_img(name, rgb):
    size = rgb.shape[0]
    img = bpy.data.images.new(name, size, size)
    a = np.ones((size, size, 4), np.float32); a[..., :3] = rgb
    img.pixels.foreach_set(a[::-1].ravel())
    img.file_format = "JPEG"
    path = os.path.join("/tmp", name + ".jpg"); img.filepath_raw = path; img.save()
    img.filepath = path; img.reload(); img.pack()
    return img

def tex(name, fn, size=1024, bump=2.5):
    """무늬 그림 + 그 밝기를 높이로 본 요철 지도 (나뭇결 홈, 돌 틈, 종이 결이 빛에 살아난다)."""
    y, x = np.mgrid[0:size, 0:size] / size
    rgb = np.clip(fn(x, y), 0, 1)
    img = save_img(name, rgb)
    h = rgb @ np.array([.3, .59, .11])
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * size / 512 * bump   # 이어지는 무늬라 가장자리도 둘러 잰다
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * size / 512 * bump
    n = np.stack([-gx, gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    NORMALS[name] = save_img(name + "_n", n * .5 + .5)
    NORMALS[name].colorspace_settings.name = "Non-Color"
    return img

def noise(x, y, f, seed):
    r = np.random.RandomState(seed)
    out = np.zeros_like(x)
    for k in range(4):
        fx, fy, ph = r.uniform(.5, 1.5, 3) * f * (2 ** k)
        fx, fy = max(1, round(fx)), max(1, round(fy))          # 정수 주파수 = 그림 이음매가 안 보인다
        out += np.sin(x * fx * 6.283 + np.sin(y * fy * 6.283 + ph) * 2 + ph) / (2 ** k)
    return out * .5

def col(c, v):  # 색 c(0~255)에 밝기 v 배열을 곱한다
    return np.stack([np.full_like(v, c[i] / 255) * v for i in range(3)], -1)

def planks(c, rows=4, seed=1):
    def f(x, y):
        row = np.floor(y * rows)
        r = np.random.RandomState(seed).uniform(.85, 1.1, 64)
        shade = r[(row.astype(int) * 7) % 64]
        grain = .9 + .1 * noise(x * 1.0, y * 8 + row, 3, seed) + .05 * np.sin((x * 40 + noise(x, y, 2, seed) * 3) * 6.283)
        seam = np.where((y * rows) % 1 < .03, .55, 1.)
        joint = np.where(((x + row * .37) % 1) < .006, .6, 1.)
        return col(c, shade * grain * seam * joint)
    return f

def grain(c, seed=1):   # 가구·기둥 나무: 이음매 없는 결 (판자 줄무늬 대신)
    def f(x, y):
        w = noise(x * .5, y * 2, 2, seed) * 2.5
        rings = .5 + .5 * np.sin((y * 14 + w) * 6.283)
        fine = .04 * np.sin((y * 120 + noise(x, y, 6, seed + 1) * 4) * 6.283)
        knot = np.exp(-(((x * 3) % 1 - .5) ** 2 + ((y * 2) % 1 - .5) ** 2) * 300) * -.25
        return col(c, .86 + .16 * rings + fine + knot)
    return f

def flat(c, n=.06, seed=2):
    return lambda x, y: col(c, 1 + n * noise(x, y, 4, seed))

def tatami(x, y):
    weave = .92 + .08 * np.sin(y * 512 * 3.14159 / 3)
    edge = np.where((x % 1 < .04) | (x % 1 > .96), .5, 1.)
    c = col((176, 168, 112), weave * (1 + .05 * noise(x, y, 3, 5)))
    band = (x % 1 < .04) | (x % 1 > .96)
    c[band] = np.array([40, 52, 40]) / 255
    return c

def wallpaper(x, y):   # 붉은 잔무늬 벽지 (GPT 피드백 2026-12-16)
    u, v = (x * 12) % 1 - .5, ((y * 12) + np.floor(x * 12) * .5) % 1 - .5
    d = np.sqrt(u * u + v * v)
    motif = np.where((np.abs(d - .28) < .025) | ((np.abs(np.abs(u) - np.abs(v)) < .02) & (d < .18)), 1.1, 1.)
    stripe = np.where((x * 48) % 1 < .5, 1.0, .94)
    return col((72, 38, 32), motif * stripe * (1 + .05 * noise(x, y, 6, 3)))

def stone(x, y):
    u, v = x * 4, y * 4 + np.floor(x * 4) * .5
    seam = np.where((u % 1 < .03) | (v % 1 < .03), .55, 1.)
    r = np.random.RandomState(9).uniform(.8, 1.1, 256)
    tile = r[((np.floor(u) * 13 + np.floor(v) * 7) % 256).astype(int)]
    bulge = np.sin(np.pi * (u % 1)) * np.sin(np.pi * (v % 1)) ** .5   # 돌마다 가운데가 볼록
    return col((112, 112, 104), seam * tile * (.86 + .16 * bulge) * (1 + .08 * noise(x, y, 5, 9)))

def shoji(x, y):
    grid = np.where((x * 6 % 1 < .05) | (y * 4 % 1 < .05), .35, 1.)
    c = col((236, 226, 200), np.ones_like(x) * (1 + .03 * noise(x, y, 8, 4)))
    c[grid < 1] = np.array([86, 52, 30]) / 255
    return c

def metal(c, seed=11, ham=.08):    # 두드린 쇠·놋쇠: 얼룩과 잔 흠집
    def f(x, y):
        v = 1 + ham * noise(x, y, 6, seed) + .04 * noise(x * 3, y * 3, 12, seed + 1)
        scratch = np.where(np.abs(np.sin((x * 37 + y * 5) * 6.283)) > .995, 1.15, 1.)
        return col(c, v * scratch)
    return f

def lacquer(c, seed=12):       # 옻칠: 매끈하지만 붓결이 살짝
    return lambda x, y: col(c, 1 + .05 * noise(x, y * 6, 3, seed) + .03 * noise(x, y, 9, seed + 1))

def weave(c, n=48, seed=13):   # 천: 날실·씨실
    def f(x, y):
        wx = .5 + .5 * np.sin(x * n * 6.283); wy = .5 + .5 * np.sin(y * n * 6.283)
        over = np.where((np.floor(x * n) + np.floor(y * n)) % 2 == 0, wx, wy)
        return col(c, (.82 + .22 * over) * (1 + .06 * noise(x, y, 5, seed)))
    return f

def fiber(c, seed=14):         # 한지·종이: 섬유 결
    def f(x, y):
        v = 1 + .05 * noise(x, y, 6, seed) + .035 * np.sin((x * 90 + noise(x, y, 3, seed + 2) * 6) * 6.283)
        return col(c, v)
    return f

def glaze(c, seed=15):         # 도자기 유약: 흐름과 점
    def f(x, y):
        drip = .1 * noise(x * 2, y * .5, 3, seed)
        dots = np.where(noise(x, y, 40, seed + 3) > .7, .8, 1.)
        return col(c, (1 + drip) * dots)
    return f

def leafy(c, seed=16):
    def f(x, y):
        vein = np.where(np.abs(np.sin((x * 8 + noise(x, y, 2, seed) * 2) * 6.283)) < .06, 1.25, 1.)
        return col(c, vein * (1 + .15 * noise(x, y, 6, seed)))
    return f

MATS = {}
def mat(name, img=None, rgb=(1, 1, 1), rough=.7, metal=0., emit=None, emit_s=0., alpha=1., scale=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n = m.node_tree.nodes; b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if img:
        t = n.new("ShaderNodeTexImage"); t.image = img
        m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
        if img.name in NORMALS:
            tn = n.new("ShaderNodeTexImage"); tn.image = NORMALS[img.name]
            nm = n.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.
            m.node_tree.links.new(tn.outputs["Color"], nm.inputs["Color"]); m.node_tree.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    else:
        b.inputs["Base Color"].default_value = (*rgb, 1)
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_s
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        m.surface_render_method = "BLENDED"
    MATS[name] = (m, scale)
    return m

def srgb(*c): return tuple((v / 255) ** 2.2 for v in c)

def make_materials():
    mat("floor", tex("t_floor", planks((150, 96, 58), 6, 1), 1024, 3.), rough=.5, scale=.5)
    mat("panel", tex("t_panel", planks((70, 40, 26), 3, 2)), rough=.6, scale=.6)
    mat("wallpaper", tex("t_wallpaper", wallpaper), rough=.85, scale=.35)
    mat("plaster", tex("t_plaster", flat((196, 176, 146), .05, 3)), rough=.9, scale=.3)
    mat("ceiling", tex("t_ceiling", planks((92, 58, 38), 8, 6)), rough=.7, scale=.5)
    mat("cedar", tex("t_cedar", grain((112, 62, 38), 3), 1024, 2.), rough=.55, scale=.8)
    mat("dark", tex("t_dark", grain((52, 30, 22), 4), 1024, 2.), rough=.45, scale=.8)
    mat("tatami", tex("t_tatami", tatami), rough=.85, scale=1 / 1.8)
    mat("stone", tex("t_stone", stone, 1024, 4.), rough=.85, scale=.4)
    mat("shoji", tex("t_shoji", shoji), rough=.9, emit=srgb(255, 214, 160), emit_s=.15, scale=1.)
    mat("brass", tex("t_brass", metal((193, 140, 70), 11, .1), 512, 1.5), rough=.35, metal=1., scale=1.)
    mat("iron", tex("t_iron", metal((62, 58, 54), 17, .18), 512, 3.), rough=.6, metal=1., scale=1.)
    mat("red", tex("t_red", lacquer((150, 36, 26)), 512, 1.), rough=.35, scale=1.)
    mat("cloth", tex("t_cloth", weave((70, 50, 80)), 512, 4.), rough=.95, scale=2.)
    mat("paper", tex("t_paper", fiber((238, 214, 170)), 512, 2.), rough=.9, scale=1.)
    mat("lantern", rgb=srgb(240, 150, 80), rough=.8, emit=srgb(255, 140, 60), emit_s=1.2)
    mat("ember", rgb=srgb(255, 110, 40), rough=.8, emit=srgb(255, 90, 30), emit_s=6.)
    mat("water", rgb=srgb(40, 92, 88), rough=.03, alpha=.8)
    mat("milk", rgb=srgb(200, 196, 184), rough=.05, alpha=.8)
    mat("rose", rgb=srgb(130, 70, 72), rough=.05, alpha=.6)
    mat("blue", rgb=srgb(48, 72, 110), rough=.05, alpha=.6)
    mat("coal", tex("t_coal", metal((36, 34, 33), 18, .35), 512, 5.), rough=.95, scale=2.)
    mat("ceramic", tex("t_ceramic", glaze((68, 131, 126)), 512, 1.), rough=.25, scale=1.)
    mat("leaf", tex("t_leaf", leafy((70, 96, 52)), 512, 2.), rough=.7, scale=1.5)

# ---------------------------------------------------------------- 상자 모으기
GEOM = {}            # 재질 -> [(verts, faces, uvs)]
SOLIDS = []          # 충돌 상자 (three 좌표 min,max)
LAMPS, HIDES, GATES, SPOTS = [], [], [], {}

def solid(c, s):
    x, y, z = c; sx, sy, sz = s
    SOLIDS.append([round(x - sx / 2, 3), round(z - sz / 2, 3), round(-(y + sy / 2), 3),
                   round(x + sx / 2, 3), round(z + sz / 2, 3), round(-(y - sy / 2), 3)])

VIS = []   # 보이는 상자 (겹친 면 깜빡임 검사)
def box(c, s, m, collide=True):
    """c=중심(x동,y북,z위 m), s=크기. 무늬는 월드 좌표로 붙여서 상자끼리 이어진다."""
    x, y, z = c; sx, sy, sz = [max(v, .001) for v in s]
    if collide: solid(c, (sx, sy, sz))
    k = MATS[m][1]
    lo, hi = (x - sx / 2, y - sy / 2, z - sz / 2), (x + sx / 2, y + sy / 2, z + sz / 2)
    faces = [  # (축, 방향)
        (0, -1), (0, 1), (1, -1), (1, 1), (2, -1), (2, 1)]
    vs, fs, uvs = [], [], []
    for ax, d in faces:
        a, b = [i for i in range(3) if i != ax]
        p = hi[ax] if d > 0 else lo[ax]
        quad = []
        for ua, ub in ((0, 0), (1, 0), (1, 1), (0, 1)):
            v = [0, 0, 0]; v[ax] = p
            v[a] = (lo[a], hi[a])[ua]; v[b] = (lo[b], hi[b])[ub]
            quad.append(v)
        i0 = len(vs); vs += quad; fs.append((i0, i0 + 1, i0 + 2, i0 + 3))
        uv_axes = (a, b) if ax == 2 else ((0 if ax == 1 else 1), 2)
        uvs.append([(q[uv_axes[0]] * k, q[uv_axes[1]] * k) for q in quad])
    GEOM.setdefault(m, []).append((vs, fs, uvs))
    VIS.append((lo, hi, m))

def cyl(c, r, h, m, n=12, collide=True, ry=None):
    x, y, z = c; ry = ry or r
    if collide: solid(c, (2 * r, 2 * ry, h))
    vs, fs, uvs = [], [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        vs += [(x + r * math.cos(a), y + ry * math.sin(a), z - h / 2), (x + r * math.cos(a), y + ry * math.sin(a), z + h / 2)]
    for i in range(n):
        j = (i + 1) % n
        fs.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
        uvs.append([(i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, h), (i / n, h)])
    fs.append(tuple(2 * i + 1 for i in range(n))); uvs.append([(math.cos(2 * math.pi * i / n) * .5, math.sin(2 * math.pi * i / n) * .5) for i in range(n)])
    fs.append(tuple(2 * i for i in reversed(range(n)))); uvs.append([(0, 0)] * n)
    GEOM.setdefault(m, []).append((vs, fs, uvs))

PROFILES = {   # (반지름 비율, 높이 비율) 아래→위. 도는 모양(항아리·등·종)
    "jar":     [(0, 0), (.55, 0), (.8, .12), (1, .45), (.85, .78), (.45, .9), (.5, 1), (0, 1)],
    "pot":     [(0, 0), (.75, 0), (1, .35), (.95, .8), (1, .92), (.9, 1), (0, 1)],
    "barrel":  [(0, 0), (.86, 0), (1, .5), (.86, 1), (0, 1)],
    "bucket":  [(0, 0), (.8, 0), (1, .95), (.96, 1), (0, 1)],
    "lantern": [(0, 0), (.62, 0), (.62, .04), (.92, .22), (1, .5), (.92, .78), (.62, .96), (.62, 1), (0, 1)],
    "bell":    [(0, 0), (1, 0), (.92, .08), (.7, .35), (.62, .7), (.5, .9), (.2, 1), (0, 1)],
    "bowl":    [(0, 0), (.6, 0), (.9, .5), (1, 1), (.9, 1), (.55, .35), (0, .3)],
}
def lathe(c, r, h, m, prof="jar", n=20, ry=None):
    """옆면이 매끈한 회전체 (각진 원기둥 대신). c = 바닥 가운데."""
    x, y, z = c; ry = ry or r; P = PROFILES[prof]
    vs, fs, uvs = [], [], []
    for pr, pz in P:
        for i in range(n):
            a = 2 * math.pi * i / n
            vs.append((x + r * pr * math.cos(a), y + ry * pr * math.sin(a), z + h * pz))
    L = 0.
    for k in range(len(P) - 1):
        seg = math.hypot((P[k + 1][0] - P[k][0]) * r, (P[k + 1][1] - P[k][1]) * h)
        for i in range(n):
            j = (i + 1) % n
            a0, a1, b0, b1 = k * n + i, k * n + j, (k + 1) * n + i, (k + 1) * n + j
            if P[k][0] == 0 and P[k + 1][0] == 0: continue
            fs.append((a0, a1, b1, b0)); uvs.append([(i / n * 2, L), ((i + 1) / n * 2, L), ((i + 1) / n * 2, L + seg), (i / n * 2, L + seg)])
        L += seg
    GEOM.setdefault((m, "smooth"), []).append((vs, fs, uvs))

def blob(c, s, m, seed=0, n=10):
    """울퉁불퉁한 덩어리 (잎 뭉치·돌). 매끈하게 그린다."""
    x, y, z = c; r = random.Random(seed)
    vs, fs, uvs = [], [], []
    for i in range(n + 1):
        th = math.pi * i / n
        for j in range(2 * n):
            ph = 2 * math.pi * j / (2 * n); k = 1 + .18 * math.sin(3 * ph + seed) * math.sin(2 * th + seed * .7) + r.uniform(-.06, .06)
            vs.append((x + s[0] / 2 * k * math.sin(th) * math.cos(ph), y + s[1] / 2 * k * math.sin(th) * math.sin(ph), z + s[2] / 2 * k * math.cos(th)))
    for i in range(n):
        for j in range(2 * n):
            jj = (j + 1) % (2 * n)
            fs.append((i * 2 * n + j, (i + 1) * 2 * n + j, (i + 1) * 2 * n + jj, i * 2 * n + jj))
            uvs.append([(j / n, i / n), (j / n, (i + 1) / n), ((j + 1) / n, (i + 1) / n), ((j + 1) / n, i / n)])
    GEOM.setdefault((m, "smooth"), []).append((vs, fs, uvs))

def slope(a, b, w, h, m):
    """a→b 로 기울어진 막대 (충돌 없음, 난간용). y-z 평면 기울기만."""
    (x, y0, z0), (_, y1, z1) = a, b
    vs = []
    for yy, zz in ((y0, z0), (y1, z1)):
        for dx, dz in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
            vs.append((x + dx, yy, zz + dz))
    fs = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    L = math.hypot(y1 - y0, z1 - z0)
    uvs = [[(0, 0), (1, 0), (1, 1), (0, 1)]] * 2 + [[(0, 0), (0, L), (1, L), (1, 0)]] * 4
    GEOM.setdefault(m, []).append((vs, fs, uvs))

def P(X, Y, z=0.):   # UE cm (X북, Y동) -> 블렌더 m
    return (Y / 100, X / 100, z)

_DRESS = None
def prop(name, c, w, d, h):
    """dress.py 모양 규칙으로 소품 하나 (이름으로 모양: 궤짝·장·솥·식탁…). 충돌은 부른 쪽에서."""
    global _DRESS
    if _DRESS is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("dress", os.path.join(ROOT, "tools", "blender", "dress.py"))
        _DRESS = importlib.util.module_from_spec(spec); spec.loader.exec_module(_DRESS)
    _DRESS.make({"box": box, "cyl": cyl, "lathe": lathe, "blob": blob, "solid": solid, "LAMPS": LAMPS}, name, c[0], c[1], c[2] if len(c) > 2 else 0, w, d, h, False)

def lamp(c, drop=1.05, bright=1., big=False, k=1.):
    x, y, z = c
    box((x, y, z + drop / 2), (.03, .03, drop), "dark", False)
    R_, H_ = (.24 if not big else .45) * k, (.6 if not big else 1.1) * k
    if big: solid((x, y, z), (2 * R_, 2 * R_, H_))   # 큰 등은 2층 복도에서 몸이 뚫지 않게 충돌
    lathe((x, y, z - H_ / 2), R_, H_, "lantern", "lantern", 20)
    for s in (-1, 1):
        cyl((x, y, z + s * (.3 if not big else .56) * k), (.17 if not big else .32) * k, .05, "brass", 12, False)
    LAMPS.append([round(x, 2), round(z - .1, 2), round(-y, 2), bright])

def hide(c, s, name):
    x, y, z = c; sx, sy, sz = s
    HIDES.append({"name": name, "min": [x - sx / 2 - .6, z - sz / 2 - .2, -(y + sy / 2 + .6)],
                  "max": [x + sx / 2 + .6, z + sz / 2, -(y - sy / 2 - .6)]})

# ---------------------------------------------------------------- 방 목록 (UE InnLayout::DefaultInn 그대로)
ROOMS = [  # 이름, 층, X, Y, SX, SY, 문 N S E W
    ("Entrance", 0, -1200, 0, 400, 600, "N"),
    ("Hall", 0, 0, 0, 2000, 1600, "NSEW"),
    ("Bath", 0, 1900, 0, 1800, 1400, "S"),
    ("Banquet", 0, 0, -1400, 1600, 1200, "E"),
    ("Kitchen", 0, 0, 1300, 1200, 1000, "EW"),
    ("Boiler", -1, 0, 1300, 1200, 1000, ""),
    ("Gallery", 1, 0, 0, 2000, 1600, ""),
    ("Room5", 1, 800, -1100, 400, 600, "E"),
    ("Room6", 1, 400, -1100, 400, 600, "E"),
    ("Room7", 1, 0, -1100, 400, 600, "E"),
    ("Room8", 1, -400, -1100, 400, 600, "E"),
    ("Room9", 1, -800, -1100, 400, 600, "E"),
]
OPEN_ABOVE = {"Hall", "Boiler"}
OPEN_BELOW = {"Gallery", "Kitchen"}
NO_WALL = {"Gallery": "W"}
FLOOR_MAT = {"Bath": "stone", "Boiler": "stone", "Kitchen": "stone", "Entrance": "stone"}

def wall(a, b, z0, door, mat_low="panel", mat_up="wallpaper", height=WALL_H):
    """a,b = 벽 양 끝(블렌더 x,y). 아래 1m 짙은 판벽 + 위 벽지 (UE판 InnInterior와 같음)."""
    along_x = abs(b[0] - a[0]) > abs(b[1] - a[1])
    L = abs((b[0] - a[0]) if along_x else (b[1] - a[1]))
    o = (min(a[0], b[0]), min(a[1], b[1]))
    def seg(f, t, zf, zt):
        if t - f < .01 or zt - zf < .01: return
        mid = (o[0] + (f + t) / 2, a[1]) if along_x else (a[0], o[1] + (f + t) / 2)
        size = lambda h: ((t - f, WALL_T, h) if along_x else (WALL_T, t - f, h))
        lo_top = min(max(zf, 1.0), zt)
        if lo_top > zf: box((mid[0], mid[1], z0 + (zf + lo_top) / 2), size(lo_top - zf), mat_low)
        if zt > lo_top: box((mid[0], mid[1], z0 + (lo_top + zt) / 2), size(zt - lo_top), mat_up)
    if not door or L <= DOOR_W + .2:
        seg(0, L, 0, height); return
    d0 = (L - DOOR_W) / 2; d1 = d0 + DOOR_W
    seg(0, d0, 0, height); seg(d1, L, 0, height)
    seg(d0, d1, DOOR_H, height)
    # 문틀
    for t in (d0, d1):
        p = (o[0] + t, a[1]) if along_x else (a[0], o[1] + t)
        box((p[0], p[1], z0 + DOOR_H / 2), (.14, .3, DOOR_H) if along_x else (.3, .14, DOOR_H), "dark", False)

def build_rooms():
    for name, fl, X, Y, SX, SY, doors in ROOMS:
        z0 = fl * UP
        cx, cy, _ = P(X, Y); hx, hy = SY / 200, SX / 200      # 블렌더 x폭 = UE Y크기
        fm = FLOOR_MAT.get(name, "tatami" if name.startswith("Room") else "floor")
        if name not in OPEN_BELOW:
            box((cx, cy, z0 - WALL_T / 2), (2 * hx, 2 * hy, WALL_T), fm)
        if name not in OPEN_ABOVE:
            box((cx, cy, z0 + WALL_H - .03), (2 * hx, 2 * hy, .06), "plaster" if name in ("Bath", "Kitchen") else "ceiling")
            across = hy >= hx
            long = 2 * hy if across else 2 * hx
            nb = max(1, int(long / 1.6))
            for i in range(1, nb):
                t = -long / 2 + i * long / nb
                if across: box((cx, cy + t, z0 + WALL_H - .16), (2 * hx, .16, .2), "dark", False)
                else: box((cx + t, cy, z0 + WALL_H - .16), (.16, 2 * hy, .2), "dark", False)
        nw = NO_WALL.get(name, "")
        N, S, E, W = cy + hy, cy - hy, cx + hx, cx - hx
        lowm = "stone" if name in ("Bath", "Boiler") else "panel"
        upm = "plaster" if name in ("Bath", "Boiler", "Kitchen") else "wallpaper"
        if "N" not in nw: wall((W, N), (E, N), z0, "N" in doors, lowm, upm)
        if "S" not in nw: wall((W, S), (E, S), z0, "S" in doors, lowm, upm)
        if "E" not in nw: wall((E, S), (E, N), z0, "E" in doors, lowm, upm)
        if "W" not in nw: wall((W, S), (W, N), z0, "W" in doors, lowm, upm)
        # 기둥 (방 둘레, 문 앞은 비움)
        if name not in ("Gallery",):
            bays = max(1, round(2 * hy / 4.6))
            for i in range(bays + 1):
                y = S + (N - S) * i / bays
                for x, dkey in ((E - .17, "E"), (W + .17, "W")):
                    if abs(y - cy) < DOOR_W / 2 + .36 and dkey in doors: continue
                    if dkey in nw: continue
                    box((x, y, z0 + WALL_H / 2), (.31, .31, WALL_H), "cedar")
                    box((x, y, z0 + .16), (.4, .4, .32), "stone", False)
        # 등불 (홀은 2층 천장에서 큰 등불을 늘어뜨린다)
        if name != "Hall":
            nx, ny = max(1, math.ceil(2 * hx / 8.8)), max(1, math.ceil(2 * hy / 8.8))
            for i in range(nx):
                for j in range(ny):
                    tall = name == "Gallery"
                    x = cx + 2 * hx * ((i + .5) / nx - .5); y = cy + 2 * hy * ((j + .5) / ny - .5)
                    if tall:
                        lamp((x, y, z0 + WALL_H - 3.6), 3.6, 3., True)
                    else:
                        lamp((x, y, z0 + WALL_H - 1.05), 1.05, 1.)
        SPOTS[name] = {"floor": fl, "center": [cx, z0, -cy], "size": [2 * hx, 2 * hy]}

def build_specials():
    # 대계단: 로비 가운데 X 100→700(북쪽)으로 2층 발코니까지
    steps = math.ceil(UP / .18); run = 6. / steps
    for i in range(steps):
        top = (i + 1) * UP / steps
        y = 1 + (i + .5) * run
        box((0, y, top / 2), (4, run, top), "cedar")
        box((0, y, top - .01), (4, run * .96, .02), "red", False)        # 붉은 깔개
        if i % 4 == 0:
            for s in (-1, 1): box((s * 1.95, y, top + .5), (.1, .1, 1.0), "dark")
    for s in (-1, 1):
        slope((s * 1.95, 1, .18 + 1.0), (s * 1.95, 7, UP + 1.0), .12, .08, "dark")
        slope((s * 1.95, 1, .18 + .1), (s * 1.95, 7, UP + .1), .14, .3, "dark")
    # 2층 발코니 바닥 + 난간 (UE와 같음) + 5~9호실 앞 틈 메움
    z0 = UP; zf = z0 - WALL_T / 2; zr = z0 + .5
    box((0, 8.5, zf), (16, 3, WALL_T), "floor"); box((0, -8.5, zf), (16, 3, WALL_T), "floor")
    box((-6.5, 0, zf), (3, 14, WALL_T), "floor"); box((6.5, 0, zf), (3, 14, WALL_T), "floor")
    box((-8.5, 0, zf), (1.0, 20, WALL_T), "floor")
    for c, s in (((-3.5, 7, zr), (3, .08, 1)), ((3.5, 7, zr), (3, .08, 1)), ((0, -7, zr), (10, .08, 1)),
                 ((-5, 0, zr), (.08, 14, 1)), ((5, 0, zr), (.08, 14, 1))):
        box(c, s, "dark")
    # 난간 기둥
    for x in (-5, 5):
        for y in range(-7, 8, 2): box((x, y, zr), (.12, .12, 1.05), "cedar", False)
    # 주방 바닥(지하 계단 구멍) + 계단
    box((13, -1.1, -WALL_T / 2), (10, 9.8, WALL_T), "stone")
    box((8.25, 4.9, -WALL_T / 2), (.5, 2.2, WALL_T), "stone"); box((17.75, 4.9, -WALL_T / 2), (.5, 2.2, WALL_T), "stone")
    steps = math.ceil(UP / .18); run = 9. / steps
    for i in range(steps):
        top = -(i + 1) * UP / steps
        box((8.5 + (i + .5) * run, 4.9, (top - UP) / 2), (run, 2.2, top + UP), "stone")
    # 계단 구멍 남쪽 난간: 주방에서 옆으로 뛰어내려 지하로 가는 길을 막고, 입구(서쪽 1.3m)만 금줄로 막는다
    box((13.4, 3.8, .95), (8.2, .08, .08), "dark"); box((13.4, 3.8, .5), (8.2, .04, 1.0), "dark", False)
    solid((13.4, 3.8, .5), (8.2, .08, 1.0))
    for x in (9.3, 11.35, 13.4, 15.45, 17.5): box((x, 3.8, .5), (.1, .1, 1.0), "cedar", False)
    # 지하 보일러실 (Gemini: 철제 보일러, 증기 파이프, 석탄 수레, 공구 걸이판, 드럼통)
    zb = -UP
    cyl((12.5, -3, zb + 1.25), 1., 2.5, "iron", 16)                     # 보일러 2x2x2.5
    cyl((12.5, -3, zb + .5), .45, .4, "ember", 12, False)               # 아궁이 불빛
    box((12.5, -1.5, zb + 3.3), (.5, 3, .5), "iron")                    # 증기 파이프 0.5x3x0.5
    box((10.5, 1.5, zb + .45), (1.2, .8, .9), "cedar")                  # 석탄 수레
    box((10.5, 1.5, zb + .95), (1.1, .7, .12), "coal", False)
    box((17.85, -2, zb + 1.5), (.2, 1.5, 1.5), "cedar")                 # 공구 걸이판
    cyl((16.5, 2.5, zb + .6), .45, 1.2, "iron", 12)                     # 드럼통 (숨을 곳)
    hide((16.5, 2.5, zb + .6), (.9, .9, 1.2), "드럼통 뒤")
    LAMPS.append([12.5, zb + .6, 3., 2.5])

def build_props():
    # 로비(Hall): 안내 카운터, 등불 스탠드, 명록 탁자, 향로, 병풍(숨을 곳)
    box(P(-350, 520, .55), (3, 1, 1.1), "cedar"); box(P(-350, 520, 1.12), (3.1, 1.1, .05), "dark", False)
    for X, Y in ((-700, -700), (-700, 700), (700, -700), (700, 700)):
        x, y, _ = P(X, Y); box((x, y, .9), (.07, .07, 1.8), "dark"); box((x, y, .2), (.48, .48, .06), "dark")
        cyl((x, y, 1.74), .22, .48, "lantern", 10, False); LAMPS.append([round(x, 2), 1.74, round(-y, 2), .7])
    box(P(-600, -200, .35), (1.2, .6, .7), "cedar")
    cyl(P(-500, 0, .25), .22, .5, "brass", 12)   # GPT: 향로 축소
    box(P(-750, 600, .9), (.3, 2, 1.8), "red"); hide(P(-750, 600, .9), (.3, 2, 1.8), "병풍 뒤")
    # 홀 큰 등불 (2층 천장에서)
    for X, Y in ((-500, -400), (-500, 400), (300, -500), (300, 500)):
        x, y, _ = P(X, Y); lamp((x, y, 2 * UP - 4.4), 4.2, 3., True, 1.2)   # Gemini: 로비 등불 1.2배
    # Gemini 검토: 대들보 장식등 2개 (로비 남쪽), 2층 객실 문 앞 등불 (5~9호실)
    for Y in (-300, 300):
        x, y, _ = P(-750, Y); lamp((x, y, 2 * UP - 2.6), 2.4, 1.2)
    for X in (800, 400, 0, -400, -800):
        x, y, _ = P(X + 120, -770); lamp((x, y, UP + WALL_H - 1.6), 1.4, .8)
    # 대욕장: 탕 4개(UE와 같은 자리), 수건걸이, 분수대, 대나무 바구니, 창문 가림막(숨을 곳)
    for X, Y, A, B, m in ((-300, -360, 380, 430, "water"), (250, -365, 270, 280, "milk"),
                          (250, 365, 270, 280, "blue"), (-300, 350, 330, 320, "rose")):
        x, y, _ = P(1900 + X, Y); w, d = B / 100, A / 100
        box((x, y, .02), (w, d, .04), "stone", False)
        for s in (-1, 1):
            # 턱 .36m: 넘어 들어가고 다시 넘어 나올 수 있게 (민서: 탕에 들어가면 못 나옴)
            box((x + s * w / 2, y, .18), (.22, d + .22, .36), "stone"); box((x, y + s * d / 2, .18), (w, .22, .36), "stone")
        box((x, y, .3), (w - .2, d - .2, .02), m, False)
    box(P(1200, 500, .9), (.5, 1.5, 1.8), "cedar")
    cyl(P(2500, 0, .75), .5, 1.5, "stone")
    box(P(1200, -200, .4), (1, 1, .8), "cedar")
    box(P(1150, -620, 1.), (2.5, .2, 2.), "shoji"); hide(P(1150, -620, 1.), (2.5, .2, 2.), "창문 가림막 뒤")
    # 연회장: 식탁(숨을 곳), 방석, 대형 병풍(숨을 곳), 촛대 장식장, 술독
    box(P(0, -1400, .72), (1.2, 4, .06), "dark")
    for s in (-1, 1):
        for t in (-1, 1): box(P(t * 180, -1400 + s * 50, .35), (.08, .08, .7), "dark", False)
    hide(P(0, -1400, .37), (1.2, 4, .75), "연회 식탁 밑")
    for i in range(-3, 4):
        for s in (-1, 1): box(P(i * 55, -1400 + s * 95, .05), (.5, .5, .1), "cloth", False)
    box(P(500, -1900, 1.), (3, .4, 2), "red"); hide(P(500, -1900, 1.), (3, .4, 2), "대형 병풍 뒤")
    box(P(-600, -1900, .75), (.8, .5, 1.5), "cedar")
    for i in range(3): cyl(P(-650 + i * 80, -900, .45), .35, .9, "ceramic", 12)
    # 주방: 아궁이, 도마 식탁, 식재료 상자, 솥, 약재 찬장(숨을 곳)
    box(P(-400, 1650, .5), (2, 1.2, 1), "stone"); cyl(P(-400, 1650, 1.05), .4, .2, "ember", 12, False)
    solid(P(0, 1200, .4), (1.5, .8, .8)); prop("도마 식탁", P(0, 1200), 1.5, .8, .8)
    for i in range(3): solid(P(-450, 1000 + i * 90, .4), (.8, .8, .8)); prop("식재료 상자", P(-450, 1000 + i * 90), .8, .8, .8)
    solid(P(200, 1650, .35), (1, 1, .7)); prop("가마솥", P(200, 1650), 1, 1, .7)
    solid(P(-500, 1300, .75), (.4, 1.2, 1.5)); prop("약재 보관장", P(-500, 1300), .4, 1.2, 1.5); hide(P(-500, 1300, .75), (.4, 1.2, 1.5), "약재 찬장 뒤")
    LAMPS.append([*[round(v, 2) for v in (P(-400, 1650)[0], 1.2, -P(-400, 1650)[1])], 1.5])
    # 5~9호실: 다다미 침상, 찻상, 미닫이 옷장(숨을 곳), 족자, 종이 등불 (방 = 동서 6m x 남북 4m, 문은 동쪽)
    for X in (800, 400, 0, -400, -800):
        z = UP; y0 = X / 100
        box((-10.6, y0 - 1.15, z + .15), (2, 1.4, .3), "tatami")
        box((-9.4, y0 + 1.2, z + .15), (.8, .6, .3), "cedar")
        box((-13.55, y0 + 1.1, z + .9), (.6, 1.2, 1.8), "shoji"); hide((-13.55, y0 + 1.1, z + .9), (.6, 1.2, 1.8), "미닫이 옷장 안")
        box((-13.88, y0 - .6, z + 1.6), (.05, .6, 1.2), "paper", False)
        cyl((-12.5, y0 + 1.5, z + .25), .2, .5, "lantern", 10, False)
    # 주방 뒷문 밖 툇마루 (4단계 나루터 길 앞에서 막힘, 떨어지지 않게 난간과 벽)
    box((19.1, 0, -.1), (2.2, 3.4, .2), "cedar")
    for sy in (-1, 1):
        box((19.1, sy * 1.7, .55), (2.2, .1, 1.1), "dark")
    for sy in (-1, 1): box((20.25, sy * 1.225, 2.2), (.1, .95, 4.4), "shoji")   # 가운데 1.5m는 물길 입구
    box((20.25, 0, 3.3), (.1, 1.5, 2.2), "shoji")
    LAMPS.append([19.1, 2.2, 0., .8])
    build_waterway()
    # 현관: 신발장
    box(P(-1250, -260, .5), (.5, 2.5, 1), "cedar")

def build_waterway():
    """4단계: 주방 배수 물길 → 나루터 빈 매표소 (Gemini PR #35: 길이 1200, 폭 150, 우측 90도 ㄴ자 1회,
    이끼 낀 돌벽, 낡은 나무 배수관, 깨진 사케 병, 녹슨 쇠창살)."""
    H, W = 2.4, 1.5
    legs = [((20.3, -.75), (27.3, .75)), ((25.8, -5.8), (27.3, -.75))]   # 동쪽 7m, 오른쪽(남) 5m
    for (x0, y0), (x1, y1) in legs:
        cx, cy, sx, sy = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
        box((cx, cy, -.1), (sx, sy, .2), "stone")
        box((cx, cy, H + .1), (sx, sy, .2), "dark")
    # 벽: 첫 구간 북벽, 남벽(꺾이는 곳 제외), 끝벽 / 둘째 구간 서벽, 동벽
    for c, sz in (((23.8, .8), (7.1, .1)), ((23.05, -.8), (5.5, .1)), ((27.35, -2.5), (.1, 6.6)),
                  ((25.75, -3.3), (.1, 5.0))):
        box((c[0], c[1], H / 2), (sz[0], sz[1], H), "stone")
    # 물: 북벽을 따라 흐르는 얕은 도랑, 꺾여서 동벽을 따라
    box((23.8, .55, .02), (7.0, .4, .03), "water", False); box((27.05, -3.0, .02), (.4, 5.0, .03), "water", False)
    # 낡은 나무 배수관 (남벽 위), 깨진 사케 병, 이끼 덩이
    box((23.0, -.68, 1.9), (5.2, .16, .16), "cedar", False)
    for x in (21.0, 23.0, 25.0): box((x, -.68, 1.0), (.08, .08, 1.8), "cedar", False)
    for i, (x, y) in enumerate(((22.2, -.55), (22.4, -.4), (26.0, -2.0), (26.2, -4.6))):
        cyl((x, y, .12 if i % 2 else .06), .05, .24 if i % 2 else .12, "ceramic", 8, False)
    # 녹슨 쇠창살: 꺾이는 곳 너머 동쪽 끝(물이 빠지는 구멍)과 매표소 앞 머리 위
    for k in range(5): box((27.3, -.6 + .3 * k, .6), (.04, .04, 1.2), "iron", False)
    box((27.3, 0, 1.2), (.06, 1.5, .06), "iron", False)
    # 나루터 빈 매표소 (3 x 3m, 낮은 계산대)
    box((26.5, -7.3, -.1), (3.2, 3.0, .2), "floor"); box((26.5, -7.3, H + .1), (3.2, 3.0, .2), "dark")
    for c, sz in (((24.95, -7.3), (.1, 3.0)), ((28.05, -6.0), (.1, .4)), ((28.05, -8.55), (.1, .5)), ((26.5, -8.75), (3.2, .1)),
                  ((25.35, -5.8), (.8, .1)), ((27.65, -5.8), (.8, .1))):
        box((c[0], c[1], H / 2), (sz[0], sz[1], H), "panel")
    box((28.05, -7.25, 2.0 + (H - 2.0) / 2), (.1, 2.1, H - 2.0), "panel")      # 동쪽 출구(2x2m) 위 벽
    box((26.5, -8.2, .5), (2.4, .5, 1.0), "cedar")
    box((26.5, -8.2, 1.02), (2.5, .6, .04), "dark", False)
    for x in (25.9, 27.1): box((x, -8.6, 1.6), (.5, .02, .3), "paper", False)   # 빛바랜 운항표
    LAMPS.append([22.0, 2.0, 0., .45]); LAMPS.append([26.5, 2.0, 3.2, .45]); LAMPS.append([26.5, 2.1, 7.3, .6])
    build_voice_market()


def build_voice_market():
    """5단계 목소리 장터 (Gemini PR #35): 매표소 출구 2x2m → 폭 3m 석조 회랑 8m → 왼쪽 90도 6m → 광장 6x6m, 가운데 울림 동상.
    매표소 북쪽은 들어온 입구라서 출구는 동쪽 벽에 냈다."""
    H = 3.2
    for (x0, y0), (x1, y1) in (((28.1, -8.8), (36.1, -5.8)), ((33.1, -5.8), (36.1, .2))):
        cx, cy, sx, sy = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
        box((cx, cy, -.1), (sx, sy, .2), "stone"); box((cx, cy, H + .1), (sx, sy, .2), "dark")
    for c, sz in (((32.1, -8.85), (8.1, .1)), ((30.6, -5.75), (5.0, .1)), ((36.15, -4.3), (.1, 9.1)), ((33.05, -2.8), (.1, 6.0))):
        box((c[0], c[1], H / 2), sz + (H,), "stone")
    # 광장 6x6 (지붕 없음, 높은 돌담)
    box((34.6, 3.2, -.1), (6.0, 6.0, .2), "stone")
    for c, sz in (((31.6, 3.2), (.1, 6.0)), ((37.6, 3.2), (.1, 6.0)), ((32.6, 6.2), (2.0, .1)), ((36.6, 6.2), (2.0, .1)), ((32.35, .2), (1.5, .1)), ((36.85, .2), (1.5, .1))):
        box((c[0], c[1], 2.0), sz + (4.0,), "stone")
    box((34.6, 3.2, .3), (1.2, 1.2, .6), "stone"); cyl((34.6, 3.2, 1.4), .35, 1.6, "stone", 12, True)   # 울림 동상 받침·몸
    cyl((34.6, 3.2, 2.35), .45, .3, "iron", 12, False, .45)
    # 만물상 노점 (목소리 매입 장부는 story.json)
    box((32.6, 5.3, .45), (1.6, .7, .9), "cedar"); box((32.6, 5.3, .92), (.5, .35, .06), "paper", False); box((32.6, 5.3, 1.9), (1.8, .9, .06), "cloth", False)
    for x in (31.85, 33.35): box((x, 5.3, 1.4), (.06, .06, 1.0), "cedar", False)
    box((34.6, 8.2, -.1), (2.0, 4.0, .2), "cedar"); [box((x, 8.2, .55), (.08, 4.0, 1.1), "dark") for x in (33.6, 35.6)]; box((34.6, 6.3, 2.2), (2.0, .05, 1.2), "cloth", False)   # 목교, 차단막 천
    LAMPS.append([31.0, 2.4, 7.3, .5]); LAMPS.append([34.6, 2.4, 3.0, .5]); LAMPS.append([34.6, 3.0, -3.2, .8])
    build_flooded_village()


def build_flooded_village():
    """6단계 수몰 마을 (Gemini PR #35): 길이 1200, 폭 450, 우측 90도, 높이 차 -30cm 내리막.
    목교 끝에서 북쪽 7m(처음 3m 내리막) → 오른쪽(동) 5m. 동쪽 구간 남쪽 3m는 저지대(밤에 물 +40cm), 북쪽 1.5m는 돌 둑길(우회로)."""
    WH = 3.0
    # 북쪽 구간 바닥: 내리막 10칸(3cm씩) + 평지
    for i in range(10):
        top = -.03 * (i + 1); box((34.6, 10.35 + .3 * i, (top - .2) / 2), (4.5, .3, top + .2), "stone")
    box((34.6, 15.2, -.4), (4.5, 4.0, .2), "stone")
    # 동쪽 구간: 저지대 + 둑길
    box((39.35, 14.2, -.4), (5.0, 3.0, .2), "stone")
    box((39.35, 16.45, -.125), (5.0, 1.5, .35), "stone")
    # 돌담
    for c, sz in (((32.3, 13.7), (.1, 7.1)), ((37.1, 17.25), (9.6, .1)), ((36.9, 11.45), (.1, 2.5)), ((39.4, 12.65), (5.0, .1)),
                  ((41.9, 14.2), (.1, 3.0)), ((32.95, 10.2), (1.3, .1)), ((36.25, 10.2), (1.3, .1))):
        box((c[0], c[1], WH / 2 - .3), sz + (WH,), "stone")
    # 물때(최고 수위선) 띠: 입구 서쪽 돌담
    box((32.36, 12.0, .9), (.02, 2.4, .12), "coal", False)
    # 무너진 집 두 채 (저지대 안)
    for x in (38.2, 40.6):
        box((x, 13.3, .5), (1.4, .9, 1.4), "dark"); box((x, 13.3, 1.3), (1.6, 1.1, .1), "cedar", False)
    # 선착장 안내판 (둑길 끝)
    box((41.0, 17.05, .7), (.08, .08, 1.3), "cedar", False); box((41.0, 17.0, 1.2), (.8, .04, .5), "paper", False)
    LAMPS.append([34.6, 2.2, -12.0, .45]); LAMPS.append([39.4, 2.2, -16.4, .5])
    build_bell_tower()


def build_bell_tower():
    """7단계 종루 (Gemini PR #35): 높이 12m, 3층(0 / 4.6 / 9.2m), 돌계단 48개(층마다 24 = 12+12, 벽을 따라 꺾임).
    둑길 끝(동쪽)에서 들어간다. 1→2층: 남벽 따라 동쪽, 동벽 따라 북쪽. 2→3층: 북벽 따라 서쪽, 서벽 따라 남쪽."""
    X0, X1, Y0, Y1, B = 42.5, 48.5, 13.45, 19.45, 1.2      # 탑 안쪽, 계단 폭
    R = UP / 24
    box((42.2, 16.45, -.125), (.6, 1.5, .35), "stone")          # 둑길 → 탑 문턱
    box(((X0 + X1) / 2, (Y0 + Y1) / 2, -.1 + .05), (X1 - X0, Y1 - Y0, .2), "stone")
    def flight(x, y, dx, dy, base, w):   # 12칸, (x,y)=첫 칸 중심, (dx,dy)=칸 간격
        for i in range(12):
            top = base + R * (i + 1)
            box((x + dx * i, y + dy * i, (top + base - .1) / 2), (w[0], w[1], top - base + .1), "stone")
    b0 = .05
    flight(X0 + .25, Y0 + B / 2, .3, 0, b0, (.3, B))                       # 남벽 따라 동쪽
    box((X1 - 1.15, Y0 + B / 2, b0 + 12 * R - .1), (2.3, B, .2), "stone")   # 남동 층계참
    flight(X1 - B / 2, Y0 + B + .15, 0, .3, b0 + 12 * R, (B, .3))          # 동벽 따라 북쪽
    f1 = b0 + UP
    box(((X0 + X1 - B) / 2, (Y0 + B + Y1) / 2, f1 - .1), (X1 - X0 - B, Y1 - Y0 - B, .2), "floor")   # 2층 바닥
    box((X1 - B / 2, Y1 - B / 2, f1 - .1), (B, B, .2), "floor")                                       # 북동 층계참
    flight(X1 - B - .15, Y1 - B / 2, -.3, 0, f1, (.3, B))                  # 북벽 따라 서쪽 (2층 바닥 위)
    box((X0 + B / 2, Y1 - B / 2, f1 + 6 * R), (B, B, 12 * R), "stone")  # 북서 층계참 (기둥)
    flight(X0 + B / 2, Y1 - B - .15, 0, -.3, f1 + 12 * R, (B, .3))         # 서벽 따라 남쪽
    f2 = b0 + 2 * UP
    box(((X0 + B + X1) / 2, (Y0 + Y1 - B) / 2, f2 - .1), (X1 - X0 - B, Y1 - Y0 - B, .2), "floor")   # 3층 바닥
    box((X0 + B / 2, Y0 + B / 2, f2 - .1), (B, B, .2), "floor")                                       # 남서 층계참
    # 벽(12m), 들어오는 문(서벽 1.5m), 3층 동벽 문(8단계로), 지붕
    H = 12.
    box((X0 - .05, (Y0 + 15.7) / 2, H / 2), (.1, 15.7 - Y0, H), "plaster"); box((X0 - .05, (17.2 + Y1) / 2, H / 2), (.1, Y1 - 17.2, H), "plaster")
    box((X0 - .05, 16.45, (2.2 + H) / 2), (.1, 1.5, H - 2.2), "plaster")
    box(((X0 + X1) / 2, Y0 - .05, H / 2), (X1 - X0 + .2, .1, H), "plaster"); box(((X0 + X1) / 2, Y1 + .05, H / 2), (X1 - X0 + .2, .1, H), "plaster")
    box((X1 + .05, (Y0 + 15.7) / 2, H / 2), (.1, 15.7 - Y0, H), "plaster"); box((X1 + .05, (17.2 + Y1) / 2, H / 2), (.1, Y1 - 17.2, H), "plaster")
    box((X1 + .05, 16.45, f2 / 2), (.1, 1.5, f2), "plaster"); box((X1 + .05, 16.45, (f2 + 2.2 + H) / 2), (.1, 1.5, H - f2 - 2.2), "plaster")
    box(((X0 + X1) / 2, (Y0 + Y1) / 2, H + .1), (X1 - X0 + .4, Y1 - Y0 + .4, .2), "dark")
    # 3층 동쪽 문 밖 작은 난간 (8단계 수문 쪽, 금줄)
    box((49.3, 16.45, f2 - .1), (1.5, 2.0, .2), "cedar")
    for y in (15.45, 17.45): box((49.3, y, f2 + .55), (1.5, .08, 1.1), "dark")
    # 종 (3층 천장에 매달림)
    cyl((45.5, 16.45, f2 + 2.0), .55, .9, "brass", 16, False, .55); box((45.5, 16.45, f2 + 2.6), (.06, .06, .4), "iron", False)
    for z in (1.8, f1 + 1.8, f2 + 1.6): LAMPS.append([45.0, round(z, 2), -16.0, .55])
    build_return_ferry(f2)
    build_stage_props(f2)


def build_return_ferry(f2):
    """8단계 돌아오는 나루 (Gemini PR #35): 종루 동쪽 문 밖 → 수문 제어실(800x600, 높이 400) → 마른 길(1500 x 200, 계단으로 내려감)
    → 나룻배 선착장(500x400)."""
    X0, X1, Y0, Y1, H = 50.1, 58.1, 13.45, 19.45, 4.0
    box(((X0 + X1) / 2, (Y0 + Y1) / 2, f2 - .1), (X1 - X0, Y1 - Y0, .2), "floor")
    box(((X0 + X1) / 2, (Y0 + Y1) / 2, f2 + H + .1), (X1 - X0, Y1 - Y0, .2), "dark")
    top = f2 + H
    box((X0 - .05, (Y0 + 15.7) / 2, (f2 + top) / 2), (.1, 15.7 - Y0, H), "panel"); box((X0 - .05, (17.2 + Y1) / 2, (f2 + top) / 2), (.1, Y1 - 17.2, H), "panel")
    box((X0 - .05, 16.45, (f2 + 2.2 + top) / 2), (.1, 1.5, H - 2.2), "panel")
    box((X1 + .05, (Y0 + Y1) / 2, (f2 + top) / 2), (.1, Y1 - Y0, H), "panel"); box(((X0 + X1) / 2, Y0 - .05, (f2 + top) / 2), (X1 - X0, .1, H), "panel")
    box(((X0 + 53.1) / 2, Y1 + .05, (f2 + top) / 2), (53.1 - X0, .1, H), "panel"); box(((55.1 + X1) / 2, Y1 + .05, (f2 + top) / 2), (X1 - 55.1, .1, H), "panel")
    box((54.1, Y1 + .05, (f2 + 2.2 + top) / 2), (2.0, .1, H - 2.2), "panel")
    # 제어실 소품: 수문 톱니바퀴, 메인 레버(동쪽), 보조 빗장(서쪽, 소리 자리)
    cyl((54.1, Y0 + .3, f2 + 2.0), .9, .15, "iron", 16, False, .9)
    box((56.8, 18.5, f2 + .5), (.12, .12, 1.0), "iron"); box((56.8, 18.35, f2 + 1.05), (.06, .4, .06), "cedar", False)
    box((51.5, 19.2, f2 + 1.0), (.8, .12, .12), "iron"); box((51.5, 19.3, f2 + 1.0), (.2, .1, .6), "iron")
    # 마른 길: 북쪽으로 15m, 50칸 계단으로 땅까지
    n, run = 50, .3; rise = (f2 - .05) / n
    for i in range(n):
        t = f2 - rise * (i + 1)
        box((54.1, Y1 + run * (i + .5), (t - .2) / 2), (2.0, run, t + .2), "stone")
    L = n * run
    for x in (53.0, 55.2): box((x, Y1 + L / 2, f2 / 2 + .6), (.2, L, f2 + 1.2), "stone")
    # 선착장 5x4 + 난간, 물, 나룻배
    box((54.1, Y1 + L + 2.0, -.05), (5.0, 4.0, .2), "cedar")
    for c, sz in (((51.6, Y1 + L + 2.0), (.08, 4.0)), ((56.6, Y1 + L + 2.0), (.08, 4.0)), ((54.1, Y1 + L + 4.0), (5.0, .08))):
        box((c[0], c[1], .55), sz + (1.0,), "dark")
    box((54.1, Y1 + L + 8.0, -.3), (16.0, 12.0, .02), "water", False)
    box((54.1, Y1 + L + 3.0, .3), (1.4, 1.6, .4), "cedar"); box((54.1, Y1 + L + 3.0, .58), (.5, .4, .3), "dark")
    LAMPS.append([54.1, round(f2 + 3.0, 2), -16.45, .6]); LAMPS.append([54.1, 5.0, -(Y1 + L / 2), .5]); LAMPS.append([54.1, 2.0, -(Y1 + L + 2.0), .6])


def build_stage_props(f2):
    """4~8단계 소품 (Gemini PR #35 댓글 크기·자리 그대로, 위치는 각 공간 안에서 Claude가 잡음)."""
    # 1 물길: 젖은 밧줄(바닥 벽쪽), 깨진 도자기(구석), 녹슨 표지판(벽)
    cyl((24.5, -.5, .05), .3, .1, "cloth", 14, False, .2); cyl((24.5, -.5, .12), .18, .05, "cloth", 12, False, .12)
    cyl((27.0, -5.5, .15), .2, .3, "ceramic", 10, False, .15); box((26.85, -5.3, .04), (.12, .1, .06), "ceramic", False)
    box((25.82, -3.0, 1.4), (.03, .5, .8), "iron", False)
    # 2 매표소: 나무 안내판(벽), 낡은 장부(계산대 가운데), 동전 통(구석)
    box((25.02, -7.0, 1.5), (.03, .3, .5), "cedar", False)
    box((26.5, -8.2, 1.06), (.4, .3, .04), "paper", False)
    box((25.3, -8.45, .1), (.2, .2, .2), "brass", False)
    # 3 목소리 장터: 가판대 천막(1.5x1.5), 빈 유리병(구석), 청동 저울(구석)
    for dx in (-.7, .7):
        for dy in (-.7, .7): box((36.3 + dx, 4.6 + dy, 1.05), (.06, .06, 2.1), "cedar")
    box((36.3, 4.6, 2.12), (1.5, 1.5, .06), "red", False); box((36.3, 4.6, .4), (1.2, .6, .8), "cedar")
    for i, (x, y) in enumerate(((37.2, .6), (36.95, .55), (37.25, .85))): cyl((x, y, .25 - .05 * i), .1, .5 - .1 * i, "water", 10, False)
    box((32.0, .6, .1), (.3, .2, .2), "brass", False); box((32.0, .6, .45), (.04, .04, .5), "brass", False); box((32.0, .6, .7), (.4, .03, .03), "brass", False)
    # 4 수몰 마을: 반쯤 잠긴 우물(가운데), 젖은 목재 상자(구석), 마당 등불(벽)
    cyl((34.6, 15.4, -.0), .5, .6, "stone", 16); cyl((34.6, 15.4, .29), .38, .02, "water", 16, False)
    box((33.0, 16.7, -.05), (.5, .5, .5), "cedar"); box((33.45, 16.75, -.15), (.4, .4, .3), "cedar")
    box((32.45, 14.0, 1.6), (.3, .3, .6), "lantern", False); LAMPS.append([32.6, 1.6, -14.0, .4])
    # 5 종루: 청동 종(이미 있음), 타종대(구석), 낡은 방석(구석)
    box((48.0, 13.9, f2 + .4), (.4, .4, .8), "cedar"); box((47.6, 13.9, f2 + .8), (.8, .08, .08), "cedar", False)
    cyl((44.4, 14.0, f2 + .04), .3, .08, "cloth", 12, False)
    # 6 제어실: 철제 책상(가운데, 단서 책상 위 철판), 벽걸이 기압계(벽), 윤활유 통(구석)
    box((54.1, 16.0, f2 + .78), (1.2, .7, .05), "iron", False)
    box((52.0, 13.52, f2 + 1.6), (.3, .03, .3), "brass", False); box((52.0, 13.5, f2 + 1.6), (.22, .02, .22), "paper", False)
    cyl((57.6, 13.9, f2 + .25), .2, .5, "iron", 12)
    # 7 선착장: 계류 말뚝(구석), 구명 링(벽쪽), 그물망(구석)
    for x in (51.9, 56.3): cyl((x, 38.2, .4), .15, .8, "cedar", 10)
    cyl((56.1, 35.0, .1), .3, .08, "red", 16, False)
    box((52.3, 34.9, .07), (1.0, .8, .04), "cloth", False)


def build_clue_props():
    """조사 물건 (UE판 InnGameMode의 Part 모양 그대로). 위치는 web/data/story.json."""
    story = json.load(open(os.path.join(ROOT, "web", "data", "story.json"), encoding="utf-8"))
    for pl in story["places"]:
        if pl.get("who") or pl.get("prop") is False: continue
        X, Y = pl["at"]; zf = pl.get("floor", 0) * UP
        name, g = pl["name"], pl.get("grant", "")
        def part(o, sz, m, round_=False):
            c = P(X + o[0], Y + o[1], zf + (80 + o[2]) / 100)
            if round_: cyl(c, sz[1] / 200, sz[2] / 100, m, 12, False, sz[0] / 200)
            else: box(c, (sz[1] / 100, sz[0] / 100, sz[2] / 100), m, False)
        if pl.get("wall"):   # 벽에 붙인 종이 (공구 걸이판 위)
            part((0, 0, 70), (40, 3, 55), "paper"); part((0, -1, 92), (30, 2, 4), "red")
            continue
        for i in (-1, 1):
            for j in (-1, 1): part((21 * i, 27 * j, -45), (5, 5, 70), "cedar")
        part((0, 0, -8), (56, 65, 4), "cedar")
        solid(P(X, Y, zf + .37), (.65, .56, .74))
        if g == "Tea" or name == "오래된 찻상":
            for i in (-1, 1):
                part((0, 14 * i, -5), (18, 18, 2), "dark", True)
                part((0, 14 * i, 1), (12, 12, 10), "paper" if i < 0 else "ceramic", True)
                part((0, 14 * i, 6), (10, 10, 1), "cedar", True)
        elif g == "Glove":
            part((0, 0, -4), (15, 15, 4), "cedar")
            for i in range(4): part((11, 3.5 * i - 5, -4), (10 - abs(2 - i), 3, 3), "cedar")
            part((5, -9, -4), (10, 4, 4), "cedar")
            part((-6, 0, -1), (3, 20, 3), "paper")
        elif g in ("Tickets", "Paper", "Bracelet", "TwinSeaTicket"):
            tag = g == "Bracelet"
            part((0, 0, -4), (22, 34, 3), "brass" if tag else "paper")
            if g == "Paper": part((2, 2, -2), (9, 9, 1), "dark", True)
            if g == "TwinSeaTicket": part((-20, 0, 6), (12, 12, 22), "lantern", True)
            part((0, 0, -1), (9, 9, 1), "dark" if tag else "red", True)
        elif name == "돌베개":
            for i in range(7): part((0, 0, -5 + 3 * i), (31, 42, 2.7), "paper")
            part((0, 0, 20), (23, 32, 11), "stone", True)
        elif name in ("꽃잎 건조대", "창호지 수선함"):
            for i in range(-2, 3): part((0, 10 * i, 1), (9, 9, 3 if name == "꽃잎 건조대" else 14), "red" if i % 2 else "paper", True)
        else:
            part((0, -12, -2), (32, 22, 8), "cloth"); part((0, 12, -2), (32, 22, 8), "red")

def zfight_report():
    """다른 재질 두 상자가 같은 평면·같은 방향 면을 겹쳐 가지면 화면에서 깜빡인다 (민서: 벽 그래픽 깨짐)."""
    n = 0; ex = []
    by = {}
    for i, (lo, hi, m) in enumerate(VIS):
        for ax in range(3):
            for d, p in ((-1, lo[ax]), (1, hi[ax])):
                by.setdefault((ax, d, round(p, 2)), []).append(i)
    for (ax, d, p), ids in by.items():
        if len(ids) < 2: continue
        a, b = [k for k in range(3) if k != ax]
        for ii in range(len(ids)):
            for jj in range(ii + 1, len(ids)):
                A, B = VIS[ids[ii]], VIS[ids[jj]]
                if A[2] == B[2]: continue
                oa = min(A[1][a], B[1][a]) - max(A[0][a], B[0][a]); ob = min(A[1][b], B[1][b]) - max(A[0][b], B[0][b])
                if oa > .01 and ob > .01:
                    n += 1
                    if len(ex) < 40: ex.append((ax, d, p, A[2], B[2], round(oa * ob, 2), [round(v, 2) for v in A[0]]))
    print("ZFIGHT", n)
    for e in ex: print("ZF", e)

NO_BEVEL = {"floor", "wallpaper", "plaster", "ceiling", "tatami", "water", "milk", "rose", "blue", "panel"}
def finish():
    zfight_report()
    coll = bpy.context.scene.collection
    for key, parts in GEOM.items():
        m, smooth = (key[0], True) if isinstance(key, tuple) else (key, False)
        me = bpy.data.meshes.new("inn_" + m + ("_s" if smooth else ""))
        bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
        for vs, fs, uvs in parts:
            bv = [bm.verts.new(v) for v in vs]
            for f, uv in zip(fs, uvs):
                try: face = bm.faces.new([bv[i] for i in f])
                except ValueError: continue
                for loop, t in zip(face.loops, uv): loop[uvl].uv = t
                face.smooth = smooth
        if smooth: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if m not in NO_BEVEL and not smooth:   # 모서리를 1cm 깎아 빛이 걸리게 (상자 같은 칼날 모서리 없애기)
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=.01, offset_type="OFFSET", segments=1, profile=.5,
                            affect="EDGES", clamp_overlap=True)
        bm.to_mesh(me); bm.free()
        me.materials.append(MATS[m][0])
        ob = bpy.data.objects.new(me.name, me); coll.objects.link(ob)
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "inn.glb"), export_format="GLB",
                              export_image_format="JPEG", export_lights=False, export_cameras=False)
    data = {"solids": SOLIDS, "lamps": LAMPS, "hides": HIDES, "rooms": SPOTS, "floor_height": UP}
    with open(os.path.join(OUT, "inn.json"), "w") as f: json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print("INN boxes", len(SOLIDS), "lamps", len(LAMPS), "hides", len(HIDES))

for ob in list(bpy.data.objects): bpy.data.objects.remove(ob)
# 공간마다 빽빽한 소품 (tools/blender/dress.py, 목록 dress.json = Gemini)
SPACES = [  # 이름, 목록 키, 블렌더 x0, y0, x1, y1, 바닥 높이, 천장 높이
    ("Entrance", "Entrance", -3, -14, 3, -10, 0, 4.4), ("Hall", "Hall", -8, -10, 8, 10, 0, 4.4),
    ("Bath", "Bath", -7, 10, 7, 28, 0, 4.4), ("Banquet", "Banquet", -20, -8, -8, 8, 0, 4.4),
    ("Kitchen", "Kitchen", 8, -6, 18, 6, 0, 4.4), ("Boiler", "Boiler", 8, -6, 18, 6, -UP, 4.4),
    ("Gallery", "Gallery", -8, -10, 8, 10, UP, 4.4)] + [
    ("Room%d" % (5 + i), "Room", -14, X - 2, -8, X + 2, UP, 4.4) for i, X in enumerate((8, 4, 0, -4, -8))] + [
    ("Waterway", "Waterway", 20.3, -.75, 27.3, .75, 0, 2.4), ("Waterway2", "Waterway", 25.8, -5.8, 27.3, -.75, 0, 2.4),
    ("Booth", "Booth", 25, -8.75, 28, -5.8, 0, 2.4), ("Market", "Market", 31.6, .2, 37.6, 6.2, 0, 4.0),
    ("Village", "Village", 32.35, 13.2, 36.85, 17.2, -.3, 3.0), ("Village2", "Village", 36.85, 12.7, 41.85, 15.7, -.3, 3.0),
    ("Tower0", "Tower", 42.5, 13.45, 48.5, 19.45, .05, 4.4), ("Tower1", "Tower", 42.5, 13.45, 48.5, 19.45, UP + .05, 4.4),
    ("Tower2", "Tower", 42.5, 13.45, 48.5, 19.45, 2 * UP + .05, 2.6), ("Control", "Control", 50.1, 13.45, 58.1, 19.45, 2 * UP + .05, 4.0),
    ("Dock", "Dock", 51.6, 34.45, 56.6, 38.45, .05, 3.0)]
NO_CENTER = {"Gallery", "Waterway", "Waterway2", "Booth", "Tower0", "Tower1", "Tower2"}
EXTRA_KEEP = [(8, 3.5, 18.2, 6.2, -UP - .5, 1.5), (15.5, 1.5, 18.2, 6.2, -UP - .5, 0),   # 주방 계단 구멍, 지하 계단 끝
              (-2.5, -10.5, 2.5, 10.5, -.5, UP + 3),                                       # 대계단 앞뒤 길
              (25.6, -1.7, 27.5, .9, -.5, 3),                                              # 물길 꺾이는 곳
              (42.4, 13.4, 48.6, 14.8, -.5, 13), (42.4, 18.1, 48.6, 19.5, -.5, 13),        # 종루 계단 띠 (남·북)
              (42.4, 13.4, 43.8, 19.5, -.5, 13), (47.2, 13.4, 48.6, 19.5, -.5, 13),        # 종루 계단 띠 (서·동)
              (42.4, 15.5, 44.6, 17.4, -.5, 1.5), (47.4, 15.5, 50.2, 17.4, 2 * UP - .5, 2 * UP + 2.5)]   # 종루 문 앞

def dress():
    import importlib.util
    spec = importlib.util.spec_from_file_location("dress", os.path.join(ROOT, "tools", "blender", "dress.py"))
    d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
    d.run({"box": box, "cyl": cyl, "lathe": lathe, "blob": blob, "solid": solid, "SOLIDS": SOLIDS, "LAMPS": LAMPS, "UP": UP, "ROOT": ROOT,
           "SPACES": SPACES, "NO_CENTER": NO_CENTER, "EXTRA_KEEP": EXTRA_KEEP})

make_materials(); build_rooms(); build_specials(); build_props(); build_clue_props(); dress(); finish()
