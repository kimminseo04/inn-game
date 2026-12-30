"""Poly Haven(CC0) 재질을 받아 우리 색으로 맞춘다. 결과: RawAssets/world/tex/<이름>_a.jpg(색), _n.jpg(법선 xy + 거칠기)
python3 textures.py <내려받기 보관 폴더>"""
import json, os, sys, urllib.request
import numpy as np
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
OUT = os.path.join(ROOT, "RawAssets/world/tex")
# 이름: (원본, 목표 색, 무늬 세기, 거칠기 평균, 크기, 세로결로 돌리기, 한 장이 덮는 길이 m)
SET = {
    "floor": ("wood_table_worn", "#4a3222", 1.25, .42, 2048, 1, 1.6),
    "timber": ("rough_wood", "#3a2a1f", .9, .74, 2048, 0, 1.3),
    "fine": ("lacquered_cherry_wood", "#3b2619", 1.2, .45, 2048, 1, 1.1),
    "lacquer": ("wood_table_001", "#5a2a20", .8, .42, 1024, 0, 1.0),
    "deck": ("rough_wood", "#4b443b", 1., .7, 2048, 0, 1.4),
    "board": ("rough_wood", "#5b4636", .9, .8, 2048, 0, 1.6),
    "trim": ("green_metal_rust", "#3d4c45", .9, .6, 1024, 0, 1.2),
    "plaster": ("grey_plaster_02", "#b9ad97", .55, .9, 2048, 0, 2.6),
    "oldplaster": ("worn_plaster_wall", "#8f887a", .8, .92, 2048, 0, 2.8),
    "paper": ("plastered_wall", "#e2d8c2", .9, .92, 1024, 0, .7),
    "carpet": ("quatrefoil_jacquard_fabric", "#5a2723", .9, .93, 1024, 0, .4),
    "cloth": ("denim_fabric_05", "#8a8272", .8, .95, 1024, 0, .5),
    "stone": ("rock_surface", "#5a5752", 1., .82, 2048, 0, 1.6),
    "stonewall": ("japanese_stone_wall", "#5d5a54", 1., .85, 2048, 0, 2.2),
    "moss": ("mossy_rock", "#4f5148", .8, .9, 2048, 0, 1.6),
    "tile": ("granite_tile", "#363b3f", .8, .62, 1024, 0, 1.2),
    "brass": ("rust_coarse_01", "#8c7447", .8, .36, 1024, 0, .9),
    "iron": ("rust_coarse_01", "#2c2a28", .9, .55, 1024, 0, .8),
    "bronze": ("green_metal_rust", "#4c5648", .8, .5, 1024, 0, 1.0),
    "bamboo": ("bamboo_veneer", "#8a7a4c", 1.2, .5, 1024, 0, .5),
}


def grab(url): return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "asset-fetch/1.0"}), timeout=90).read()


def source(name, size, cache):
    os.makedirs(cache, exist_ok=True)
    res = {1024: "1k", 2048: "2k"}[size]
    files, got = None, {}
    for key, tag in (("Diffuse", "diff"), ("Rough", "rough"), ("nor_gl", "nor")):
        p = os.path.join(cache, "%s_%s_%s.jpg" % (name, res, tag))
        if not os.path.exists(p):
            files = files or json.loads(grab("https://api.polyhaven.com/files/" + name))
            open(p, "wb").write(grab(files[key][res]["jpg"]["url"]))
        got[tag] = np.asarray(Image.open(p).convert("RGB")).astype(np.float32) / 255
    return got


lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)


def make(name, cache):
    src, color, k, rough, size, turn, _ = SET[name]
    t = source(src, size, cache)
    a = lin(t["diff"]); want = lin(np.array([int(color[i:i + 2], 16) for i in (1, 3, 5)]) / 255)
    m = a.mean((0, 1)); lum = lambda c: c @ np.array([.2126, .7152, .0722], np.float32)
    # 밝기 무늬는 그대로 두고, 색 차이는 절반만 남겨 채도를 낮춘다
    v = (lum(a) / lum(m))[..., None]
    hue = (a / np.maximum(lum(a), 1e-3)[..., None]) / (m / lum(m))
    c = np.clip(want * np.maximum(v, 1e-3) ** k * (1 + .5 * (hue - 1)), 0, .92)
    r = t["rough"][..., 0]; r = np.clip(rough + (r - r.mean()) * .9, .06, 1)
    n = t["nor"].copy()
    if turn:   # 결이 가로인 원본을 세로로
        c = np.rot90(c); r = np.rot90(r); n = np.rot90(n)
        n = np.stack([1 - n[..., 1], n[..., 0], n[..., 2]], -1)
    os.makedirs(OUT, exist_ok=True)
    save = lambda im, tag: Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(OUT, name + tag), quality=90, subsampling=0)
    save(srgb(c), "_a.jpg"); save(np.stack([n[..., 0], n[..., 1], r], -1), "_n.jpg")


if __name__ == "__main__":
    for k in (sys.argv[2:] or SET): make(k, sys.argv[1])
    F = list(SET); W = 220
    S = Image.new("RGB", (W * 7, W * ((len(F) + 6) // 7)))
    for i, k in enumerate(F): S.paste(Image.open(os.path.join(OUT, k + "_a.jpg")).resize((W - 4, W - 4)), (i % 7 * W, i // 7 * W))
    S.save("/tmp/world/tex.png")
