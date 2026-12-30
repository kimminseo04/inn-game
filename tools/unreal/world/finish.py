"""굽기가 끝난 뒤: 모델 질감을 같은 꼴로 묶고, 재질표와 빛 표본을 world.json 하나로 모은다.
python3 finish.py <작업 폴더>"""
import glob, json, os, pickle, sys
import numpy as np
from PIL import Image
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
places = {}
for s in ("inn_day", "inn_night", "p1", "p2", "p3_day", "p3_night", "p4", "p5"):
    p = os.path.join(work, s + "_meta.json")
    if not os.path.exists(p): print("없음", s); continue
    q = json.load(open(p)); q["glow"] = {m: [round(v * 1.6 * look.SHOWN.get(m, 1), 4) for v in look.glow(s, m)] for m in look.GLOW}; q["mood"] = look.MOOD[s]
    pr = np.array(q["probes"]).reshape(-1, 6, 3); q["mean"] = round(float(np.median(pr.mean(1) @ [.3, .6, .1])), 4)
    places[s] = q; print(s, "빛 %.2f 평균 %.3f" % (q["light"], q["mean"]))
json.dump(dict(materials=table, places=places), open(os.path.join(W, "world.json"), "w"), separators=(",", ":"))
for f in os.listdir(OUT) if '--clean' in sys.argv else []:
    if f.rsplit("_", 1)[0] not in {t["tex"] for t in table.values()}: os.remove(os.path.join(OUT, f)); print("안 씀", f)
