"""천등여관 안. 기둥, 벽, 가구의 자리는 InnCoreMap.cpp와 같다."""
import math
import numpy as np
from kit import Kit, rot, rnd

PI = math.pi


def lantern(k, lamps, x, y, z, r=.205, h=.54, lit=1.0, top=3.6):
    """한지 등롱: 대나무 살이 비치는 종이통, 나무 테, 붉은 술"""
    n = 9; prof = []
    for i in range(n * 2 + 1):
        t = i / (n * 2); b = math.sin(PI * min(max(t, .04), .96)) ** .35
        prof.append((r * (.74 + .26 * b) - (.004 if i % 2 == 0 else 0), (t - .5) * h * .94))
    k.lathe(x, y, z, prof, "lamp", 20, glow=lambda t: lit * (.55 + .75 * math.exp(-((t - .42) / .3) ** 2)), tint=1)
    for s in (-1, 1):
        k.lathe(x, y + s * h * .485, z, [(0, -.02), (r * .8, -.02), (r * .84, -.012), (r * .84, .012), (r * .8, .02), (0, .02)], "fine", 20, tint=.7)
    k.rod(x, y + h * .5 + .035, z, .012, .06, "iron")
    k.rod(x, (y + h * .5 + top) / 2, z, .005, top - y - h * .5, "iron", seg=6)
    k.rod(x, y - h * .5 - .035, z, .017, .05, "brass")
    k.lathe(x, y - h * .5 - .15, z, [(0, -.11), (.022, -.11), (.017, .05), (.008, .09), (0, .09)], "carpet", 10, tint=1.1, dense=.5)
    lamps.append((x, y, z, lit))


def lattice(k, x, y, z, w, h, nu, nv, axis, front, mat="fine", bar=.018, depth=.022, tint=.8):
    """창살. axis: 창이 늘어선 방향(x 또는 z)"""
    for i in range(1, nu):
        o = -w / 2 + w * i / nu
        k.box(*((x + o, y, z) if axis == "x" else (x, y, z + o)), *((bar, h, depth) if axis == "x" else (depth, h, bar)), mat, ch=.003, tint=tint, dense=.7)
    for j in range(1, nv):
        o = -h / 2 + h * j / nv
        k.box(*((x, y + o, z + front * .004) if axis == "x" else (x + front * .004, y + o, z)), *((w, bar, depth) if axis == "x" else (depth, bar, w)), mat, ch=.003, tint=tint, dense=.7)


def shoji(k, x, y, z, w, h, axis, front, glow, nu=3, nv=6, foot=.0):
    """미닫이 한 짝: 나무 틀, 창살, 뒤에 붙인 한지"""
    st = .038
    for s in (-1, 1):
        o = s * (w / 2 - st / 2)
        k.box(*((x + o, y, z) if axis == "x" else (x, y, z + o)), *((st, h, .034) if axis == "x" else (.034, h, st)), "fine", ch=.004)
        k.box(*((x, y + s * (h / 2 - .028), z) if axis == "x" else (x, y + s * (h / 2 - .028), z)), *((w - st * 2, .056, .032) if axis == "x" else (.032, .056, w - st * 2)), "fine", ch=.004)
    iw, ih = w - st * 2, h - .112
    if foot:   # 아래쪽 널판
        o = y - h / 2 + .056 + foot / 2
        k.box(*((x, o, z)), *((iw, foot, .012) if axis == "x" else (.012, foot, iw)), "fine", ch=.002)
        k.box(*((x, o + foot / 2, z)), *((iw, .03, .03) if axis == "x" else (.03, .03, iw)), "fine", ch=.003)
        ih -= foot; y += foot / 2
    lattice(k, x, y, z, iw, ih, nu, nv, axis, front)
    # 한지는 살보다 바깥에 있고, 칸마다 살짝 울어 있다
    a, b = rnd.random() * 9, rnd.random() * 9
    def fn(s, t):
        u, v = (s - .5) * iw, (t - .5) * ih
        d = -front * (.012 + .0015 * math.sin(s * nu * PI) ** 2 * math.sin(a + b * s))
        return (x - u * front * -1, y + v, z + d) if axis == "x" else (x + d, y + v, z - u * front)
    def lit(P): return glow
    k.sheet(fn, nu * 2, nv * 2, iw, ih, "paper", tint=rnd.uniform(.94, 1.03), glow=glow * rnd.uniform(.9, 1.06), dense=.8)


