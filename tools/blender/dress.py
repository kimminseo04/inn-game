"""공간마다 소품을 빽빽하게 놓는다 (Gemini 목록 tools/blender/dress.json). build_inn.py가 부른다.
자리: wall = 뒤에 벽이 있는 곳(문 앞은 비움), corner = 모서리, center = 가운데(문을 잇는 길은 비움), hang = 천장.
이미 있는 충돌 상자·단서 자리·금줄·숨을 곳과 겹치면 놓지 않는다."""
import json, math, os, random

def run(B):
    box, cyl, SOLIDS, LAMPS, UP = B["box"], B["cyl"], B["SOLIDS"], B["LAMPS"], B["UP"]
    root = B["ROOT"]
    data = json.load(open(os.path.join(root, "tools", "blender", "dress.json"), encoding="utf-8"))
    story = json.load(open(os.path.join(root, "web", "data", "story.json"), encoding="utf-8"))
    rnd = random.Random(7)
    keep = []      # 비워 둘 곳 (블렌더 x0,y0,x1,y1,z0,z1)
    for pl in story["places"]:
        X, Y = pl["at"]; z = pl.get("floor", 0) * UP
        keep.append((Y / 100 - 1.8, X / 100 - 1.8, Y / 100 + 1.8, X / 100 + 1.8, z - .5, z + 3))   # 단서·인물 앞 1.8m는 비움
    for g in story["gates"]:
        X, Y = g["at"]; z = g.get("floor", 0) * UP
        keep.append((Y / 100 - 1.8, X / 100 - 1.8, Y / 100 + 1.8, X / 100 + 1.8, z - .5, z + 3))
    for x0, y0, x1, y1, z0, z1 in B["EXTRA_KEEP"]: keep.append((x0, y0, x1, y1, z0, z1))
    placed = []

    def solids_hit(x0, y0, x1, y1, z0, z1, floor_ok=.06, zf=0.):
        for s in SOLIDS:          # three 좌표: x, y(위), z(=-블렌더 y)
            sx0, sz0, sy0, sx1, sz1, sy1 = s[0], s[1], -s[5], s[3], s[4], -s[2]
            if sz1 <= zf + floor_ok and sz0 < zf: continue          # 바닥판
            if sx0 < x1 and sx1 > x0 and sy0 < y1 and sy1 > y0 and sz0 < z1 and sz1 > z0: return True
        return False
    def free(x0, y0, x1, y1, z0, z1, zf):
        if solids_hit(x0, y0, x1, y1, z0, z1, zf=zf): return False
        if not floor_under(x0, y0, x1, y1, zf): return False
        for k in keep + placed:
            if k[0] < x1 and k[2] > x0 and k[1] < y1 and k[3] > y0 and k[4] < z1 and k[5] > z0: return False
        return True
    def floor_under(x0, y0, x1, y1, zf):
        # 네 귀퉁이와 가운데 아래에 바닥이 있어야 한다 (계단 구멍·트인 홀 위에 뜨지 않게)
        for px, py in ((x0 + .05, y0 + .05), (x1 - .05, y0 + .05), (x0 + .05, y1 - .05), (x1 - .05, y1 - .05), ((x0 + x1) / 2, (y0 + y1) / 2)):
            hit = False
            for s in SOLIDS:
                if s[0] <= px <= s[3] and -s[5] <= py <= -s[2] and abs(s[4] - zf) < .08: hit = True; break
            if not hit: return False
        return True
    def wall_behind(x, y, nx, ny, half, zf):
        # 뒤(바깥쪽)로 .2m 안에 벽이 있어야 하고, 좌우 half+.9m 까지도 벽이어야(문 앞 아님)
        for t in (-half - .9, -half, 0, half, half + .9):
            px, py = x - nx * .15 + (-ny) * t, y - ny * .15 + nx * t
            if not solids_hit(px - .06, py - .06, px + .06, py + .06, zf + .9, zf + 1.1, zf=zf): return False
        return True

    for sp in B["SPACES"]:
        name, key, x0, y0, x1, y1, zf, ch = sp
        items = [it for it in data.get(key, []) if not (it[4] == "center" and name in B["NO_CENTER"])]
        if min(x1 - x0, y1 - y0) < 2.6: items = [it for it in items if it[4] == "hang" or min(it[1], it[2]) <= 30 or kind(it[0]) in ("decor", "window")]
        for it in items:
            nm, w, d, h, where, n = it[0], it[1] / 100, it[2] / 100, it[3] / 100, it[4], int(it[5]) if len(it) > 5 else 1
            n = min(max(2, n * 2) if where != "hang" else n, 12)   # 민서: 더 빽빽하게 → 목록 개수의 2배까지 (자리가 없으면 덜 놓임)
            done, tries = 0, 0
            while done < n and tries < 400:
                tries += 1
                if where == "hang":
                    x, y = rnd.uniform(x0 + 1, x1 - 1), rnd.uniform(y0 + 1, y1 - 1)
                    z = zf + ch - .1; h = min(h, .6)
                    bb = (x - w / 2, y - d / 2, x + w / 2, y + d / 2, z - h, z)
                    if any(k[0] < bb[2] and k[2] > bb[0] and k[1] < bb[3] and k[3] > bb[1] and k[4] < bb[5] and k[5] > bb[4] for k in placed): continue
                    if solids_hit(*bb, zf=zf): continue
                    # GPT 검토: 천장 소품도 단서·관문·계단 보호 구역(같은 층) 위에는 달지 않는다 (시야 가림)
                    if any(k[0] < bb[2] and k[2] > bb[0] and k[1] < bb[3] and k[3] > bb[1] and k[4] < zf + ch and k[5] > zf for k in keep): continue
                    make(B, nm, x, y, z - h, w, d, h, False); placed.append(bb); done += 1; continue
                side = rnd.choice("NSEW")
                ww, dd = (w, d) if side in "NS" else (d, w)
                if where in ("wall", "corner"):
                    if where == "corner": t = rnd.choice((0, 1))
                    else: t = rnd.random()
                    if side == "N": x, y, nx, ny = x0 + ww / 2 + .05 + t * (x1 - x0 - ww - .1), y1 - dd / 2 - .03, 0, -1
                    if side == "S": x, y, nx, ny = x0 + ww / 2 + .05 + t * (x1 - x0 - ww - .1), y0 + dd / 2 + .03, 0, 1
                    if side == "E": x, y, nx, ny = x1 - ww / 2 - .03, y0 + dd / 2 + .05 + t * (y1 - y0 - dd - .1), -1, 0
                    if side == "W": x, y, nx, ny = x0 + ww / 2 + .03, y0 + dd / 2 + .05 + t * (y1 - y0 - dd - .1), 1, 0
                    # 벽 안쪽 면에 붙이기: 벽 두께만큼 안으로 밀어 보며 처음 빈 자리
                    ok = False
                    for push in (0, .08, .16, .24):
                        xx, yy = x + nx * push, y + ny * push
                        bb = (xx - ww / 2, yy - dd / 2, xx + ww / 2, yy + dd / 2, zf + .01, zf + h)
                        if free(*bb, zf) and wall_behind(xx - nx * (ww / 2), yy - ny * (dd / 2),   # GPT 검토: 동·서벽은 x 폭(ww)으로 뒤를 본다
                                                         nx, ny, (ww if side in "NS" else dd) / 2, zf):
                            ok = True; x, y = xx, yy; break
                    if not ok: continue
                else:   # center: 가운데 1.8m 십자 길은 비움
                    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                    x, y = rnd.uniform(x0 + 1.2, x1 - 1.2), rnd.uniform(y0 + 1.2, y1 - 1.2)
                    if abs(x - cx) < .9 + w / 2 or abs(y - cy) < .9 + d / 2: continue
                    bb = (x - w / 2 - .4, y - d / 2 - .4, x + w / 2 + .4, y + d / 2 + .4, zf + .01, zf + h)
                    if not free(*bb, zf): continue
                    ww, dd = w, d
                bb = (x - ww / 2, y - dd / 2, x + ww / 2, y + dd / 2, zf, zf + max(h, .05))
                make(B, nm, x, y, zf, ww, dd, h, h > .35)
                placed.append(bb if where != "center" else (bb[0] - .4, bb[1] - .4, bb[2] + .4, bb[3] + .4, bb[4], bb[5]))
                done += 1
    print("DRESS placed", len(placed))

