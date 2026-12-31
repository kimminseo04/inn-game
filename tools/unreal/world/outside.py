"""바깥 다섯 장소: 나루, 장터, 수몰 마을, 종루, 수문. 자리는 InnCoreMap.cpp와 같다."""
import math, os
import numpy as np
from kit import rot, rnd
import inn
from inn import lantern, beam, bottle, cabinet, papers, table, vessel, wallboard, plaster, lattice
PI = math.pi


def deck(k, wet=1):
    """물 위에 세운 널 마루와 말뚝"""
    n = 40
    for i in range(n):
        x = -8.64 + (i + .5) * 17.28 / n; z = -9 - rnd.random() * 2
        while z < 9:
            L = rnd.uniform(2.4, 5); a, b = max(z, -9 + rnd.uniform(-.05, .05)), min(z + L, 9 + rnd.uniform(-.05, .05)); z += L
            if b - a < .15: continue
            k.box(x + rnd.uniform(-.003, .003), -.03 + rnd.uniform(-.004, .004), (a + b) / 2, .432 - .016, .06, b - a - .008, "deck", rot(rnd.uniform(-.0008, .0008), rnd.uniform(-.001, .001), rnd.uniform(-.006, .006)), ch=.009, tint=rnd.uniform(.66, 1.15), dense=1.3)
            for e in (a + .08, b - .08):
                for s in (-.12, .12): k.lathe(x + s, .001, e, [(.009, -.002), (.007, .003), (0, .004)], "iron", 6, dense=.2)
    for z in range(-8, 9, 4): k.box(0, -.16, z, 17.3, .2, .22, "timber", ch=.02, dense=.5)
    for s in (-1, 1):
        k.box(s * 8.68, -.05, 0, .14, .2, 18.2, "timber", ch=.025); k.box(0, -.05, s * 9.05, 17.4, .2, .14, "timber", ch=.025)
        for z in range(-9, 10, 3): k.rod(s * 8.55, -1.1, z * .98, .13, 2, "moss", tint=.7, seg=12)
        for x in range(-8, 9, 4): k.rod(x, -1.1, s * 8.95, .13, 2, "moss", tint=.7, seg=12)


def frame(k, lamps, cross, lit=1.0):
    """기둥 열 개, 이어 주는 보, 매단 등롱"""
    for s in (-1, 1):
        for i in range(-2, 3):
            z = 4 * i
            k.box(s * 7.6, 1.8, z, .28, 3.6, .28, "timber", rot(rnd.uniform(-.006, .006), rnd.uniform(-.05, .05), rnd.uniform(-.006, .006)), ch=.03)
            k.box(s * 7.6, .1, z, .42, .2, .42, "stone", ch=.04)
            k.box(s * 7.6, 3.42, z, .5, .16, .5, "timber", ch=.04); k.box(s * 7.6, 3.3, z, .36, .1, .36, "timber", ch=.02)
            for t in (-1, 1): k.box(s * 7.6, 3.2, z + t * .42, .1, .1, .75, "timber", rot(t * .75), ch=.012)
            lantern(k, lamps, s * 6.85, 2.78, z, lit=lit * rnd.uniform(.85, 1.1), top=3.5)
            k.box(s * 7.1, 3.52, z, 1.2, .1, .1, "timber", ch=.012)
            if cross: beam(k, 0, 3.66, z, 16, .24, .22, ch=.025)
        beam(k, s * 7.65, 3.64, 0, .28, .26, 18.6, ch=.03)
        for z in (-7, -3, 1, 5): lantern(k, lamps, s * 2.5, 2.86, z, lit=lit * rnd.uniform(.85, 1.1), top=3.62)
        # 등을 건 밧줄
        zs = np.linspace(-9, 9, 37); k.tube([(s * 2.5, 3.62 + .05 * math.cos((z + 7) / 4 * 2 * PI) - .02, z) for z in zs], .011, "cloth", 6, tint=.45, dense=.4)
    if not cross:
        for z in (-8.0, 8.0): beam(k, 0, 3.68, z, 15.6, .2, .2, ch=.025)
        for z in (0,): beam(k, 0, 3.7, z, 15.6, .16, .16, ch=.02)