def bracket(k, x, z, axis_x=1):
    """기둥 위 공포: 주두, 소로, 첨차"""
    def arm(L, y, h, d, ax, mat, tint=1):
        # 아래가 둥글게 깎인 첨차
        p = [(-L / 2, h * .5), (-L / 2, h * .05)] + [(-L / 2 + .16 * (1 - math.cos(a)), h * .05 - h * .55 * math.sin(a)) for a in np.linspace(.2, PI / 2, 5)]
        p += [(-q[0], q[1]) for q in p[::-1]]
        k.prism(p, -d / 2, d / 2, mat, rot(0, 0 if ax else PI / 2), (x, y, z), tint)
    def block(px, y, pz, w, h, mat="timber"):
        k.lathe(px, y, pz, [(0, -h / 2), (w * .36 * 1.414, -h / 2), (w * .5 * 1.414, 0), (w * .5 * 1.414, h / 2), (0, h / 2)], mat, 4, rot(0, PI / 4), smooth=False)
    block(x, 2.87, z, .46, .17)
    arm(.82, 3.02, .15, .15, 1, "trim"); arm(.74, 3.02, .15, .15, 0, "trim")
    for s in (-1, 1): block(x + s * .33, 3.13, z, .17, .1); block(x, 3.13, z + s * .3, .17, .1)
    block(x, 3.13, z, .19, .1)
    arm(1.3, 3.25, .15, .15, 1, "timber"); arm(1.12, 3.25, .15, .15, 0, "timber")
    for s in (-1, 1): block(x + s * .55, 3.36, z, .17, .09); block(x, 3.36, z + s * .47, .17, .09)


def column(k, x, z):
    k.lathe(x, 0, z, [(0, 0), (.27, 0), (.285, .02), (.285, .1), (.26, .15), (.22, .19), (.2, .2), (0, .2)], "stone", 24)
    k.box(x, 1.5, z, .29, 2.62, .29, "lacquer", ch=.035, tint=.95)
    for y, h in ((.32, .1), (2.66, .06)): k.box(x, y, z, .312, h, .312, "brass", ch=.03, tint=.75)
    bracket(k, x, z)
    k.box(x, 3.47, z, .24, .14, .24, "timber")


def beam(k, x, y, z, w, h, d, mat="timber", **a):
    k.box(x, y, z, w, h, d, mat, ch=a.pop("ch", .014), **a)


def planks(k, mat, x0, x1, z0, z1, pitch, lo=1.8, hi=4.2, y=0, t=.04, wear=True):
    n = round((x1 - x0) / pitch)
    for i in range(n):
        x = x0 + (i + .5) * pitch; z = z0 - rnd.random() * 1.5
        while z < z1:
            L = rnd.uniform(lo, hi); a, b = max(z, z0), min(z + L, z1); z += L
            if b - a < .1: continue
            k.box(x, y - t / 2 + rnd.uniform(-.0012, .0012), (a + b) / 2, pitch - .005, t, b - a - .004, mat, rot(0, 0, rnd.uniform(-.001, .001)), ch=.005, tint=rnd.uniform(.78, 1.16), skip="y-", dense=1.35)


def wallboard(k, x, y, z, w, h, axis, front, mat="timber", pitch=.23):
    n = max(1, round(w / pitch))
    for i in range(n):
        o = -w / 2 + (i + .5) * w / n
        k.box(*((x + o, y, z) if axis == "x" else (x, y, z + o)), *((w / n - .004, h, .03) if axis == "x" else (.03, h, w / n - .004)), mat, ch=.006, tint=rnd.uniform(.8, 1.12))


def plaster(k, x, y, z, w, h, axis, front, mat="plaster", tint=1):
    nu, nv = max(2, int(w / .35)), max(2, int(h / .35)); q = [rnd.random() * 9 for _ in range(4)]
    def fn(s, t):
        u, v = (s - .5) * w, (t - .5) * h
        d = front * .004 * (math.sin(u * 2.1 + q[0]) * math.cos(v * 1.7 + q[1]) + .5 * math.sin(u * 5 + q[2]) * math.sin(v * 4.3 + q[3]))
        return (x + u * front, y + v, z + d) if axis == "x" else (x + d, y + v, z - u * front)
    k.sheet(fn, nu, nv, w, h, mat, tint=tint)


