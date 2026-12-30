# CMU 모션캡처(BVH) → 우리 인물 뼈대의 관절 회전. CMU 자료는 누구나 자유롭게 쓸 수 있다(mocap.cs.cmu.edu).
import json, struct
import numpy as np

FPS = 30
# 우리 뼈 ← CMU 뼈
PAIR = {"Pelvis": "Hips", "Spine": "LowerBack", "Spine2": "Spine", "Chest": "Spine1", "Neck": "Neck", "Head": "Head"}
for s, side in (("L", "Left"), ("R", "Right")):
    PAIR.update({"Clavicle." + s: side + "Shoulder", "UpperArm." + s: side + "Arm", "Forearm." + s: side + "ForeArm", "Hand." + s: side + "Hand",
                 "Thigh." + s: side + "UpLeg", "Shin." + s: side + "Leg", "Foot." + s: side + "Foot", "Toe." + s: side + "ToeBase"})


def read(path):
    names, parent, offset, chans, stack = [], [], [], [], []
    lines = open(path, errors="ignore").read().split("\n")
    i = 0
    while "MOTION" not in lines[i]:
        w = lines[i].split()
        if w and w[0] in ("ROOT", "JOINT"):
            parent.append(stack[-1] if stack else -1); names.append(w[1]); stack.append(len(names) - 1); offset.append(None); chans.append([])
        elif w and w[0] == "End":
            stack.append(-9)
        elif w and w[0] == "OFFSET" and stack[-1] != -9:
            offset[stack[-1]] = [float(v) for v in w[1:4]]
        elif w and w[0] == "CHANNELS":
            chans[stack[-1]] = w[2:]
        elif w and w[0] == "}":
            stack.pop()
        i += 1
    dt = float(lines[i + 2].split()[-1])
    data = np.array([[float(v) for v in l.split()] for l in lines[i + 3:] if l.strip()])
    step = max(1, round(1 / FPS / dt))
    data = data[1::step]   # 첫 장은 T자세
    return names, parent, np.array(offset), chans, data


def axis(a, deg):
    r = np.radians(deg); c, s = np.cos(r), np.sin(r); o, z = np.ones_like(c), np.zeros_like(c)
    m = {"X": [o, z, z, z, c, -s, z, s, c], "Y": [c, z, s, z, o, z, -s, z, c], "Z": [c, -s, z, s, c, z, z, z, o]}[a]
    return np.stack(m, -1).reshape(-1, 3, 3)


def world(path):
    names, parent, offset, chans, data = read(path)
    n, k = len(data), 0
    R, P = {}, {}
    for i, name in enumerate(names):
        m, t = np.repeat(np.eye(3)[None], n, 0), np.repeat(offset[i][None], n, 0)
        for c in chans[i]:
            v = data[:, k]; k += 1
            if c.endswith("position"):
                t[:, "XYZ".index(c[0])] = v
            else:
                m = m @ axis(c[0], v)
        if parent[i] < 0:
            R[name], P[name] = m, t
        else:
            q = names[parent[i]]
            R[name], P[name] = R[q] @ m, P[q] + (R[q] @ t[..., None])[..., 0]
    rest = {}
    for i, name in enumerate(names):
        rest[name] = offset[i] + (rest[names[parent[i]]] if parent[i] >= 0 else 0)
    return R, P, rest


def arc(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), a @ b
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


class Rig:
    """GLB의 뼈대. 뼈 순서는 부모가 먼저 오게 다시 세운다"""
    def __init__(self, path):
        b = open(path, "rb").read(); n = struct.unpack("<I", b[12:16])[0]
        g = json.loads(b[20:20 + n]); bin_ = b[28 + n:]
        self.g, self.bin = g, bin_
        up = {c: i for i, x in enumerate(g["nodes"]) for c in x.get("children", [])}
        s = g["skins"][0]; a = g["accessors"][s["inverseBindMatrices"]]; v = g["bufferViews"][a["bufferView"]]
        inv = np.frombuffer(bin_, np.float32, 16 * a["count"], v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, 4, 4).transpose(0, 2, 1)
        bind = {g["nodes"][j]["name"]: np.linalg.inv(inv[i]) for i, j in enumerate(s["joints"])}
        node = {g["nodes"][j]["name"]: j for j in s["joints"]}
        self.parent = {k: (g["nodes"][up[j]]["name"] if up.get(j) in s["joints"] else None) for k, j in node.items()}
        self.order = []
        def visit(k):
            if k in self.order: return
            if self.parent[k]: visit(self.parent[k])
            self.order.append(k)
        for k in sorted(node): visit(k)
        self.R = {k: m[:3, :3] / np.linalg.norm(m[:3, :3], axis=0) for k, m in bind.items()}
        self.P = {k: m[:3, 3] for k, m in bind.items()}
        self.local = {k: (self.R[self.parent[k]].T @ self.R[k] if self.parent[k] else self.R[k]) for k in self.order}
        self.offset = {k: (self.R[self.parent[k]].T @ (self.P[k] - self.P[self.parent[k]]) if self.parent[k] else self.P[k]) for k in self.order}


def quat(m):
    m = np.asarray(m); q = np.empty(m.shape[:-2] + (4,))
    t = np.stack([1 + m[..., 0, 0] - m[..., 1, 1] - m[..., 2, 2], 1 - m[..., 0, 0] + m[..., 1, 1] - m[..., 2, 2], 1 - m[..., 0, 0] - m[..., 1, 1] + m[..., 2, 2], 1 + m[..., 0, 0] + m[..., 1, 1] + m[..., 2, 2]], -1)
    i = t.argmax(-1); s = .5 / np.sqrt(np.take_along_axis(t, i[..., None], -1)[..., 0]); f = np.take_along_axis(t, i[..., None], -1)[..., 0] * s
    a, b, c = m[..., 2, 1] - m[..., 1, 2], m[..., 0, 2] - m[..., 2, 0], m[..., 1, 0] - m[..., 0, 1]
    d, e, g = m[..., 0, 1] + m[..., 1, 0], m[..., 0, 2] + m[..., 2, 0], m[..., 1, 2] + m[..., 2, 1]
    o = [np.stack(x, -1) for x in ((f, d * s, e * s, a * s), (d * s, f, g * s, b * s), (e * s, g * s, f, c * s), (a * s, b * s, c * s, f))]
    for k in range(4): q[i == k] = o[k][i == k]
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def mat(q):
    x, y, z, w = np.moveaxis(np.asarray(q), -1, 0)
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w),
                     2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(np.shape(q)[:-1] + (3, 3))
