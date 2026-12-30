# CMU 동작을 골라 우리 뼈대로 옮기고, 이어 돌 수 있게 다듬어 RawAssets/motion/motion.bin으로 쓴다.
# python3 tools/unreal/motion/make_motion.py <CMU data 폴더(BVH가 든 곳)> [미리보기 json 폴더]
import json, os, struct, sys
import numpy as np
import bvh

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
CAST = os.path.join(ROOT, "reboot/play-web/cast")
SRC = sys.argv[1]
rig = bvh.Rig(os.path.join(CAST, "Yeon.glb"))   # 다섯 명의 뼈 방향은 같고 길이만 다르다
BODY = [k for k in rig.order if k in bvh.PAIR]
UP = np.array([0., 1, 0])

# 이름: (자료, 시작초, 끝초, 종류) 종류: loop 이어 돌기 / walk 한 걸음 주기 / once 한 번
from clips import CLIPS


def yaw_of(R):
    f = R @ np.array([0, 0, 1.])
    return np.arctan2(f[..., 0], f[..., 2])


def spin(a):
    c, s, z, o = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a)
    return np.stack([c, z, s, z, o, z, -s, z, c], -1).reshape(np.shape(a) + (3, 3))


def smooth(x, n):
    if n < 2: return x
    k = np.hanning(n + 2)[1:-1]; k /= k.sum()
    pad = np.concatenate([np.repeat(x[:1], n, 0), x, np.repeat(x[-1:], n, 0)])
    return np.apply_along_axis(lambda v: np.convolve(v, k, "same"), 0, pad)[n:-n]


def retarget(path):
    R, P, rest = bvh.world(path)
    align = {k: np.eye(3) for k in BODY}
    for s, side in (("L", "Left"), ("R", "Right")):
        for bone, a, b in (("UpperArm", "Arm", "ForeArm"), ("Forearm", "ForeArm", "Hand"), ("Thigh", "UpLeg", "Leg"), ("Shin", "Leg", "Foot")):
            align[bone + "." + s] = bvh.arc(rig.R[bone + "." + s][:, 1], rest[side + b] - rest[side + a])
        align["Hand." + s] = align["Forearm." + s]
    G = {k: R[bvh.PAIR[k]] @ align[k] @ rig.R[k] for k in BODY}
    leg = sum(np.linalg.norm(rest["Left" + b] - rest["Left" + a]) for a, b in (("UpLeg", "Leg"), ("Leg", "Foot")))
    k = (np.linalg.norm(rig.P["Thigh.L"] - rig.P["Shin.L"]) + np.linalg.norm(rig.P["Shin.L"] - rig.P["Foot.L"])) / leg
    hips = (P["LeftUpLeg"] + P["RightUpLeg"]) / 2 * k
    feet = {s: P[side + "Foot"] * k for s, side in (("L", "Left"), ("R", "Right"))}
    ground = np.percentile(np.minimum(feet["L"][:, 1], feet["R"][:, 1]), 5) - rig.P["Foot.L"][1]
    hips[:, 1] -= ground
    for f in feet.values(): f[:, 1] -= ground
    return G, hips, feet


def cut(G, hips, feet, a, b):
    a, b = int(a * bvh.FPS), min(int(b * bvh.FPS), len(hips))
    return {k: v[a:b] for k, v in G.items()}, hips[a:b].copy(), {s: f[a:b].copy() for s, f in feet.items()}


def turned(G, hips, feet, angle, pivot):
    """세로축으로 돌리고 가로 자리를 옮긴다"""
    S = spin(angle)
    move = lambda p: (S @ (p - pivot)[..., None])[..., 0]
    return {k: S @ v for k, v in G.items()}, move(hips), {s: move(f) for s, f in feet.items()}


def blend_loop(L, hips, n):
    """마지막 n장을 처음 앞부분과 섞어 이어 돌게 한다"""
    w = .5 - .5 * np.cos(np.pi * (np.arange(n) + .5) / n)
    out = {}
    for k, q in L.items():
        head, tail = q[:n].copy(), q[-n:]
        tail = np.where((head * tail).sum(-1, keepdims=True) < 0, -tail, tail)
        m = tail * (1 - w[:, None]) + head * w[:, None]
        out[k] = np.concatenate([m / np.linalg.norm(m, axis=-1, keepdims=True), q[n:-n]])
    return out, np.concatenate([hips[-n:] * (1 - w[:, None]) + hips[:n] * w[:, None], hips[n:-n]])