def partition(k, x, z, L, axis, h=3.7, posts=True):
    """안쪽 칸막이벽: 양면 회벽, 기둥, 중방, 아래 널판"""
    T = .18
    at = lambda o, y, d=0: (x + o, y, z + d) if axis == "x" else (x + d, y, z + o)
    dim = lambda l, hh, t: (l, hh, t) if axis == "x" else (t, hh, l)
    n = max(1, round(L / 1.5))
    for i in range(n + 1):
        o = -L / 2 + .07 + (L - .14) * i / n
        k.box(*at(o, h / 2), *dim(.14, h, T + .02), "timber", ch=.012)
    for y, hh in ((.07, .14), (.95, .1), (2.62, .11), (h - .08, .16)): k.box(*at(0, y), *dim(L - .1, hh, T + .006), "timber", ch=.01)
    for s in (-1, 1):
        wallboard(k, *at(0, .52, s * .05), L - .1, .78, axis, s, "fine")
        for a, b in ((1., 2.565), (2.675, h - .16)): plaster(k, *at(0, (a + b) / 2, s * .062), L - .1, b - a, axis, s)


def table(k, x, z, w, d, h, mat="fine"):
    """다리 넷에 아래 선반이 있는 상. 바깥 크기는 규칙의 상자와 같다"""
    k.box(x, h + .012, z, w + .1, .036, d + .07, mat, ch=.008)
    for sx in (-1, 1):
        for sz in (-1, 1): k.box(x + sx * (w / 2 - .04), h / 2, z + sz * (d / 2 - .04), .066, h, .066, mat, ch=.008)
        k.box(x + sx * (w / 2 - .04), h - .09, z, .03, .13, d - .14, mat, ch=.004)
    for sz in (-1, 1): k.box(x, h - .09, z + sz * (d / 2 - .04), w - .14, .13, .03, mat, ch=.004)
    k.box(x, .17, z, w - .1, .028, d - .1, mat, ch=.004)


def cabinet(k, x, z, w=1.12, d=.78, h=.74):
    """서랍이 달린 낮은 장. 조사할 물건을 얹는 받침"""
    k.box(x, h / 2 + .03, z, w - .06, h - .1, d - .06, "fine", ch=.006, tint=.8)
    for sx in (-1, 1):
        for sz in (-1, 1): k.box(x + sx * (w / 2 - .035), h / 2, z + sz * (d / 2 - .035), .07, h, .07, "timber", ch=.01)
    k.box(x, .06, z, w - .1, .07, d - .02, "timber", ch=.006); k.box(x, h + .02, z, w + .1, .05, d + .1, "fine", ch=.012)
    for s in (-1, 1):
        for i in (-1, 1):
            for y in (.24, .53):
                k.box(x + i * w * .235, y, z + s * (d / 2 - .028), w * .44, .255, .022, "fine", ch=.006, tint=rnd.uniform(.9, 1.15))
                k.lathe(x + i * w * .235, y, z + s * (d / 2 - .012), [(0, 0), (.03, 0), (.028, .006), (.01, .008), (0, .008)], "brass", 12, rot(s * PI / 2), dense=.5)
                k.tube([(x + i * w * .235 - .025, y - .004, z + s * (d / 2 + .002)), (x + i * w * .235 - .018, y - .035, z + s * (d / 2 + .006)), (x + i * w * .235 + .018, y - .035, z + s * (d / 2 + .006)), (x + i * w * .235 + .025, y - .004, z + s * (d / 2 + .002))], .0035, "iron", 5, dense=.4)


def vessel(k, x, y, z, r, h, mat, neck=.62, seg=28, **a):
    p = [(0, 0), (r * .55, 0), (r * .6, h * .02)] + [(r * (.6 + .4 * math.sin(PI * min(1, t * 1.12) ** .8)) if t < .72 else r * (neck + (.97 - neck) * math.cos((t - .72) / .2 * PI / 2) ** 1 if t < .92 else neck), h * t) for t in np.linspace(.06, .92, 14)]
    p += [(r * (neck + .06), h * .97), (r * (neck + .06), h), (r * (neck - .02), h), (r * (neck - .05), h * .93)]
    k.lathe(x, y, z, p, mat, seg, **a)


def bottle(k, x, y, z, s=1, label=True, mat="celadon"):
    p = [(0, 0), (.13, 0), (.145, .015), (.18, .08), (.19, .17), (.18, .27), (.14, .35), (.085, .395), (.062, .43), (.058, .5), (.07, .53), (.072, .545), (0, .545)]
    k.lathe(x, y, z, [(a * s, b * s) for a, b in p], mat, 30, tint=1)
    k.lathe(x, y + .53 * s, z, [(.078 * s, -.03 * s), (.084 * s, 0), (.08 * s, .045 * s), (.05 * s, .065 * s), (0, .068 * s)], "wax", 20, tint=1)
    k.lathe(x, y + .46 * s, z, [(.066 * s, -.012), (.07 * s, 0), (.066 * s, .012)], "cloth", 16, tint=.8)
    if label:
        def fn(u, v): a = (u - .5) * .62; return x + .1925 * s * math.sin(a), y + (.09 + v * .19) * s, z + .1925 * s * math.cos(a)
        k.sheet(fn, 8, 2, .12, .2, "paper", tint=.85)


