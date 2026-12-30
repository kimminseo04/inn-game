"""재질표. 질감은 textures.py의 것을 쓰고, 없는 것은 단색이다."""
# 이름: (질감, 곱하는 색(선형), 거칠기 배율, 금속, 비침 세기)
from textures import SET, lin
import numpy as np
h = lambda c: tuple(float(v) for v in lin(np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)]) / 255))
MATS = {k: (k, (1, 1, 1), 1.0, 0.0) for k in SET}
MATS["brass"] = ("brass", (1.25, 1.2, 1.1), 1.0, 1.0)
MATS["iron"] = ("iron", (1.6, 1.6, 1.6), 1.0, .85)
MATS["bronze"] = ("bronze", (1.1, 1.1, 1.0), 1.0, .7)
MATS.update({
    "carpet": ("carpet", (.9, 1.25, 1.2), 1, 0), "lacquer": ("lacquer", (.85, 1.1, 1.05), 1, 0),
    "trimcloth": ("cloth", (.17, .25, .22), 1, 0), "goldcloth": ("cloth", (1.35, .95, .38), 1, 0),
    "wax": (None, h("#5a2a20"), .38, 0), "ink": (None, h("#17140f"), .6, 0), "tea": (None, h("#2a1206"), .06, 0),
    "petal": ("cloth", (1.1, .3, .26), 1, 0), "celadon": (None, h("#5c7468"), .16, 0), "porcelain": (None, h("#cfc8b8"), .2, 0),
    "glaze": (None, h("#26323a"), .2, 0), "lamp": ("paper", (1, 1, 1), 1, 0), "ember": (None, h("#3a1206"), .9, 0),
    "houselit": ("paper", (1, 1, 1), 1, 0), "moon": ("plaster", (1, 1, 1), 1, 0), "red": ("lacquer", (.95, 1.0, .95), 1.3, 0), "awning": ("cloth", (.34, .135, .11), 1, 0),
})
# 스스로 내는 빛의 색 (선형, 세기 1일 때)
GLOW = {"lamp": (3.3, 1.42, .42), "paper": (1.0, .93, .78), "ember": (5, 1.1, .12), "houselit": (2.2, 1.0, .34), "moon": (3.2, 3.0, 2.5)}
# 장소와 때에 따른 세기
TIME = {
    "inn_day": {"paper": (1.5, 1.5, 1.5)}, "inn_night": {"paper": (.018, .03, .058), "lamp": (.6, .6, .6)},
    "p3_day": {"lamp": (.3, .4, .7), "houselit": (.03, .03, .04), "moon": (.12, .13, .15)},
}


def glow(scene, mat):
    k = TIME.get(scene, {}).get(mat, (1, 1, 1)); return tuple(a * b for a, b in zip(GLOW[mat], k))


# 화면 분위기: 노출, 안개 색(선형), 안개 최대, 안개 짙기(1/m)
MOOD = {
    "inn_day": (1.95, (.10, .085, .066), .5, .012), "inn_night": (2.75, (.010, .012, .016), .5, .014),
    "p1": (2.05, (.010, .016, .024), .9, .022), "p2": (2.25, (.014, .016, .021), .9, .020), "p3_day": (1.35, (.40, .45, .49), .92, .021),
    "p3_night": (2.05, (.008, .017, .022), .9, .024), "p4": (2.0, (.012, .014, .019), .92, .026), "p5": (2.05, (.008, .017, .019), .92, .025),
}
# 스스로 빛나는 것이 화면에 보이는 밝기. 굽는 데 쓴 값보다 눌러 하얗게 날아가지 않게 한다
SHOWN = {"paper": .55, "lamp": .62, "houselit": .7}
# 그 장소에서만 재질 색에 곱하는 값. 밤에는 창호지가 등불을 되비쳐 낮처럼 희어지지 않게 한다
PAINT = {"inn_night": {"paper": (.36, .42, .52)}}