def roof(k, x, y, z, w, d, rise, R=0, over=.45, fine=1, mat="tile"):
    """박공 기와지붕. 용마루는 x 방향, 처마는 살짝 들린다"""
    M = rot(0, R); half = d / 2 + over; L = w + over * 1.6
    ny = max(5, int(8 * fine))
    prof = lambda t: (t * half, rise * (1 - t) ** 1.25 + .0)       # 용마루에서 처마로, 오목한 물매
    for s in (-1, 1):
        def fn(u, v):
            q, h = prof(v); c = abs(u - .5) * 2; return M @ np.array([(u - .5) * L * (1 if s > 0 else -1), h + .22 * c ** 4 * v, s * q]) + [x, y, z]
        k.sheet(fn, 10, ny, L, half * 1.2, mat, tint=.55, both=True, dense=.6)
        n = max(6, int(L / (.24 / fine)))
        for i in range(n + 1):   # 수키와
            u = i / n; pts = [fn(min(max(u, .004), .996), v) + np.array([0, .03, 0]) for v in np.linspace(.02, 1, ny + 1)]
            k.tube(pts, .055 / max(fine, .6) * .9, mat, 6 if fine >= 1 else 5, tint=rnd.uniform(.75, 1.2), dense=.5)
    ridge = [M @ np.array([(u - .5) * L, rise + .1 + .16 * (abs(u - .5) * 2) ** 3, 0]) + [x, y, z] for u in np.linspace(0, 1, 9)]
    k.tube(ridge, .12, mat, 8, tint=.8); k.tube([p + [0, .1, 0] for p in ridge], .07, mat, 8, tint=1)
    for s in (-1, 1): k.lathe(*(M @ np.array([s * L / 2, rise + .27, 0]) + [x, y, z]), [(0, -.14), (.13, -.1), (.16, .02), (.09, .16), (0, .24)], mat, 8)


def house(k, x, z, w, h, d, lit, R=0, tall=False):
    """멀리 물 위에 선 집: 기단, 나무 뼈대, 회벽, 창"""
    M = rot(0, R); at = lambda a, b, c: tuple(M @ np.array([a, b, c]) + [x, 0, z])
    base = .5; k.box(*at(0, -.4, 0), w + .3, 1.9, d + .3, "moss", M, ch=.04, tint=.6, dense=.25)
    k.box(*at(0, base + (h - base) / 2, 0), w - .06, h - base, d - .06, "oldplaster", M, ch=.01, tint=.4, dense=.35, grain=1)
    floors = max(1, round((h - base) / 2.5)); fh = (h - base) / floors; n = max(2, round(w / 1.1))
    for f in range(floors + 1): k.box(*at(0, base + f * fh, 0), w + .1, .16, d + .1, "timber", M, ch=.02, tint=.7, dense=.3)
    for s in (-1, 1):
        for i in range(n + 1): k.box(*at(-w / 2 + w * i / n, base + (h - base) / 2, s * d / 2), .13, h - base, .13, "timber", M, ch=.02, tint=.75, dense=.3)
    for f in range(floors):
        for i in range(n):
            u = -w / 2 + w * (i + .5) / n; yy = base + (f + .52) * fh
            if rnd.random() < .22: continue
            on = rnd.random() < lit; g = rnd.uniform(.35, 1.0) * on
            c = np.array(at(u, yy, d / 2 + .01))
            ww, hh = w / n * .62, fh * .46
            q = M @ np.array([1., 0, 0])
            k.sheet(lambda a, b: c + q * (a - .5) * ww + [0, (b - .5) * hh, 0], 1, 1, ww, hh, "houselit" if on else "paper", tint=.4 if not on else 1, glow=g, dense=.3)
            for a in np.linspace(-.5, .5, 5): k.box(*(c + q * a * ww + M @ np.array([0, 0, .03])), .035, hh, .03, "timber", M, ch=.003, tint=.6, dense=.25)
            for b in np.linspace(-.5, .5, 4): k.box(*(c + [0, b * hh, 0] + M @ np.array([0, 0, .03])), ww, .035, .03, "timber", M, ch=.003, tint=.6, dense=.25)
        if f:   # 층 사이 눈썹지붕
            for i in range(int(w / .22)): k.box(*at(-w / 2 + (i + .5) * .22, base + f * fh + .02, d / 2 + .3), .17, .05, .7, "tile", M @ rot(.42), ch=.015, tint=rnd.uniform(.7, 1.15), dense=.25)
    roof(k, *at(0, h - .02, 0), w, d, min(1.5, d * .28), R, .55, .6)


