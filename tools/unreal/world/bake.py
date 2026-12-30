"""빛 굽기: 그림자 지도(색을 뺀 빛의 양), 둘레 그림(반사용), 인물용 빛 표본을 만들고 GLB로 내보낸다."""
import json, math, os, struct, time
import numpy as np
import bpy
import xatlas
from PIL import Image
import look

GAMMA = 2.2


def atlas(data, size, pad=2):
    """조각마다 밀도를 달리해 겹치지 않게 펼친다. 꼭짓점이 늘어난 자료를 돌려준다"""
    P, F, D = data["P"], data["F"], data["D"]
    at = xatlas.Atlas(); groups = []
    # 이어진 조각별로 나눈다
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = len(P); e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]]])
    _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), directed=False)
    fl = lab[F[:, 0]]; order = np.argsort(fl, kind="stable"); cut = np.flatnonzero(np.diff(fl[order])) + 1
    for g in np.split(order, cut):
        ids, inv = np.unique(F[g], return_inverse=True)
        at.add_mesh((P[ids] * D[g[0]] ** .5).astype(np.float32), inv.reshape(-1, 3).astype(np.uint32), data["N"][ids].astype(np.float32)); groups.append((g, ids))
    co = xatlas.ChartOptions(); co.max_iterations = 1; co.max_cost = 3.0
    po = xatlas.PackOptions(); po.resolution = size; po.padding = pad; po.bilinear = True; po.create_image = False; po.bruteForce = False; po.max_chart_size = size // 2
    t = time.time(); at.generate(co, po)
    # 정한 크기에 꼭 들어가는 가장 높은 밀도를 찾는다
    area = sum(np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1) / 2 * D)
    lo, hi = 1., size / area ** .5 * 1.2
    for i in range(9):
        po.texels_per_unit = (lo + hi) / 2 if i < 8 else lo; at.generate(co, po)
        if at.atlas_count == 1 and max(at.width, at.height) <= size: lo = po.texels_per_unit
        else: hi = po.texels_per_unit
    print("펼치기", len(groups), "조각", at.width, at.height, "장", at.atlas_count, "밀도 %.1f/m" % at.texels_per_unit, "%.0f초" % (time.time() - t))
    V, L, FF, M, c = [], [], [], [], 0
    W, H = at.width, at.height; S = size
    for i, (g, ids) in enumerate(groups):
        vm, ix, uv = at[i]
        V.append(ids[vm]); L.append(uv * [W / S, H / S]); FF.append(ix.astype(int) + c); M.append(data["M"][g]); c += len(vm)
    V = np.concatenate(V)
    return dict(P=P[V], N=data["N"][V], U=data["U"][V], T=data["T"][V], G=data["G"][V], F=np.concatenate(FF), M=np.concatenate(M), L=np.concatenate(L), mats=data["mats"])


def denoise(rgb):
    """Blender에 든 OIDN으로 잡티를 없앤다"""
    h, w = rgb.shape[:2]
    s = bpy.data.scenes.new("dn"); im = bpy.data.images.new("dnin", w, h, float_buffer=True, alpha=False); im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(np.dstack([rgb, np.ones((h, w))]).astype(np.float32).ravel()); im.update()
    t = bpy.data.node_groups.new("dn", "CompositorNodeTree"); s.compositing_node_group = t
    t.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    a = t.nodes.new("CompositorNodeImage"); a.image = im; b = t.nodes.new("CompositorNodeDenoise"); o = t.nodes.new("NodeGroupOutput")
    t.links.new(a.outputs[0], b.inputs[0]); t.links.new(b.outputs[0], o.inputs[0])
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.render.image_settings.file_format = "OPEN_EXR"; s.render.image_settings.color_depth = "32"; s.view_settings.view_transform = "Raw"
    p = "/tmp/_dn%d.exr" % os.getpid(); s.render.filepath = p; s.camera = bpy.data.objects.new("dc", bpy.data.cameras.new("dc")); s.collection.objects.link(s.camera)
    s.render.use_compositing = True; bpy.ops.render.render(write_still=True, scene=s.name)
    r = bpy.data.images.load(p, check_existing=False); r.colorspace_settings.name = "Non-Color"; out = np.zeros(w * h * 4, np.float32); r.pixels.foreach_get(out)
    out = out.reshape(h, w, 4)[..., :3].copy(); bpy.data.images.remove(r); bpy.data.images.remove(im); bpy.data.scenes.remove(s)
    return out