def cup(k, x, y, z, r=.075, h=.09, mat="porcelain"):
    k.lathe(x, y, z, [(0, .008), (r * .5, .008), (r * .52, 0), (r * .6, 0), (r * .62, .012), (r * .86, h * .45), (r, h), (r * .95, h), (r * .8, h * .45), (r * .5, h * .16), (0, h * .14)], mat, 24)
    k.lathe(x, y, z, [(r * .9, h * .72), (0, h * .725)], "tea", 24)


def papers(k, x, y, z, w, d, n=5):
    for i in range(n): k.box(x + rnd.uniform(-.008, .008), y + .004 + i * .007, z + rnd.uniform(-.008, .008), w, .006, d, "paper", rot(0, rnd.uniform(-.05, .05)), ch=.001, tint=rnd.uniform(.75, .95), grain=2)
    return y + .004 + n * .007


def screen(k, x, z, glow):
    """여섯 폭 병풍: 매화 가지"""
    n, w = 6, 2 / 6
    for i in range(n):
        cx = x - 1 + (i + .5) * w; s = 1 if i % 2 else -1; R = rot(0, s * .3)
        k.box(cx, .97, z, w * 1.03, 1.86, .022, "paper", R, ch=.002, tint=.86, grain=1)
        for t in (-1, 1):
            p = R @ np.array([t * w * .5, 0, 0]); k.box(cx + p[0], .97, z + p[2], .028, 1.9, .036, "lacquer", R, ch=.004)
            k.box(cx, .97 + t * .935, z, w * 1.03, .03, .036, "lacquer", R, ch=.004)
        k.box(cx, .3, z, w * .98, .012, .03, "brass", R, ch=.002)
        for j in range(3):   # 규칙이 놓은 가지와 꽃의 자리를 병풍 면 위로 옮긴다
            for a in range(16):
                B = a * .085 + j * 1.74; u = x - .86 + a * .105; v = .32 + j * .41 + math.sin(B) * .29
                if not (cx - w / 2 <= u < cx + w / 2): continue
                for f in (-1, 1):
                    q = R @ np.array([(u - cx) * 1.03, 0, f * .0125]); T = R @ rot(0, 0, .24 * math.cos(B) + rnd.uniform(-.12, .12))
                    k.box(cx + q[0], v, z + q[2], .1, .012 + .006 * rnd.random(), .003, "timber", T, ch=.001, tint=.7, dense=.6)
                    if (a + j) % 4 == 1:
                        for g in range(5):
                            A = g * 1.2566 + a; e = R @ np.array([(u - cx) * 1.03 + .026 * math.cos(A), 0, f * .0135])
                            k.lathe(cx + e[0], v + .026 * math.sin(A), z + e[2], [(.026, 0), (.02, .002), (0, .003)], "petal", 8, R @ rot(f * PI / 2), tint=1.1 if j == 1 else .85, dense=.4)


def stove(k, x, z):
    """돌과 흙으로 쌓은 아궁이, 무쇠솥 셋"""
    w, d, h = 2.55, .65, .83
    for s in (-1, 1):
        k.box(x, .33, z + s * (d / 2 - .02), w, .66, .06, "stonewall", ch=.012, tint=.8, grain=1) if s < 0 else None
        k.box(x + s * (w / 2 - .03), .4, z, .07, .8, d, "stonewall", ch=.012, tint=.8, grain=1)
    zf = z + d / 2 - .03
    for i in range(3):   # 앞쪽: 불구멍 셋
        cx = x - .96 + i * .87
        for s in (-1, 1): k.box(cx + s * .3, .33, zf, .3, .66, .08, "stonewall", ch=.014, tint=.85, grain=1)
        k.box(cx, .57, zf, .34, .2, .09, "stone", ch=.02); k.box(cx, .05, zf, .34, .1, .09, "stone", ch=.02)
        for q in range(7): k.box(cx + rnd.uniform(-.13, .13), .12 + rnd.uniform(0, .05), z + rnd.uniform(.02, .2), .05, .045, rnd.uniform(.1, .2), "ember", rot(0, rnd.uniform(-.8, .8), 0), ch=.01, tint=1)
        k.box(cx, .3, z - .03, .5, .5, .03, "iron", tint=.4)
        # 솥
        px = x - .96 + i * .87
        k.lathe(px, .9, z, [(.262, 0), (.285, .012), (.285, .022), (.258, .03), (.25, .15), (.262, .25), (.27, .262), (.262, .27), (.245, .26)], "iron", 32)
        k.lathe(px, 1.17, z, [(.272, 0), (.274, .02), (.255, .035), (.16, .062), (.05, .075), (0, .076)], "fine", 32, tint=1.2)
        k.box(px, 1.262, z, .2, .035, .045, "timber", ch=.012)
    k.box(x, .75, z, w + .02, .1, d + .02, "stone", ch=.02)
    k.box(x, .855, z, w + .13, .075, d + .06, "stone", ch=.018, tint=1.1, dense=1.2)