def village(k, lit, drown=0):
    """규칙이 놓은 스물다섯 채. 자리와 높이를 그대로 따른다"""
    for i in range(-12, 13):
        h = 3 + 4 * abs(math.sin(i * 17.0)); z = -22 - math.cos(i) * 5
        if i % 2 and h < 4.6: continue        # 겹치는 낮은 집은 이웃 집의 곁채가 된다
        w = rnd.uniform(3.2, 4.4)
        house(k, i * 3 + rnd.uniform(-.3, .3), z, w, h, rnd.uniform(4.2, 5.4), lit, rnd.uniform(-.22, .22))
    # 양옆과 뒤쪽 물가
    for x, z, R in ((-27, -10, 1.2), (-31, 2, 1.5), (-26, 14, 1.9), (28, -9, -1.3), (30, 5, -1.6), (25, 16, -2.0), (-12, 30, PI - .3), (3, 33, PI), (16, 29, PI + .3)):
        house(k, x, z, rnd.uniform(3.5, 5), rnd.uniform(3.4, 6.4), rnd.uniform(4, 5.4), lit * .8, R)
    # 안개 너머 산줄기
    for r, top, t in ((62, 15, .5), (90, 27, .32)):
        a0 = rnd.random() * 9
        def fn(u, v):
            a = u * 2 * PI; hh = top * (.42 + .3 * math.sin(a * 3 + a0) + .17 * math.sin(a * 7 + a0 * 2) + .09 * math.sin(a * 17) + .05 * math.sin(a * 41 + 1))
            return np.array([math.sin(a) * (r + 14 * v), -1 + max(hh, 1.2) * v, -math.cos(a) * (r + 14 * v)])
        k.sheet(lambda u, v: fn(1 - u, v), 260, 4, 60, 8, "moss", tint=t * .5, dense=.03)


def gatepost(k, x, z, label=True):
    """나가는 길의 문: 기둥 둘과 처마"""
    for s in (-1, 1):
        k.box(x + s, 1.3, z, .16, 2.6, .18, "timber", ch=.018); k.box(x + s, .1, z, .32, .2, .34, "stone", ch=.03)
    k.box(x, 2.62, z, 2.7, .13, .2, "timber", ch=.02); k.box(x, 2.0, z, 1.9, .07, .1, "timber", ch=.01)
    for s in (-1, 1):
        for i in range(12): k.box(x + (i - 5.5) * .245, 2.8, z + s * .2, .19, .04, .52, "tile", rot(s * .5), ch=.012, tint=rnd.uniform(.75, 1.15), dense=.5)
    k.tube([(x - 1.5, 2.94, z), (x + 1.5, 2.94, z)], .06, "tile", 8)


def boat(k, x, z, L=6.8, W=2.6):
    """나루에 매어 둔 나룻배"""
    def hull(o):
        def fn(u, v):
            t = (u - .5) * 2; b = (1 - abs(t) ** 2.6) ** .8; a = (v - .5) * PI * .96
            return np.array([x + math.sin(a) * (W / 2 * b + .05) * o, .62 - (math.cos(a)) * .62 * (b * .75 + .25) + .42 * abs(t) ** 3, z + t * L / 2])
        return fn
    k.sheet(hull(1), 28, 14, L, W * 1.4, "board", tint=.75, both=True, turn=True)
    for s in (-1, 1): k.tube([hull(1)(u, 0 if s < 0 else 1) for u in np.linspace(.01, .99, 24)], .05, "timber", 8)
    for t in (-.55, -.2, .2, .55): k.box(x, .48, z + t * L / 2, W * (1 - abs(t) ** 2.6) ** .8 * .97, .05, .3, "board", ch=.01)
    k.box(x, .16, z, W * .6, .04, L * .7, "board", ch=.01)
    k.rod(x + .5, .62, z + .3, .03, 4.6, "timber", rot(PI / 2 - .06, .12), seg=8)
    k.model("wooden_bucket_01", x - .5, .5, z + .75, width=.42); k.model("wicker_basket_01", x + .4, .5, z - .75, width=.5)