DECOR = ("게시판", "포스터", "요금표", "도면", "기록판", "계기판", "족자", "그림", "액자", "거울", "표지판", "안내판", "달력", "기압계", "시계", "부적", "노렌", "휘장", "깃발", "현수막", "발 ", "가리개 천", "벽걸이")
LAMP = ("등불", "등롱", "초롱", "랜턴", "조명", "등잔", "제등", "석등", "촛대", "램프", "전등")
BOXES = ("상자", "궤짝", "짐", "자루", "가마니", "보따리", "석탄", "장작", "목재", "나무더미")
ROUND = ("통", "드럼", "물동이", "양동이", "바가지", "항아리", "단지", "화로", "솥", "냄비", "주전자", "바구니", "우물", "말뚝", "독", "술병", "병", "주병", "찻잔", "그릇", "대야")
FLAT = ("방석", "쿠션", "이불", "깔개", "매트", "그물", "돗자리", "멍석", "카펫", "러그", "수건 더미")
SHELF = ("장농", "이불장", "사물함", "보관함", "공구함", "선반", "찬장", "책장", "서랍", "장롱", "진열", "신발장", "옷장", "궤", "함", "약장", "수납장", "캐비닛", "보관장")
TABLE = ("탁자", "테이블", "책상", "계산대", "평상", "작업대", "도마", "다이", "밥상", "찻상", "소반", "상")
SCREEN = ("병풍", "칸막이", "가림막", "가리개")
PLANT = ("풀", "해초", "이끼", "화분", "식물", "분재", "대나무", "꽃", "나무")
SEAT = ("의자", "걸상", "등받이", "벤치", "좌대", "목욕 의자")
RACK = ("수건", "옷걸이", "횃대", "건조대")
BELL = ("종", "징")
MACH = ("레버", "밸브", "파이프", "톱니", "기계", "저울", "게이지", "펌프", "보일러")