def bath(k, x, z):
    """돌을 두른 탕, 나무 난간, 대나무 물길"""
    w, d = 2.55, 3.0
    for s in (-1, 1):
        for i in range(6): k.box(x - w / 2 + (i + .5) * w / 6, .13, z + s * (d / 2 - .1), w / 6 - .012, .28, .24, "stone", rot(0, rnd.uniform(-.02, .02), rnd.uniform(-.01, .01)), ch=.022, tint=rnd.uniform(.8, 1.15))
        for i in range(7): k.box(x + s * (w / 2 - .1), .13, z - d / 2 + (i + .5) * d / 7, .24, .28, d / 7 - .012, "stone", rot(0, rnd.uniform(-.02, .02), rnd.uniform(-.01, .01)), ch=.022, tint=rnd.uniform(.8, 1.15))
        k.box(x + s * 1.23, .355, z, .17, .1, 3.05, "timber", ch=.02); k.box(x, .355, z + s * 1.47, 2.6, .1, .17, "timber", ch=.02)
    k.box(x, .02, z, w - .3, .03, d - .3, "stone", tint=.6)
    k.tube([(x - 1.02, .3, z), (x - 1.02, 1.34, z)], .055, "bamboo", 14)
    k.tube([(x - 1.12, 1.36, z), (x - .32, 1.18, z)], .045, "bamboo", 14)
    for q in ((x - 1.02, .62, z), (x - 1.02, 1.0, z)): k.lathe(*q, [(.056, -.012), (.062, 0), (.056, .012)], "bamboo", 14, tint=.7)
    for y in (1.24, 1.3): k.lathe(x - 1.02, y, z, [(.057, -.008), (.062, 0), (.057, .008)], "cloth", 12, tint=.5)
    k.model("wooden_bucket_02", x + .5, .4, z - 1.47, width=.3, ry=.4)
    k.model("rock_moss_set_01", x - 1.0, .03, z - 1.05, width=.0 or 1.1, tris=3000, ry=1.1, squash=(1, .8, 1))


def round_window(k, glow):
    """안쪽 벽의 둥근 창과 매단 등"""
    y, z = 1.88, -8.72
    ring = lambda r, w, d, mat, zz, t=1: k.lathe(0, y, zz, [(r - w / 2, -d / 2), (r - w / 2, d / 2), (r + w / 2, d / 2), (r + w / 2, -d / 2), (r - w / 2, -d / 2)], mat, 64, rot(PI / 2), tint=t)
    ring(.985, .1, .12, "timber", z); ring(.915, .03, .09, "brass", z + .01, .7)
    k.lathe(0, y, z - .035, [(.92, 0), (0, .001)], "paper", 64, rot(PI / 2), glow=glow, tint=.95)
    for o in (-.6, -.3, 0, .3, .6):
        L = 2 * math.sqrt(.9 ** 2 - o * o)
        k.box(o, y, z - .01, .02, L, .02, "fine", ch=.003); k.box(0, y + o, z - .008, L, .02, .02, "fine", ch=.003)
    for i in range(-4, 5):   # 길이가 다른 놋쇠 대롱과 끝의 작은 등
        x = i * .167; L = 1.2 - .18 * abs(i); yy = y + .07 * i
        k.rod(x, yy, z + .1, .013, L, "brass" if i % 2 == 0 else "lacquer", seg=12, tint=.8)
        k.lathe(x, yy + L * .5, z + .11, [(0, -.045), (.03, -.04), (.043, 0), (.03, .04), (0, .045)], "lamp", 14, glow=1.1, tint=1)