def stall(k, s, z, wet, goods):
    """장터 가게: 뒷벽과 진열대. 바깥 크기 1.1 x 4 x 2.8"""
    X = 6.6 * s; f = -s
    k.box(X + s * .5, 1.4, z, .08, 2.8, 3.9, "timber", tint=.5, dense=.4)
    wallboard(k, X + s * .44, 1.4, z, 3.8, 2.75, "z", f, "board" if not wet else "deck", .24)
    for t in (-1, 1):
        for q in (-.48, .48): k.box(X + q, 1.4, z + t * 1.93, .13, 2.8, .13, "timber", ch=.015)
        wallboard(k, X, 1.4, z + t * 1.95, .9, 2.7, "x", 1, "board" if not wet else "deck", .22)
    k.box(X, 2.74, z, 1.1, .12, 4, "timber", ch=.015)
    # 진열대
    k.box(X + f * .1, .42, z, .86, .8, 3.7, "board", ch=.012, tint=.8); wallboard(k, X + f * .54, .42, z, 3.7, .78, "z", f, "board" if not wet else "deck", .3)
    k.box(X + f * .1, .86, z, .96, .05, 3.82, "fine", ch=.012)
    for y in (1.42, 1.98): k.box(X + s * .22, y, z, .42, .035, 3.74, "board", ch=.008)
    if goods:
        for y, dep in ((1.44, .22), (2.0, .22), (.885, -.12)):
            o = -1.7
            while o < 1.7:
                kind = rnd.random(); p = (X + s * dep + rnd.uniform(-.05, .05), y, z + o); top = .42 if y < 1.9 and y > 1 else .5
                if kind < .36: bottle(k, *p, rnd.uniform(.5, .78), rnd.random() < .5, rnd.choice(["celadon", "glaze", "celadon"])); o += .33
                elif kind < .56: k.model(rnd.choice(["ceramic_vase_01", "ceramic_vase_02", "antique_ceramic_vase_01", "brass_vase_01", "brass_vase_03"]), *p, height=rnd.uniform(.24, top - .06), ry=rnd.random() * 6, tris=1500); o += .3
                elif kind < .7: k.model(rnd.choice(["brass_pot_01", "brass_pot_02", "jug_01"]), *p, height=rnd.uniform(.18, .27), ry=rnd.random() * 6, tris=1800); o += .36
                elif kind < .84:
                    for q in range(rnd.randint(2, 4)): k.lathe(p[0], y + q * .035, p[2], [(0, .006), (.05, 0), (.06, .004), (.1, .035), (.112, .06), (.106, .06), (.09, .035), (0, .014)], rnd.choice(["porcelain", "celadon"]), 18)
                    o += .28
                else: k.box(p[0], y + .09, p[2], .26, .18, .3, "board", rot(0, rnd.uniform(-.3, .3)), ch=.008); o += .38
    else:
        for i in range(5):
            o = -1.5 + i * .7
            if rnd.random() < .6: k.model(rnd.choice(["ceramic_vase_01", "jug_01", "wooden_bucket_01"]), X + s * .1, .885, z + o, height=.24, ry=i, tris=1500)
    # 처마: 규칙의 지붕판과 같은 자리와 기울기
    A = rot(0, 0, s * .18); c = np.array([5.6 * s, 2.65, z])
    for i in range(9): k.box(*(c + A @ np.array([0, -.03, -2.05 + i * .512])), 3.6, .07, .07, "timber", A, ch=.008)
    for q in (-1.7, -.6, .6, 1.7): k.box(*(c + A @ np.array([q, -.09, 0])), .08, .08, 4.35, "timber", A, ch=.01)
    if wet:
        for i in range(17): k.box(*(c + A @ np.array([-1.72 + i * .215, .05 + rnd.uniform(-.006, .006), 0])), .24, .025, 4.4, "deck", A @ rot(0, 0, -s * .06), ch=.006, tint=rnd.uniform(.6, 1.05))
    else:
        def cloth(u, v): a = (u - .5) * 3.8; b = (v - .5) * 4.4; return c + A @ np.array([a, .03 - .045 * math.sin((v * 8.0 % 1) * PI) + .012 * math.sin(a * 5 + b), b]) if s > 0 else c + A @ np.array([-a, .03 - .045 * math.sin((v * 8.0 % 1) * PI) + .012 * math.sin(a * 5 + b), b])
        k.sheet(lambda u, v: cloth(u, 1 - v), 18, 48, 3.8, 4.4, "awning", both=True, tint=.9)
        e = c + A @ np.array([-s * 1.9, .02, 0])
        k.sheet(lambda u, v: e + np.array([-s * .02 * math.sin(u * 40), -v * (.24 + .05 * abs(math.sin(u * PI * 9))), (u - .5) * 4.4 * -s]), 60, 3, 4.4, .28, "awning", both=True, tint=.75)
    for t in (-1, 1): k.box(5.6 * s - s * 1.55, 1.18, z + t * 2.0, .09, 2.36, .09, "timber", ch=.012) if False else None