STONE = ("바위", "돌담", "돌계단", "돌둑", "기왓장", "발마사지돌")
SKIP = ("물고기", "수몰가옥")
CLOTH_HANG = ("차양", "천막", "장식수건", "커튼")

def kind(nm):
    if "등받이" not in nm and (nm.endswith("등") or any(w in nm for w in ("조명", "랜턴", "초롱", "가로등", "등대"))): return "lamp"
    if "창" in nm and "창구" not in nm: return "window"
    for k, ws in (("skip", SKIP), ("stone", STONE), ("clothhang", CLOTH_HANG), ("decor", DECOR), ("lamp", LAMP), ("screen", SCREEN), ("shelf", SHELF), ("boxes", BOXES), ("flat", FLAT),
                  ("seat", SEAT), ("rack", RACK), ("mach", MACH), ("round", ROUND), ("table", TABLE), ("plant", PLANT), ("bell", BELL)):
        if any(w in nm for w in ws): return k
    return "block"

def cabinet(B, x, y, z, w, d, h, m="cedar"):
    """장·조리대: 몸통 + 위판 + 사방 문짝 테두리 + 놋쇠 손잡이 (밋밋한 상자 대신)."""
    box = B["box"]
    box((x, y, z + h / 2 - .02), (w - .02, d - .02, h - .04), m, False)
    box((x, y, z + h - .02), (w + .03, d + .03, .04), "dark", False)            # 위판
    box((x, y, z + .03), (w - .01, d - .01, .06), "dark", False)                # 걸레받이
    nd = max(1, round(w / .5)), max(1, round(d / .5))
    for ax, L, n_ in ((0, w, nd[0]), (1, d, nd[1])):
        for side in (-1, 1):
            for i in range(n_):
                t = -L / 2 + (i + .5) * L / n_; pw = L / n_ - .05
                if ax == 0: cx, cy, sz = x + t, y + side * (d / 2 - .005), (pw, .012, h - .2)
                else: cx, cy, sz = x + side * (w / 2 - .005), y + t, (.012, pw, h - .2)
                for e in (-1, 1):   # 문짝 테두리(위·아래·좌·우 막대)
                    box((cx, cy, z + .1 + (h - .2) * (.5 + e * .5) - e * .015), (sz[0] if ax == 0 else .016, .016 if ax == 0 else sz[1], .03), "dark", False)
                    if ax == 0: box((cx + e * (pw / 2 - .015), cy, z + h / 2), (.03, .016, h - .2), "dark", False)
                    else: box((cx, cy + e * (pw / 2 - .015), z + h / 2), (.016, .03, h - .2), "dark", False)
                hx, hy = (cx + (pw / 2 - .08) * (1 if i % 2 else -1), cy + side * .01) if ax == 0 else (cx + side * .01, cy + (pw / 2 - .08) * (1 if i % 2 else -1))
                box((hx, hy, z + h * .6), (.025, .025, .09), "brass", False)