def bake(ob, L, F, size, spp, image="lm"):
    """ob의 재질마다 구울 그림을 달고 빛의 양만 굽는다"""
    me = ob.data
    if "LM" not in me.uv_layers:
        me.uv_layers.new(name="LM").data.foreach_set("uv", L[F.ravel()].ravel().astype(np.float32))
    me.uv_layers.active = me.uv_layers["LM"]
    im = bpy.data.images.new(image, size, size, float_buffer=True, alpha=True); im.colorspace_settings.name = "Non-Color"
    for m in me.materials:
        t = m.node_tree
        n = t.nodes.new("ShaderNodeTexImage"); n.image = im; t.nodes.active = n
        for q in t.nodes:
            if q.type == "BSDF_PRINCIPLED":
                for s in ("Metallic", "Normal"):
                    for l in list(q.inputs[s].links): t.links.remove(l)
                q.inputs["Metallic"].default_value = 0
    s = bpy.context.scene; s.cycles.samples = spp; s.cycles.use_denoising = False; s.cycles.max_bounces = 6; s.cycles.sample_clamp_indirect = 6
    for o in bpy.context.scene.objects: o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    t = time.time(); bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=0, use_clear=True)
    px = np.zeros(size * size * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(size, size, 4)
    print("굽기 %d %d번 %.0f초" % (size, spp, time.time() - t))
    return px[..., :3].copy(), px[..., 3] > .5


def fill(rgb, ok, rounds=24):
    """빈 자리를 이웃 색으로 채워 경계가 새지 않게 한다"""
    rgb = rgb * ok[..., None]
    for _ in range(rounds):
        w = np.zeros(ok.shape, np.float32); a = np.zeros_like(rgb)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): w += np.roll(ok, (dy, dx), (0, 1)); a += np.roll(rgb, (dy, dx), (0, 1))
        new = (~ok) & (w > 0); rgb[new] = a[new] / w[new][:, None]; ok = ok | new
    m = rgb[ok].mean(0); rgb[~ok] = m
    return rgb


def encode(rgb, path, scale, q=90):
    v = np.clip(rgb / scale, 0, 1) ** (1 / GAMMA) * 255
    Image.fromarray(np.clip(v + .5, 0, 255).astype(np.uint8)[::-1]).save(path, quality=q, subsampling=0)


def glb(path, d, normal=True):
    """꼭짓점: 자리, 법선, UV0 질감, UV1 그림자 지도, UV2 (밝기/2, 빛/4)"""
    buf = b""; views, acc, prims = [], [], []
    def put(a, comp, kind, target, mm=False):
        nonlocal buf
        a = np.ascontiguousarray(a); buf += b"\0" * (-len(buf) % 4); views.append(dict(buffer=0, byteOffset=len(buf), byteLength=a.nbytes, target=target)); buf += a.tobytes()
        e = dict(bufferView=len(views) - 1, componentType=comp, count=len(a), type=kind)
        if mm: e.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        acc.append(e); return len(acc) - 1
    f32 = np.float32; mats = []
    for i, m in enumerate(d["mats"]):
        f = d["F"][d["M"] == i]
        if not len(f): continue
        ids, inv = np.unique(f, return_inverse=True); flip = lambda uv: np.stack([uv[:, 0], 1 - uv[:, 1]], -1)
        at = dict(POSITION=put(d["P"][ids].astype(f32), 5126, "VEC3", 34962, True), NORMAL=put(d["N"][ids].astype(f32), 5126, "VEC3", 34962),
                  TEXCOORD_0=put(flip(d["U"][ids]).astype(f32), 5126, "VEC2", 34962), TEXCOORD_1=put(flip(d["L"][ids]).astype(f32), 5126, "VEC2", 34962),
                  TEXCOORD_2=put(np.stack([d["T"][ids] / 2, d["G"][ids] / 4], -1).astype(f32), 5126, "VEC2", 34962))
        prims.append(dict(attributes=at, indices=put(inv.reshape(-1).astype(np.uint32), 5125, "SCALAR", 34963), material=len(mats))); mats.append(dict(name=m))
    name = os.path.basename(path)[:-4]
    j = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name=name)], meshes=[dict(name=name, primitives=prims)], materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(buf))])
    js = json.dumps(j).encode(); js += b" " * (-len(js) % 4); buf += b"\0" * (-len(buf) % 4)
    open(path, "wb").write(struct.pack("<4sIIII", b"glTF", 2, 28 + len(js) + len(buf), len(js), 0x4E4F534A) + js + struct.pack("<II", len(buf), 0x004E4942) + buf)
    print(os.path.basename(path), "%.1fMB" % (os.path.getsize(path) / 1e6), len(mats), "재질")