def bell(k, x, y, z, r, h):
    """범종. 가운데가 배부르고 아래에 띠와 연꽃 자리가 있다"""
    p = [(r * .82, 0), (r, 0), (r * 1.01, .05 * h), (r * .985, .06 * h), (r * .985, .12 * h), (r * 1.0, .13 * h), (r * .97, .3 * h), (r * .92, .55 * h), (r * .86, .75 * h), (r * .87, .76 * h), (r * .85, .83 * h), (r * .8, .84 * h), (r * .72, .93 * h), (r * .5, .985 * h), (r * .2, h), (0, h)]
    k.lathe(x, y, z, p, "bronze", 56); k.lathe(x, y, z, [(r * .82, 0), (r * .8, .5 * h), (r * .6, .85 * h), (0, .9 * h)][::-1], "bronze", 40, tint=.3)
    for q in range(4):
        a0 = q * PI / 2 + PI / 4
        for i in range(3):
            for j in range(3):
                a = a0 + (i - 1) * .2; hh = h * (.62 + j * .055); rr = r * (.905 - j * .012)
                k.lathe(x + rr * math.sin(a), y + hh, z + rr * math.cos(a), [(.032 * r, 0), (.025 * r, .034 * r), (0, .048 * r)], "bronze", 8, rot(0, a) @ rot(PI / 2), tint=1.2, dense=.5)
        a = q * PI / 2; k.lathe(x + r * .985 * math.sin(a), y + h * .24, z + r * .985 * math.cos(a), [(q0 * r, q1 * r) for q0, q1 in ((.15, 0), (.15, .023), (.115, .034), (.1, .017), (0, .023))], "bronze", 20, rot(0, a) @ rot(PI / 2), tint=1.25)
    k.tube([(x - .16, y + h * .98, z), (x - .13, y + h + .16, z), (x, y + h + .24, z), (x + .13, y + h + .16, z), (x + .16, y + h * .98, z)], .05, "bronze", 10)


def smallbell(k, x, y, z):
    k.box(x, y + .02, z, .62, .04, .4, "timber", ch=.01)
    for s in (-1, 1): k.box(x + s * .28, y + .36, z, .05, .7, .07, "timber", ch=.01)
    k.box(x, y + .72, z, .72, .06, .09, "timber", ch=.014); bell(k, x, y + .18, z, .2, .42)


def waterline(k):
    pass