def make(B, nm, x, y, z, w, d, h, collide):
    """이름의 낱말로 모양을 고른다. z = 바닥."""
    box, cyl, LAMPS = B["box"], B["cyl"], B["LAMPS"]
    k = kind(nm); r = min(w, d) / 2
    if k == "skip": return
    if collide and k not in ("flat", "clothhang"): B["solid"]((x, y, z + h / 2), (w, d, h))   # 벽 창문·액자·벽등도 몸이 겹치지 않게 충돌
    if k == "stone":
        box((x, y, z + h / 2), (w, d, h), "stone", False); return
    if k == "window":
        m = "iron" if "살" in nm else "shoji"
        box((x, y, z + .8 + min(h, 2.0) / 2 if h < 2.4 else z + h / 2), (max(w, .03), max(d, .03), min(h, 2.0)), m, False); return
    if k == "clothhang":
        box((x, y, z + h - .03), (w, d, .05), "red" if "수건" not in nm else "paper", False); return
    if k == "lamp":
        if h > 1.0:
            box((x, y, z + h * .35), (.05, .05, h * .7), "dark", False); box((x, y, z + h * .82), (w * .8, d * .8, h * .3), "lantern", False)
        else: B["lathe"]((x, y, z), r, h, "lantern", "lantern")
        LAMPS.append([round(x, 2), round(z + h * .8, 2), round(-y, 2), .35]); return
    if k == "round":
        m = "ceramic" if any(w_ in nm for w_ in ("병", "항아리", "단지", "독", "그릇", "찻잔")) else "iron" if any(w_ in nm for w_ in ("드럼", "솥", "냄비", "주전자", "화로")) else "stone" if "우물" in nm else "cedar"
        prof = "jar" if m == "ceramic" and h > r * 1.5 else "bowl" if h < r * .8 else "pot" if m in ("iron", "ceramic") else "bucket" if "통" in nm and h < .6 else "barrel"
        B["lathe"]((x, y, z), r, h, m, prof)
        if prof == "barrel":
            for t in (.18, .82): B["lathe"]((x, y, z + h * t - .025), r * (1.01 if t else 1), .05, "iron", "bucket")
        return
    if k == "flat":
        box((x, y, z + max(h, .04) / 2), (w, d, max(h, .04)), "paper" if "수건" in nm else "cloth", False); return
    if k == "shelf":
        if not any(w_ in nm for w_ in ("선반", "찬장", "책장", "진열", "약장")) and h > .4 and min(w, d) > .25:
            cabinet(B, x, y, z, w, d, h, "dark" if ("궤" in nm or "서랍" in nm) else "cedar"); return
        box((x, y, z + h / 2), (w, d, h), "dark" if ("궤" in nm or "서랍" in nm) else "cedar", False)
        if any(w_ in nm for w_ in ("선반", "찬장", "책장", "진열", "약장")):
            n = max(2, int(h / .4)); m_ = max(1, int(max(w, d) / .25))
            for i in range(1, n):
                zz = z + h * i / n
                box((x, y, zz), (w * 1.01, d * 1.01, .03), "dark", False)
                for j in range(m_):
                    t = -.42 + .84 * j / max(1, m_ - 1)
                    xx, yy = (x + t * w, y) if w >= d else (x, y + t * d)
                    if (i + j) % 3: cyl((xx, yy, zz + .09), .05, .15, ("ceramic", "paper", "brass")[(i * 7 + j) % 3], 8, False)
        return
    if k == "table":
        box((x, y, z + h - .03), (w, d, .06), "dark" if "책상" in nm else "cedar", False)
        for sx in (-1, 1):
            for sy in (-1, 1): box((x + sx * (w / 2 - .06), y + sy * (d / 2 - .06), z + (h - .06) / 2), (.06, .06, h - .06), "dark", False)
        if h < .6:
            cyl((x - w * .2, y, z + h + .04), .06, .08, "ceramic", 8, False); cyl((x + w * .2, y, z + h + .01), .1, .02, "paper", 10, False)
        return
    if k == "screen":
        L = max(w, d); n = max(2, int(L / .5))
        for i in range(n):
            t = -L / 2 + (i + .5) * L / n; o = .03 if i % 2 else -.03
            bx, by, sz = (x + t, y + o, (L / n * .95, .03)) if w >= d else (x + o, y + t, (.03, L / n * .95))
            box((bx, by, z + h / 2), sz + (h,), "paper" if i % 2 else "shoji", False)
        return
    if k == "plant":
        B["lathe"]((x, y, z), r * .7, .3, "ceramic", "pot")
        for i in range(4):
            a = i * 2.1; rr = r * (.9 - i * .15)
            B["blob"]((x + math.cos(a) * r * .2, y + math.sin(a) * r * .2, z + .3 + (i + .7) * (h - .3) / 4.5), (rr * 2, rr * 2, (h - .3) / 2.5), "leaf", i + int(x * 10))
        return
    if k == "decor":
        m = "red" if any(w_ in nm for w_ in ("노렌", "휘장", "깃발", "현수막", "천")) else "brass" if any(w_ in nm for w_ in ("거울", "시계", "기압계")) else "paper"
        zc = z + 1.0 + h / 2 if h < 1.4 else z + h / 2
        box((x, y, zc), (max(w, .03) if w < d * 3 or w > .1 else w, max(d, .03), h), m, False)
        return
    if k == "seat":
        box((x, y, z + h * .9), (w, d, h * .2), "cedar", False)
        for sx in (-1, 1):
            for sy in (-1, 1): box((x + sx * (w / 2 - .04), y + sy * (d / 2 - .04), z + h * .4), (.05, .05, h * .8), "dark", False)
        return
    if k == "boxes":
        m = "coal" if "석탄" in nm else "cloth" if any(w_ in nm for w_ in ("자루", "가마니", "보따리")) else "cedar"
        box((x, y, z + h / 2), (w, d, h), m, False)
        if m == "cedar" and h > .3:   # 나무 궤짝: 테두리 각목 + 가로 널판 틈
            t = .045
            for sx in (-1, 1):
                for sy in (-1, 1): box((x + sx * (w / 2 - t / 2), y + sy * (d / 2 - t / 2), z + h / 2), (t + .004, t + .004, h + .004), "dark", False)
                for zz in (t / 2, h - t / 2):
                    box((x + sx * (w / 2 - t / 2), y, z + zz), (t + .004, d + .004, t + .004), "dark", False)
                    box((x, y + sx * (d / 2 - t / 2), z + zz), (w + .004, t + .004, t + .004), "dark", False)
            for k_ in range(1, 3): box((x, y, z + h * k_ / 3), (w + .006, d + .006, .012), "coal", False)
        return
    if k == "rack":
        box((x, y, z + h - .05), (w, max(d, .04), .04), "cedar", False)
        for sx in (-1, 1): box((x + sx * w / 2, y, z + h / 2), (.04, max(d, .3), h), "dark", False)
        box((x, y, z + h - .3), (w * .8, .03, .5), "paper", False); return
    if k == "bell":
        B["lathe"]((x, y, z), r, h, "brass", "bell"); return
    if k == "mach":
        box((x, y, z + h / 2), (w, d, h), "iron", False); return
    if h > .4 and min(w, d) > .25: cabinet(B, x, y, z, w, d, h); return
    box((x, y, z + h / 2), (w, d, h), "cedar", False)