def panorama(path, scale, width=1024, spp=96, at=(0, 1.7, 0)):
    s = bpy.context.scene; c = bpy.data.cameras.new("pano"); c.type = "PANO"; c.panorama_type = "EQUIRECTANGULAR"; c.clip_start = .05
    o = bpy.data.objects.new("pano", c); bpy.context.collection.objects.link(o); o.location = (at[0], -at[2], at[1]); o.rotation_euler = (math.pi / 2, 0, 0); s.camera = o
    s.render.resolution_x, s.render.resolution_y = width, width // 2; s.cycles.samples = spp; s.cycles.use_denoising = True
    s.render.image_settings.file_format = "OPEN_EXR"; s.render.image_settings.color_depth = "32"; s.view_settings.view_transform = "Raw"; s.view_settings.exposure = 0; s.view_settings.look = "None"
    p = "/tmp/_pano%d.exr" % os.getpid(); s.render.filepath = p; bpy.ops.render.render(write_still=True)
    r = bpy.data.images.load(p, check_existing=False); r.colorspace_settings.name = "Non-Color"; a = np.zeros(width * width * 2, np.float32); r.pixels.foreach_get(a); a = a.reshape(width // 2, width, 4)[..., :3]
    encode(a, path, scale, 92); bpy.data.objects.remove(o); return a


def probes(spp, xs, ys, zs):
    """인물이 받을 빛: 격자마다 여섯 방향 (±x, ±y, ±z)"""
    pts = [(x, y, z) for z in zs for y in ys for x in xs]; e = .03
    P, F, L = [], [], []; n = len(pts) * 6; cols = math.ceil(math.sqrt(n)); size = cols * 4
    for i, p in enumerate(pts):
        for f in range(6):
            a, s = f // 2, 1 - 2 * (f % 2); q = np.zeros((4, 3)); u, v = [k for k in range(3) if k != a]
            for t, (du, dv) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))): q[t, a] = s * e; q[t, u] = du * e * .5; q[t, v] = dv * e * .5
            if np.cross(q[1] - q[0], q[2] - q[0])[a] * s < 0: q = q[::-1]
            b = len(P); P += list(q + p); F += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
            c, r = (i * 6 + f) % cols, (i * 6 + f) // cols; L += [((c + g) / cols, (r + h) / cols) for g, h in ((0, 0), (1, 0), (1, 1), (0, 1))]
    P, F, L = np.array(P), np.array(F), np.array(L)
    me = bpy.data.meshes.new("probe"); me.from_pydata(np.stack([P[:, 0], -P[:, 2], P[:, 1]], -1).tolist(), [], F.tolist()); me.update()
    m = bpy.data.materials.new("probe"); m.use_nodes = True; me.materials.append(m)
    ob = bpy.data.objects.new("probe", me); bpy.context.collection.objects.link(ob)
    for k in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_shadow", "visible_transmission"): setattr(ob, k, False)
    px, _ = bake(ob, L, F, size, spp, "probe"); bpy.data.objects.remove(ob)
    c = px.reshape(cols, 4, cols, 4, 3)[:, 1:3, :, 1:3].mean((1, 3)).reshape(-1, 3)[:n]
    return c.reshape(len(zs), len(ys), len(xs), 6, 3)