def local(G):
    L = {k: bvh.quat(np.swapaxes(G[rig.parent[k]], -1, -2) @ G[k] if rig.parent[k] in G else G[k]) for k in BODY}
    for k in ("Hand.L", "Hand.R", "Toe.L", "Toe.R"):   # 손목과 발끝은 원본이 많이 떨려서 부드럽게 하고 덜 꺾는다
        b = bvh.quat(rig.local[k][None])
        q = np.where((L[k] * b).sum(-1, keepdims=True) < 0, -L[k], L[k])
        q = smooth(q * .65 + b * .35, 7)
        L[k] = q / np.linalg.norm(q, axis=-1, keepdims=True)
    for q in L.values():
        for i in range(1, len(q)):
            if q[i] @ q[i - 1] < 0: q[i] = -q[i]
    return L


def solve_legs(G, hips, feet):
    """발목이 원래 자리에 오게 두 마디 IK로 다시 맞춘다 (다리 길이 비율 차이로 미끄러지지 않게)"""
    R = G["Pelvis"]
    for s in "LR":
        hip = hips + (R @ (rig.P["Thigh." + s] - rig.P["Pelvis"]))
        thigh, shin = np.linalg.norm(rig.offset["Shin." + s]), np.linalg.norm(rig.offset["Foot." + s])
        to = feet[s] - hip
        d = np.linalg.norm(to, axis=-1); m = np.clip(d, .2, (thigh + shin) * .998)
        dirn = to / d[:, None]
        pole = (G["Thigh." + s][..., 1] * -1 + 0) ; knee = G["Thigh." + s] @ np.array([0, 0, 1.])   # 허벅지 앞쪽
        knee = knee - (knee * dirn).sum(-1, keepdims=True) * dirn
        knee /= np.linalg.norm(knee, axis=-1, keepdims=True)
        c = np.clip((thigh ** 2 + m ** 2 - shin ** 2) / (2 * thigh * m), -1, 1)
        mid = dirn * (thigh * c)[:, None] + knee * (thigh * np.sqrt(1 - c * c))[:, None]
        for bone, want in (("Thigh." + s, mid), ("Shin." + s, dirn * m[:, None] - mid)):
            for i in range(len(hips)):
                G[bone][i] = bvh.arc(G[bone][i][:, 1], want[i]) @ G[bone][i]
    return G


def plant(feet):
    """땅에 붙어 거의 안 움직이는 동안 발을 한자리에 고정한다"""
    for s, f in feet.items():
        v = np.linalg.norm(np.gradient(f[:, [0, 2]], axis=0), axis=-1) * bvh.FPS
        still = v < .12
        i = 0
        w = np.zeros(len(f)); hold = f.copy()
        while i < len(f):
            if not still[i]: i += 1; continue
            j = i
            while j < len(f) and still[j]: j += 1
            if j - i > 6:
                hold[i:j, [0, 2]] = f[i:j, [0, 2]].mean(0); w[i:j] = 1
            i = j
        w = smooth(w[:, None], 7)
        f[:] = f * (1 - w) + hold * w
    return feet