def build(k, night, lamps):
    glow = 1.0     # 창호지로 들어오는 바깥빛. 낮밤의 세기는 look.TIME에서 정한다
    k.dense = 1.0
    # 마루와 깔개
    planks(k, "floor", -8.4, 8.4, -9, 9, .24)
    k.box(0, -.07, 0, 17, .04, 18, "timber", tint=.2, dense=.1)
    cz = lambda x, z: .009 + .0025 * math.sin(z * 1.3 + x) * math.sin(x * 2.2 + 1)
    for x0, x1, mat, t in ((-1.5, -1.36, "trimcloth", 1), (-1.36, -1.33, "goldcloth", 1), (-1.33, 1.33, "carpet", 1), (1.33, 1.36, "goldcloth", 1), (1.36, 1.5, "trimcloth", 1)):
        w = x1 - x0
        k.sheet(lambda s, t: (x0 + s * w, cz(x0 + s * w, 8.5 - t * 17), 8.5 - t * 17), max(1, int(w / .3)), 60, w, 17, mat, tint=t, dense=1.2)
    for s in (-1, 1): k.sheet(lambda a, t: (s * (1.5 + a * .02 * s) if s > 0 else -1.52 + a * .02, .009 * (1 - a if s > 0 else a), 8.5 - t * 17), 1, 60, .02, 17, "trimcloth", tint=.7, dense=.5)

    for S in (-1, 1):
        # 바깥벽: 아래 널판, 미닫이, 위 살창
        X = S * 8.0
        k.box(X, .06, 0, .2, .12, 18, "timber", ch=.012); k.box(X, .56, 0, .16, .09, 18, "timber", ch=.012)
        k.box(X, 3.14, 0, .17, .1, 18, "timber", ch=.012)
        wallboard(k, X + S * .02, .31, 0, 17.8, .42, "z", -S, "fine", .3)
        for i in range(-2, 3):
            for q in range(4):
                z = 4 * i - 1.42 + q * .945
                if abs(z) > 8.6: continue
                shoji(k, X + (.02 if q % 2 else -.02), 1.85, z, .965, 2.5, "z", -S, glow, 3, 7, .0)
            for e in (-2, 2):
                if abs(4 * i + e) < 9: k.box(X, 1.85, 4 * i + e, .13, 2.56, .2, "timber", ch=.012)
            # 위 살창은 뚫려 있어 햇살이 든다
            lattice(k, X, 3.33, 4 * i, 3.9, .3, 26, 1, "z", -S, "timber", .03, .04, .9) if abs(i) < 3 else None
        for y in (.98, 2.95): k.box(S * 7.86, y, 0, .06, .06, 17.8, "lacquer", ch=.008)
        for i in range(-2, 3):
            z = 4 * i
            k.box(S * 7.6, 1.65, z, .27, 3.3, .27, "timber", ch=.03)
            k.box(S * 7.6, .09, z, .33, .18, .33, "stone", ch=.03)
            bz = lambda y, w, h: k.lathe(S * 7.6, y, z, [(0, -h / 2), (w * .36 * 1.414, -h / 2), (w * .5 * 1.414, 0), (w * .5 * 1.414, h / 2), (0, h / 2)], "timber", 4, rot(0, PI / 4))
            bz(3.38, .56, .2)
            k.box(S * 7.6, 3.5, z, .22, .09, .9, "timber", ch=.02)
            lantern(k, lamps, S * 6.85, 2.78, z, top=3.52)
        beam(k, S * 7.65, 3.61, 0, .3, .24, 18)
        for z in (-7, -3, 1, 5): lantern(k, lamps, S * 2.5, 2.86, z, top=3.66)
        for z in range(-8, 9, 4): column(k, S * 3.65, z)
        for x in (3.65, 6.25): beam(k, S * x, 3.55, 0, .24, .26, 18, "timber")
        for j in range(-17, 18): beam(k, S * 5.66, 3.72, j * .52, 4.1, .1, .07, dense=.5, ch=.006)
        # 앞뒤 벽: 널판, 회벽, 세로 살
        for zz, f in ((-8.86, 1), (8.86, -1)):
            wallboard(k, S * 4.25, .5, zz, 8.4, .92, "x", f, "fine", .28)
            plaster(k, S * 4.2, 2.35, zz + f * .012, 8.4, 2.75, "x", f, tint=.92)
            for i in range(9): k.box(S * (.46 + i * .92), 1.85, zz + f * .04, .11, 3.7, .11, "timber", ch=.012)
            for i in range(18):
                if i % 2: k.box(S * (.0 + i * .46), 1.95, zz + f * .05, .04, 1.86, .05, "timber", ch=.006, dense=.7)
            for y, h in ((.06, .12), (.98, .1), (2.88, .1), (3.3, .1)): k.box(S * 4.25, y, zz + f * .06, 8.5, h, .1, "timber", ch=.01)
    # 천장
    for i in range(-8, 9): beam(k, i * .41, 3.73, 0, .069, .09, 18, dense=.5, ch=.006)
    n = 36
    for i in range(n): k.box(-8.5 + (i + .5) * 17 / n, 3.79, 0, 17 / n - .006, .03, 18, "timber", ch=.004, tint=rnd.uniform(.6, .9), skip="y+", dense=.45)
    for z in range(-8, 9, 4):
        beam(k, 0, 3.6, z, 16, .2, .24)
        beam(k, 0, 3.42, z, 7.1, .2, .22, "lacquer", tint=.85); k.box(0, 3.315, z, 7.0, .018, .23, "brass", tint=.6, ch=.003)
        for j in range(-8, 9):
            for f in (-1, 1): k.lathe(j * .4, 3.42, z + f * .11, [(0, .01), (.018, .008), (.026, 0)], "brass", 10, rot(f * PI / 2), tint=.7, dense=.4)
    # 틈으로 바깥빛이 새지 않게 뒤를 막는다
    k.box(0, 3.88, 0, 16.7, .06, 19, "timber", tint=.3, dense=.05)
    for s in (-1, 1):
        k.box(s * 8.14, .28, 0, .06, .66, 19, "timber", tint=.3, dense=.05); k.box(0, 1.9, s * 9.02, 18, 4, .1, "timber", tint=.3, dense=.05)
    round_window(k, .25)

    # 접수대
    k.box(-2, .44, 3.8, 1.94, .8, .44, "fine", tint=.8); k.box(-2, .05, 3.8, 2.02, .1, .54, "timber")
    k.box(-2, .885, 3.8, 2.22, .055, .78, "fine", ch=.014, tint=1.1, dense=1.8)
    for f in (-1, 1):
        for i in range(5):
            x = -2 + (i - 2) * .39; k.box(x, .47, 3.8 + f * .235, .35, .6, .03, "fine", ch=.01); k.box(x, .47, 3.8 + f * .247, .25, .48, .02, "trim", ch=.008, tint=.8)
            k.lathe(x, .47, 3.8 + f * .256, [(.03, 0), (.026, .007), (.01, .012), (0, .013)], "brass", 14, rot(f * PI / 2), tint=.8)
        for i in range(6): k.box(-2 + (i - 2.5) * .39, .47, 3.8 + f * .245, .045, .8, .05, "timber", ch=.006)
        for y in (.14, .81): k.box(-2, y, 3.8 + f * .25, 2, .04, .045, "timber", ch=.006)
    for s in (-1, 1):   # 펼친 명부
        k.box(-2 + .15 * s, .93, 3.85, .3, .035, .38, "paper", rot(0, 0, -s * .06), ch=.006, tint=.82, grain=2)
        for j in range(6): k.box(-2 + s * (.05 + j * .04), .9505 - .0024 * j, 3.85, .006, .001, .26, "ink", rot(0, 0, -s * .06), tint=1, dense=.3)
    k.box(-2, .917, 3.85, .64, .01, .41, "trimcloth", ch=.002)
    k.lathe(-2.68, .912, 3.84, [(0, 0), (.13, 0), (.14, .012), (.14, .035), (.12, .04), (.11, .028), (0, .024)], "stone", 24, tint=.45)
    k.rod(-2.5, .925, 3.7, .008, .24, "bamboo", rot(PI / 2, 0, .3), seg=8)
    k.lathe(-2.86, .912, 3.72, [(0, 0), (.09, 0), (.095, .01), (.085, .05), (.06, .1), (.03, .12), (.012, .125), (.012, .15), (0, .152)], "brass", 24)
    k.box(-1.36, 1.05, 3.6, .7, .025, .04, "fine"); [k.box(-1.36 + s * .34, .98, 3.6, .025, .15, .05, "fine") for s in (-1, 1)]
    for j in range(5):   # 방 열쇠와 나무패
        x = -1.6 + .11 * j; k.tube([(x, 1.04, 3.625), (x, 1.0, 3.627)], .002, "cloth", 4, dense=.3)
        k.box(x, .955, 3.627, .055, .1, .012, "board", ch=.003, tint=1.1); k.box(x, .955, 3.634, .012, .05, .002, "wax", ch=.0005)
    k.model("antique_ceramic_vase_01", -1.12, .912, 3.95, height=.3)

    # 칠 호실
    partition(k, 2, -6, 5.9, "z"); partition(k, 3, -3, 2, "x"); partition(k, 7, -3, 2, "x")
    for x in (3, 7):
        for o in (-.46, .46): shoji(k, x + o, 1.4, -2.875 + (.018 if o > 0 else -.016), .95, 2.42, "x", 1, glow * .12, 4, 7, .42)
    k.box(5, 2.69, -2.9, 6.1, .15, .26, "timber"); k.box(5, .02, -2.95, 2.0, .04, .2, "timber")
    for s in (-1, 1): k.box(5 + s, 1.32, -2.95, .14, 2.62, .24, "timber", ch=.014)
    k.box(5, 3.2, -3, 2.1, .9, .1, "timber", tint=.8); lattice(k, 5, 3.2, -2.93, 1.9, .7, 16, 2, "x", 1, "fine", .02, .03)
    cabinet(k, 3, -7); cup(k, 2.77, .8, -7); cup(k, 3.23, .8, -7, mat="celadon"); k.model("tea_set_01", 3.0, .8, -7.22, width=.42, tris=6000)
    cabinet(k, 5, -7); bottle(k, 5, .79, -7)
    cabinet(k, 7, -7); y = papers(k, 7, .79, -7, .5, .36); k.box(6.86, y + .003, -7, .06, .003, .37, "wax", ch=.0005)
    for i in range(5): k.box(6.98 + i * .05, y + .001, -7, .009, .001, .25, "ink", dense=.3)

    # 주방과 탕
    stove(k, -5.4, -4)
    k.rod(-5.4, 3.3, -4, .018, 2.6, "iron", rot(0, 0, PI / 2))
    for j in range(3):
        x = -6.36 + j * .87
        k.tube([(x, 3.6, -4), (x, 3.3, -4)], .008, "iron", 6); k.tube([(x + .02, 3.3, -4), (x + .035, 3.2, -4), (x, 3.16, -4)], .006, "iron", 6)
        k.model("brass_pan_01", x, 2.78, -4.03, height=.105, R=rot(PI / 2), tris=2500)
    bath(k, -6.2, 1)

    # 소품
    table(k, -4.38, -2.87, .86, .56, .75); k.model("tea_set_01", -4.6, .782, -2.98, width=.46, tris=6000)
    table(k, 5, 4.9, .86, .56, .75); k.model("wooden_bowl_02", 5.3, .782, 5.05, width=.17)
    cabinet(k, -6, -7); vessel(k, -6, .79, -7, .3, .56, "glaze", .66); k.lathe(-6, 1.29, -7, [(.19, 0), (0, .001)], "tea", 24, tint=.3)
    k.model("wooden_bowl_01", -5.62, .79, -6.8, width=.2)
    screen(k, -3, -2, glow)
    cabinet(k, 3, 1); k.model("wicker_basket_02", 3, .79, 1, width=.62)
    for i in range(3):
        k.rod(2.84 + i * .16, 1.12, 1, .062, .36, "cloth", rot(PI / 2, 0, rnd.uniform(-.1, .1)), seg=16, tint=(1.3, .55, 1.1)[i])
    for s in (-1, 1): k.box(-3.8 + s, 1.25, -8, .15, 2.5, .17, "timber", ch=.016)
    k.box(-3.8, 2.56, -8, 2.5, .15, .2, "timber", ch=.016)
    wallboard(k, -3.8, 1.22, -8.74, 1.6, 2.4, "x", 1, "board", .27)
    for y in (.4, 2.0): k.box(-3.8, y, -8.71, 1.6, .1, .03, "iron", ch=.006)
    for s in (-1, 1): k.box(-3.8 + s * .84, 1.25, -8.74, .1, 2.5, .1, "timber")
    return dict(skip=0, lampw=34 if not night else 24)


def door(k, night):
    """빗장이 걸린 칠 호실 문. 풀리면 사라진다"""
    for o in (-.46, .46): shoji(k, 5 + o, 1.3, -2.96 + (.018 if o > 0 else -.016), .95, 2.42, "x", 1, .1, 4, 7, .42)
    k.box(5, 1.18, -2.9, 1.5, .085, .05, "timber", ch=.012)
    for x in (4.6, 5.4): k.box(x, 1.18, -2.89, .06, .2, .075, "iron", ch=.008)
    k.lathe(5, 1.08, -2.86, [(0, -.05), (.05, -.05), (.055, 0), (.05, .05), (0, .05)], "brass", 16, rot(PI / 2))
