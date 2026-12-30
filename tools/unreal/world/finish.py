"""굽기가 끝난 뒤: 모델 질감을 같은 꼴로 묶고, 재질표와 빛 표본을 world.json 하나로 모은다.
python3 finish.py <작업 폴더>"""
import glob, json, math, os, pickle, shutil, sys
import numpy as np
from PIL import Image, ImageFilter
import look, kit
from textures import OUT, ROOT, lin
work = sys.argv[1]; W = os.path.join(ROOT, "RawAssets/world"); used = {}
for p in glob.glob(os.path.join(kit.CACHE, "models/*.pkl")): used.update(pickle.load(open(p, "rb"))[2])
need = set()
for g in glob.glob(os.path.join(W, "*.glb")):
    b = open(g, "rb").read(int.from_bytes(open(g, "rb").read(16)[12:16], "little") + 20)[20:]; need |= {m["name"] for m in json.loads(b)["materials"]}
table = {}
Image.new('RGB', (8, 8), (255, 255, 255)).save(os.path.join(OUT, 'plain_a.jpg'), quality=100); Image.new('RGB', (8, 8), (128, 128, 255)).save(os.path.join(OUT, 'plain_n.jpg'), quality=100, subsampling=0)
for m in sorted(need):
    if m in look.MATS:
        t, c, r, k = look.MATS[m]; table[m] = dict(tex=t or "plain", color=c, rough=r, metal=k, glow=look.GLOW.get(m))
    else:
        u = used[m]; pic = lambda k, d: np.asarray(Image.open(u[k]).convert("RGB")) if k in u else np.full((8, 8, 3), d, np.uint8)
        a, n, r = pic("a", 128), pic("n", 128), pic("r", 160); size = (1024, 1024)
        arm = "arm" in os.path.basename(u.get("r", "")).lower(); f = lambda x: np.asarray(Image.fromarray(x).resize(size, Image.LANCZOS))
        n, r = f(n), f(r)
        Image.fromarray(a).resize(size, Image.LANCZOS).save(os.path.join(OUT, m + "_a.jpg"), quality=88)
        Image.fromarray(np.stack([n[..., 0], n[..., 1], r[..., 1]], -1)).save(os.path.join(OUT, m + "_n.jpg"), quality=88, subsampling=0)
        table[m] = dict(tex=m, color=(1, 1, 1), rough=1, metal=round(float(r[..., 2].mean() / 255), 2) if arm else 0, glow=None)
def calm(path, spots):
    """하늘 사진에 찍힌 달과 밝은 별을 지운다. 달은 맵의 큰 달 하나만 둔다. 둘레로 퍼진 빛만 빼므로 산은 그대로다"""
    im = Image.open(path).convert("RGB"); a = np.asarray(im).astype(np.float32); b = np.asarray(im.filter(ImageFilter.GaussianBlur(3))).astype(np.float32)
    for x, y, R, core in spots:
        w = (slice(y - R, y + R), slice(x - R, x + R)); yy, xx = np.mgrid[w]; r = np.hypot(yy - y, xx - x); up = yy < y + 10; n = np.arange(0, R + 1, 4)
        ray = np.array([b[w][up & (r >= q) & (r < q + 4)].mean(0) for q in n[:-1]]); ray = np.stack([np.convolve(np.pad(ray[:, c], 9, mode='edge'), np.hanning(21)[1:-1] / 10, 'valid') for c in range(3)], -1); far = ray[-4:].mean(0); more = np.maximum(ray - far, 0)
        halo = np.stack([np.interp(r, n[:-1] + 2, more[:, c]) for c in range(3)], -1); air = np.clip((b[w].sum(-1) - (far + halo).sum(-1) * .55) / ((far + halo).sum(-1) * .25), 0, 1)[..., None]
        new = a[w] - halo * air + np.random.default_rng(2).normal(0, .8, halo.shape) * (halo > .3); k = np.clip((core - r) / 12 + .5, 0, 1)[..., None]
        a[w] = np.maximum(new * (1 - k) + (far + np.random.default_rng(1).normal(0, 1.5, new.shape)) * k, 0)
    Image.fromarray(np.clip(a + .5, 0, 255).astype(np.uint8)).save(path, quality=93, subsampling=0)


sky = os.path.join(W, "sky_night.jpg")
if os.path.exists(sky) and np.asarray(Image.open(sky).convert("RGB"))[676:686, 2454:2464].mean() > 150: calm(sky, ((2459, 681, 460, 60), (3076, 947, 50, 16)))
# 등불 바로 옆은 붉은 값이 먼저 255에 닿아 푸르스름해진다. 그런 자리는 등불 색을 지키게 나머지를 낮춘다
for p in glob.glob(os.path.join(W, "*_light.jpg")):
    done = os.path.join(work, os.path.basename(p) + ".done")   # 한 파일에 한 번만
    if "day" in p or "door" in p or (os.path.exists(done) and os.path.getmtime(done) >= os.path.getmtime(p)): continue
    a = np.asarray(Image.open(p).convert("RGB")).copy(); hot = np.clip((a[..., 0].astype(np.float32) - 238) / 14, 0, 1); top = np.array([255, 203, 146], np.float32)
    if (a[..., 1][hot >= 1] > 212).sum() > 50:
        new = np.minimum(a, top); a = np.clip(a * (1 - hot[..., None]) + new * hot[..., None] + .5, 0, 255).astype(np.uint8); Image.fromarray(a).save(p, quality=92, subsampling=0); print("등불 옆 색 고침", os.path.basename(p))
    open(done, "w").close()
# 큰 종 바로 아래에서 찍은 둘레 그림은 종이 반을 가려 물이 푸르게 비친다. 풍경이 같은 첫 장소의 것을 쓴다
if os.path.exists(os.path.join(W, "p1_around.jpg")): shutil.copyfile(os.path.join(W, "p1_around.jpg"), os.path.join(W, "p4_around.jpg"))
places = {}
for s in ("inn_day", "inn_night", "p1", "p2", "p3_day", "p3_night", "p4", "p5"):
    p = os.path.join(work, s + "_meta.json")
    if not os.path.exists(p): print("없음", s); continue
    q = json.load(open(p)); q["glow"] = {m: [round(v * 1.6 * look.SHOWN.get(m, 1), 4) for v in look.glow(s, m)] for m in look.GLOW}; q["mood"] = look.MOOD[s]; q["paint"] = look.PAINT.get(s, {}); q.setdefault("sky", 1.6 if s.endswith("day") else .8)
    pr = np.array(q["probes"]).reshape(-1, 6, 3); q["mean"] = round(float(np.median(pr.mean(1) @ [.3, .6, .1])), 4)
    places[s] = q; print(s, "빛 %.2f 평균 %.3f" % (q["light"], q["mean"]))
json.dump(dict(materials=table, places=places), open(os.path.join(W, "world.json"), "w"), separators=(",", ":"))
for f in os.listdir(OUT) if '--clean' in sys.argv else []:
    if f.rsplit("_", 1)[0] not in {t["tex"] for t in table.values()}: os.remove(os.path.join(OUT, f)); print("안 씀", f)