def build(name, spec):
    file, a, b, kind = spec[:4]
    G, hips, feet = cut(*retarget(os.path.join(SRC, file + ".bvh")), a, b)
    face = np.arctan2(np.sin(yaw_of(G["Pelvis"])).mean(), np.cos(yaw_of(G["Pelvis"])).mean())
    speed = 0
    if kind == "walk":
        run = hips[-1] - hips[0]; face = np.arctan2(run[0], run[2])
        # 왼발이 가장 앞에 오는 순간부터 다음 같은 순간까지가 한 주기
        ahead = ((feet["L"] - hips) @ np.array([np.sin(face), 0, np.cos(face)]))
        ahead = smooth(ahead[:, None], 5)[:, 0]
        tops = [i for i in range(3, len(ahead) - 3) if ahead[i] == ahead[i - 3:i + 4].max() and ahead[i] > .1]
        tops = [t for i, t in enumerate(tops) if not i or t - tops[i - 1] > 12]
        if len(tops) < 2: raise RuntimeError("%s: 걸음 주기를 못 찾음 %s" % (name, tops))
        n = 5
        best = None
        for i in range(len(tops) - 1):
            p, q = tops[i], tops[i + 1]
            if q + 1 >= len(hips): continue
            e = sum(np.abs(G[k][p] - G[k][q]).sum() for k in BODY)
            if best is None or e < best[0]: best = (e, p, q)
        _, p, q = best
        speed = np.linalg.norm((hips[q] - hips[p])[[0, 2]]) / ((q - p) / bvh.FPS)
        lo, hi = max(0, p - n), q
        G = {k: v[lo:hi] for k, v in G.items()}; hips = hips[lo:hi]; feet = {s: f[lo:hi] for s, f in feet.items()}
        along = np.arange(len(hips)) / bvh.FPS * speed
        go = np.stack([np.sin(face) * along, 0 * along, np.cos(face) * along], -1)
        base = (hips - go).mean(0); base[1] = 0
        hips = hips - go; feet = {s: f - go for s, f in feet.items()}
        G, hips, feet = turned(G, hips, feet, np.full(len(hips), -face), base)
        G = solve_legs(G, hips, feet)
        L = local(G)
        if lo == p - n: L, hips = blend_loop(L, hips, n)
    else:
        if kind == "loop":
            # 시작과 끝 자세가 가장 비슷한 곳을 찾는다
            n = 21
            q = np.stack([bvh.quat(G[k]) for k in BODY], 1)
            best = None
            for i in range(0, max(1, len(hips) // 4), 5):
                for j in range(len(hips) * 3 // 4, len(hips) - n, 5):
                    e = (1 - np.abs((q[i:i + n:5] * q[j:j + n:5]).sum(-1))).sum() + 6 * np.linalg.norm(hips[i] - hips[j])
                    if best is None or e < best[0]: best = (e, i, j + n)
            _, i, j = best
            G = {k: v[i:j] for k, v in G.items()}; hips = hips[i:j]; feet = {s: f[i:j] for s, f in feet.items()}
        base = hips.mean(0); base[1] = 0
        G, hips, feet = turned(G, hips, feet, np.full(len(hips), -face), base)
        G = solve_legs(G, hips, plant(feet))
        L = local(G)
        if kind == "loop": L, hips = blend_loop(L, hips, 21)
    print("%-12s %s %5.1f초 %s 걸음 %.2fm/s 골반 %.2f~%.2f" % (name, file, len(hips) / bvh.FPS, kind, speed, hips[:, 1].min(), hips[:, 1].max()))
    return dict(name=name, kind=kind, speed=float(speed), hips=hips, L=L)


def main():
    clips = [build(k, v) for k, v in CLIPS.items()]
    out = os.path.join(ROOT, "RawAssets/motion"); os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "motion.bin"), "wb") as f:
        f.write(struct.pack("<4sIIII", b"INNM", 2, len(rig.order), len(BODY), len(clips)))
        for k in rig.order:   # 뼈대: 이름, 부모, 서 있는 자세의 회전
            f.write(k.encode().ljust(16, b"\0") + struct.pack("<i4f", rig.order.index(rig.parent[k]) if rig.parent[k] else -1, *bvh.quat(rig.local[k][None])[0]))
        for k in BODY: f.write(struct.pack("<I", rig.order.index(k)))
        for c in clips:
            q = np.stack([c["L"][k] for k in BODY], 1)
            f.write(c["name"].encode().ljust(16, b"\0") + struct.pack("<IIff", len(q), {"once": 0, "loop": 1, "walk": 2}[c["kind"]], bvh.FPS, c["speed"]))
            f.write((c["hips"] / rig.P["Pelvis"][1]).astype("<f4").tobytes())   # 골반 높이를 1로 본 자리
            f.write(np.round(q * 32767).astype("<i2").tobytes())
    print("motion.bin", os.path.getsize(os.path.join(out, "motion.bin")) // 1024, "KB")
    if len(sys.argv) > 2:
        os.makedirs(sys.argv[2], exist_ok=True)
        for c in clips:
            json.dump(dict(hips=(c["hips"] / rig.P["Pelvis"][1]).round(4).tolist(), L={k: c["L"][k].round(4).tolist() for k in BODY}), open(os.path.join(sys.argv[2], c["name"] + ".json"), "w"))


main()