def run(name, work, S, size=4096, spp=64):
    s, k, info, (solid, sd), (light, ld), (door, dd) = S
    from build_world import to_mesh, ROOT
    base = name.split("_")[0]; out = os.path.join(ROOT, "RawAssets/world"); os.makedirs(out, exist_ok=True)
    keep = os.path.join(work, "atlas_%s_%d.npz" % (base, size))
    stamp = float(sd["P"].sum() + sd["U"].sum())
    if os.path.exists(keep) and abs(float(np.load(keep, allow_pickle=True)["stamp"]) - stamp) < 1e-3: z = np.load(keep, allow_pickle=True); d = {q: z[q] for q in z.files}; d["mats"] = list(d["mats"])
    else: d = atlas(sd, size); np.savez(keep, stamp=stamp, **{q: (np.array(v) if q == "mats" else v) for q, v in d.items()})
    if door: door.hide_render = True
    # 펼친 꼭짓점으로 다시 만든다
    bpy.data.objects.remove(solid)
    ob = rebuild("solid", d)
    for o in s.objects:
        if o.type == "LIGHT": o.visible_camera = False
    lm, ok = bake(ob, d["L"], d["F"], size, spp)
    lm = fill(lm, ok); lm = denoise(lm)
    scale = float(np.percentile(lm[ok], 99.7)) * 1.15
    encode(lm, os.path.join(out, name + "_light.jpg"), scale)
    meta = dict(light=scale, gamma=GAMMA)
    if door:
        for o in (door,): o.hide_render = False
        e = atlas(dd, 1024); bpy.data.objects.remove(door); o2 = rebuild("door", e)
        a, ok2 = bake(o2, e["L"], e["F"], 1024, spp * 2); encode(denoise(fill(a, ok2)), os.path.join(out, info["part"][0] + "_light.jpg"), scale)
        e["P"] = e["P"] - np.array(info["part"][2]); glb(os.path.join(out, info["part"][0] + ".glb"), e); o2.hide_render = True
    inside = base == "inn"
    xs = np.arange(-8, 8.1, 1.6) if inside else np.arange(-8, 8.1, 2); zs = np.arange(-8.5, 8.6, 1.7) if inside else np.arange(-9, 9.1, 2.25); ys = np.array([.35, 1.0, 1.65, 2.3])
    pr = probes(spp * 4, xs, ys, zs)
    meta.update(xs=xs.tolist(), ys=ys.tolist(), zs=zs.tolist(), probes=np.round(pr, 4).ravel().tolist())
    json.dump(meta, open(os.path.join(work, name + "_meta.json"), "w"))
    if not name.endswith("night"):
        glb(os.path.join(out, base + ".glb"), join(d, ld))
    print("끝", name)


def around(name, work, S):
    """둘레 그림(반사)과 하늘. 재질의 금속성이 살아 있어야 해서 굽기와 따로 돌린다"""
    from build_world import ROOT, hdri
    out = os.path.join(ROOT, "RawAssets/world"); info = S[2]; p = os.path.join(work, name + "_meta.json"); meta = json.load(open(p))
    if S[5][0]: S[5][0].hide_render = info["part"][0] == "door"
    meta["around"] = 4.0 if info["night"] else 6.0
    panorama(os.path.join(out, name + "_around.jpg"), meta["around"])
    if "hdri" in info:
        q = os.path.join(out, ("sky_night" if info["night"] else "sky_day") + ".jpg"); meta["sky"] = 2.0
        im = bpy.data.images.load(hdri(info["hdri"])); w, h = im.size; a = np.zeros(w * h * 4, np.float32); im.pixels.foreach_get(a)
        a = a.reshape(h, w, 4)[..., :3] * np.array(info["skytint"]) * info["hdrik"]; encode(a, q, meta["sky"], 92)
    json.dump(meta, open(p, "w")); print("둘레", name)


def rebuild(name, d):
    from build_world import zup, material
    me = bpy.data.meshes.new(name); P, F = d["P"], d["F"]; me.vertices.add(len(P)); me.vertices.foreach_set("co", zup(P).ravel().astype(np.float32))
    me.loops.add(len(F) * 3); me.loops.foreach_set("vertex_index", F.ravel().astype(np.int32)); me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", (np.arange(len(F)) * 3).astype(np.int32)); me.polygons.foreach_set("material_index", d["M"].astype(np.int32)); me.update()
    me.uv_layers.new(name="UV").data.foreach_set("uv", d["U"][F.ravel()].ravel().astype(np.float32))
    ca = me.color_attributes.new("Tint", "FLOAT_COLOR", "POINT"); T, G = d["T"], d["G"]
    ca.data.foreach_set("color", np.stack([T / 2, G / 4, T * 0, T * 0 + 1], -1).ravel().astype(np.float32))
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.normals_split_custom_set(zup(d["N"])[F.ravel()].astype(np.float32))
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for m in d["mats"]: me.materials.append(bpy.data.materials.get(m) or material(m))
    return ob


def join(a, b):
    """빛나는 조각은 그림자 지도 없이 붙인다"""
    n = len(a["P"]); r = {q: np.concatenate([a[q], b[q]]) for q in "PNUTG"}
    r["L"] = np.concatenate([a["L"], np.zeros((len(b["P"]), 2))]); r["F"] = np.concatenate([a["F"], b["F"] + n]); r["M"] = np.concatenate([a["M"], b["M"] + len(a["mats"])]); r["mats"] = list(a["mats"]) + list(b["mats"])
    return r