def build(k, name, night, lamps):
    level = int(name[1]); lit = {1: .12, 2: .45, 3: .1, 4: .1, 5: .08}[level]
    on = .85
    deck(k); frame(k, lamps, level in (2, 4), on)
    village(k, lit)
    k.lathe(-9, 15, -52, [(1.9 * math.sin(a), -1.9 * math.cos(a)) for a in np.linspace(0, PI, 14)], "moon", 28, glow=1, tint=1)
    info = dict(lampw=80 if night else 5, skytint=(.52, .68, 1.0) if night else (.86, .9, 1.0), water=.17 if name == "p3_night" else -.24, hdri="rogland_moonlit_night" if night else "kloofendal_misty_morning_puresky", hdrik=.055 if night else 1.0)
    prop = lambda x, z: cabinet(k, x, z)
    gatepost(k, 0, -7) if level != 5 else gatepost(k, 0, -6.98)
    if level == 1:
        prop(-3, 2); bottle(k, -3, .79, 2)   # 깨진 병: 옆에 떨어진 조각
        for i in range(9):
            a = rnd.random() * 6.3; r = rnd.uniform(.2, .36); k.box(-3 + r * math.sin(a), .797, 2 + r * math.cos(a) * .8, .05, .006, .03, "celadon", rot(rnd.uniform(-.2, .2), a, rnd.uniform(-.2, .2)), ch=.001)
        prop(4, -4); y = papers(k, 4, .79, -4, .5, .36, 8); k.box(4.32, .83, -4.2, .09, .07, .09, "wax", ch=.01)
        boat(k, -4, -11.6)
    if level == 2:
        for x, z in ((-4, 3), (-4, -4)): prop(x, z); bottle(k, x, .79, z)
        prop(4, -3); papers(k, 4, .79, -3, .3, .42, 14); k.box(4, .895, -3, .32, .012, .44, "trimcloth", rot(0, .04), ch=.002)
    if level == 3:
        prop(5, -4); papers(k, 5, .79, -4, .5, .36, 6); prop(-3, 2); smallbell(k, -3, .79, 2)
        if not night: info["sun"] = (.8, .75, .5, 2.2, (1, .93, .82))
    if level in (2, 3):
        for s in (-1, 1):
            for z in (-4, 3): stall(k, s, z, level == 3, level == 2)
    if level == 4:
        prop(-4, 2); bottle(k, -4, .79, 2)
        bell(k, 0, 1.62, -3, .88, 1.55); k.box(0, 3.5, -3, .3, .34, 5.2, "timber", ch=.03)
        k.rod(-1.5, 2.1, -3, .1, 1.5, "timber", rot(0, 0, PI / 2), seg=16)
        for x in (-2.0, -1.1): k.tube([(x, 2.2, -3), (x, 3.66, -3)], .012, "cloth", 6, tint=.6)
    if level == 5:
        prop(-5, -2); k.rod(-5, 1.25, -2, .05, .9, "iron", seg=12); k.rod(-5, 1.72, -2, .045, .6, "timber", rot(0, 0, PI / 2), seg=12); k.lathe(-5, .79, -2, [(0, 0), (.24, 0), (.24, .05), (.12, .08), (.1, .2), (0, .2)], "iron", 24)
        boat(k, -4, -11.6)
        for s in (-1, 1):    # 수문을 잡는 돌기둥
            for j in range(6): k.box(s * 2.9, .28 + j * .56, -7.6, .72 + rnd.uniform(-.03, .03), .54, .8 + rnd.uniform(-.03, .03), "stone", rot(0, rnd.uniform(-.02, .02)), ch=.035, tint=rnd.uniform(.75, 1.1))
            k.rod(s * 2.9, 3.6, -7.6, .24, .5, "timber", rot(PI / 2), seg=20)
        from kit import Kit
        g = Kit(); gate(g); info["part"] = ("gate", g, (0, 1.3, -7.6))
        k.box(0, 3.62, -7.6, 5.4, .22, .24, "timber", ch=.03)
    return info


def gate(k):
    """귀환 수문: 쇠띠를 두른 널문. 규칙의 문과 같은 크기로, 가운데가 원점"""
    for i in range(14): k.box(-2.5 + (i + .5) * 5 / 14, 0, 0, 5 / 14 - .008, 2.6, .14, "deck", ch=.014, tint=rnd.uniform(.6, 1))
    for y in (-1.0, 0, 1.0):
        for s in (-1, 1):
            k.box(0, y, s * .09, 5, .17, .04, "iron", ch=.008)
            for i in range(14): k.lathe(-2.5 + (i + .5) * 5 / 14, y, s * .11, [(.03, 0), (.024, .016), (0, .024)], "iron", 10, rot(s * PI / 2), dense=.4)
