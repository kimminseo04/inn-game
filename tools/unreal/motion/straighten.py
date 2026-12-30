# 휘어진 길을 걸은 동작을 곧게 편다. make_motion.py로 motion.bin을 만든 다음 한 번 돌린다.
# python3 tools/unreal/motion/straighten.py [motion.bin]
#
# make_motion.py는 구간 전체의 방향으로 걸음을 펴므로, 길이 휘었으면 고른 한 주기 안에서 골반이 옆으로 밀려가다
# 주기가 다시 시작될 때 튀어 돌아온다. 한 주기에 밀린 만큼(D)을 고르게 빼고, 그 주기의 진행 방향이 앞(+z)이 되게 돌린다.
# 이미 곧은 동작에는 아무 일도 하지 않으므로 여러 번 돌려도 된다.
import os, struct, sys
import numpy as np

BLEND = 5   # make_motion.py가 걷기의 처음과 끝을 섞은 장 수


def drift(h):
    """한 주기에 밀린 거리와, 그것을 장마다 얼마씩 뺄지"""
    n = len(h)
    i = np.arange(n)
    part = i / n
    w = .5 - .5 * np.cos(np.pi * (i[:BLEND] + .5) / BLEND)
    part[:BLEND] += 1 - w   # 앞의 몇 장은 다음 주기의 장과 섞여 있다
    bend = lambda x: np.roll(x, -1, 0) - 2 * x + np.roll(x, 1, 0)
    a, b = bend(part), bend(h[:, [0, 2]])
    d = (a[:, None] * b).sum(0) / (a * a).sum()   # 빼고 나서 가장 매끄럽게 이어지는 값
    return d, part


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "../../../RawAssets/motion/motion.bin")
    b = bytearray(open(path, "rb").read())
    _, version, bones, body, clips = struct.unpack_from("<4sIIII", b)
    names = [bytes(b[20 + 36 * i:36 + 36 * i]).rstrip(b"\0").decode() for i in range(bones)]
    o = 20 + 36 * bones
    pelvis = struct.unpack_from("<%dI" % body, b, o).index(names.index("Pelvis"))
    o += 4 * body
    for _ in range(clips):
        name = bytes(b[o:o + 16]).rstrip(b"\0").decode()
        n, kind, fps, speed = struct.unpack_from("<IIff", b, o + 16)
        o += 32
        at_hips, at_turns = o, o + n * 12
        o = at_turns + n * body * 8
        if kind != 2: continue
        h = np.frombuffer(bytes(b[at_hips:at_turns]), "<f4").reshape(-1, 3).astype(float)
        q = np.frombuffer(bytes(b[at_turns:o]), "<i2").reshape(n, body, 4).astype(float)
        d, part = drift(h)
        step = speed * n / fps / .918   # 골반 높이를 1로 본 한 주기의 거리
        turn = -np.arctan2(d[0], step + d[1])
        if np.hypot(*d) < .06:
            print("%-9s 곧음 (밀림 %.0fcm)" % (name, np.hypot(*d) * 91.8)); continue
        h[:, 0] -= d[0] * part; h[:, 2] -= d[1] * part
        c, s = np.cos(turn), np.sin(turn)
        h[:, 0], h[:, 2] = h[:, 0] * c + h[:, 2] * s, h[:, 2] * c - h[:, 0] * s
        h[:, [0, 2]] -= h[:, [0, 2]].mean(0)
        c, s = np.cos(turn / 2), np.sin(turn / 2)   # 세로축 회전을 골반 앞에 곱한다
        x, y, z, w = q[:, pelvis].T
        q[:, pelvis] = np.stack([c * x + s * z, c * y + s * w, c * z - s * x, c * w - s * y], -1)
        b[at_hips:at_turns] = h.astype("<f4").tobytes()
        b[at_turns:o] = np.round(q).clip(-32767, 32767).astype("<i2").tobytes()
        print("%-9s 옆으로 %.0fcm, 앞뒤로 %.0fcm 밀리던 것을 폄. 방향 %.0f도" % (name, d[0] * 91.8, d[1] * 91.8, np.degrees(turn)))
    open(path, "wb").write(b)


main()
