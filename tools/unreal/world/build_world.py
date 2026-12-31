"""배경 한 장소를 짓고, 그려 보거나(--shot) 빛을 구워 내보낸다(--bake).
python3 build_world.py <장소> <작업 폴더> --shot x y z yaw pitch [너비] | --bake [크기] [표본]"""
import json, math, os, sys
import numpy as np
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, look
from kit import Kit, USED
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
TEX = os.path.join(ROOT, "RawAssets/world/tex")
EXPOSE = float(os.environ.get("EXPOSE", .9))
UNBAKED = {"lamp", "ember", "houselit", "moon"}     # 스스로 빛나는 것은 빛을 굽지 않는다


def place(name):
    k = Kit(); lamps = []
    night = not name.endswith("day")
    if name.startswith("inn"):
        import inn
        info = inn.build(k, night, lamps)
        if name == "inn_day": extra = Kit(); inn.door(extra, night); info["part"] = ("door", extra, (0, 0, 0))
    else:
        import outside
        info = outside.build(k, name, night, lamps)
    info.update(night=night, lamps=lamps)
    return k, info


def material(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    t = m.node_tree; N, L = t.nodes, t.links; N.clear()
    out = N.new("ShaderNodeOutputMaterial"); b = N.new("ShaderNodeBsdfPrincipled"); L.new(b.outputs[0], out.inputs[0])
    uv = N.new("ShaderNodeUVMap"); uv.uv_map = "UV"
    tint = N.new("ShaderNodeVertexColor"); tint.layer_name = "Tint"; sep = N.new("ShaderNodeSeparateColor"); L.new(tint.outputs[0], sep.inputs[0])
    def tex(path, color):
        n = N.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(path, check_existing=True); n.image.colorspace_settings.name = "sRGB" if color else "Non-Color"; L.new(uv.outputs[0], n.inputs[0]); return n
    def mul(a, v):
        n = N.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = "MULTIPLY"; n.inputs[0].default_value = 1
        L.new(a, n.inputs[6]); L.new(v, n.inputs[7]) if not isinstance(v, tuple) else setattr(n.inputs[7], "default_value", (*v, 1)); return n.outputs[2]
    gray = N.new("ShaderNodeCombineColor")
    for i in range(3): L.new(sep.outputs[0], gray.inputs[i])
    double = mul(gray.outputs[0], (2., 2., 2.))    # 밝기는 절반으로 줄여 담았다
    rough = None
    if name in look.MATS:
        base, color, r, metal = look.MATS[name]
        if base:
            a = tex(os.path.join(TEX, base + "_a.jpg"), True).outputs[0]; col = mul(mul(a, color), double)
            n = tex(os.path.join(TEX, base + "_n.jpg"), False)
            s = N.new("ShaderNodeSeparateColor"); L.new(n.outputs[0], s.inputs[0]); c = N.new("ShaderNodeCombineColor"); c.inputs[2].default_value = 1
            L.new(s.outputs[0], c.inputs[0]); L.new(s.outputs[1], c.inputs[1])
            nm = N.new("ShaderNodeNormalMap"); nm.uv_map = "UV"; nm.inputs[0].default_value = .8; L.new(c.outputs[0], nm.inputs[1]); L.new(nm.outputs[0], b.inputs["Normal"])
            rough = s.outputs[2]
        else: col = mul(double, color); b.inputs["Roughness"].default_value = r
        b.inputs["Metallic"].default_value = metal
    else:
        u = USED[name]; col = mul(tex(u["a"], True).outputs[0], double) if "a" in u else double
        if "n" in u:
            nm = N.new("ShaderNodeNormalMap"); nm.uv_map = "UV"; L.new(tex(u["n"], False).outputs[0], nm.inputs[1]); L.new(nm.outputs[0], b.inputs["Normal"])
        if "r" in u:
            s = N.new("ShaderNodeSeparateColor"); L.new(tex(u["r"], False).outputs[0], s.inputs[0]); rough = s.outputs[1]
            if "arm" in u["r"].lower(): L.new(s.outputs[2], b.inputs["Metallic"])
    if rough: L.new(rough, b.inputs["Roughness"])
    L.new(col, b.inputs["Base Color"])
    if name in look.GLOW:
        g = mul(mul(col, look.glow(SCENE, name)), (1.6, 1.6, 1.6)) if name in ("paper", "lamp", "houselit") else mul(double, look.glow(SCENE, name))
        L.new(g, b.inputs["Emission Color"])
        s = N.new("ShaderNodeMath"); s.operation = "MULTIPLY"; s.inputs[1].default_value = 4; L.new(sep.outputs[1], s.inputs[0]); L.new(s.outputs[0], b.inputs["Emission Strength"])
    m["metal"] = b.inputs["Metallic"].default_value
    return m


zup = lambda a: np.stack([a[:, 0], -a[:, 2], a[:, 1]], -1)


def to_mesh(name, k, only=None):
    mats = [m for m in k.parts if only is None or only(m)]
    P, N, U, T, G, F, M, D, c = [], [], [], [], [], [], [], [], 0
    for i, m in enumerate(mats):
        for p, n, u, t, g, f, d in k.parts[m]:
            P.append(p); N.append(n); U.append(u); T.append(t); G.append(g); F.append(f + c); M.append(np.full(len(f), i)); D.append(np.full(len(f), d)); c += len(p)
    P, N, U, T, G, F, M, D = (np.concatenate(a) for a in (P, N, U, T, G, F, M, D))
    A = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1) / 2
    ok = A > 1e-9; F, M, D = F[ok], M[ok], D[ok]
    data = dict(P=P, N=N, U=U, T=T, G=G, F=F, M=M, D=D, mats=mats)
    me = bpy.data.meshes.new(name); me.vertices.add(len(P)); me.vertices.foreach_set("co", zup(P).ravel())
    me.loops.add(len(F) * 3); me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(len(F)) * 3); me.polygons.foreach_set("material_index", M)
    me.update()
    uv = me.uv_layers.new(name="UV"); uv.data.foreach_set("uv", U[F.ravel()].ravel())
    ca = me.color_attributes.new("Tint", "FLOAT_COLOR", "POINT")
    ca.data.foreach_set("color", np.stack([T / 2, G / 4, T * 0, T * 0 + 1], -1).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.normals_split_custom_set(zup(N)[F.ravel()])
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for m in mats: me.materials.append(bpy.data.materials.get(m) or material(m))
    print(name, len(P), "점", len(F), "면", round(A.sum()), "㎡", len(mats), "재질")
    return ob, data


def scene(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    k, info = place(name)
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "CPU"
    global SCENE
    SCENE = name
    solid, sd = to_mesh("solid", k, lambda m: m not in UNBAKED)
    light, ld = to_mesh("light", k, lambda m: m in UNBAKED)
    light.visible_shadow = False
    door = dd = None
    if "part" in info:
        for q in info["part"][1].parts.values():
            for i, t in enumerate(q): q[i] = (t[0] + info["part"][2], *t[1:])
        door, dd = to_mesh(*info["part"][:2])
    night = info["night"]
    for x, y, z, lit in info["lamps"]:
        l = bpy.data.lights.new("lamp", "POINT"); l.energy = info.get("lampw", 26) * lit; l.color = (1, .56, .24); l.shadow_soft_size = .13
        o = bpy.data.objects.new("lamp", l); o.location = (x, -z, y); bpy.context.collection.objects.link(o)
    for x, y, z, r, w, c in info.get("points", []):
        l = bpy.data.lights.new("p", "POINT"); l.energy = w; l.color = c; l.shadow_soft_size = r
        o = bpy.data.objects.new("p", l); o.location = (x, -z, y); bpy.context.collection.objects.link(o)
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]
    sky = info.get("sky", ((.55, .68, .9), 2.0) if not night else ((.10, .17, .32), .16)); bg.inputs[0].default_value = (*sky[0], 1); bg.inputs[1].default_value = sky[1]
    if "hdri" in info:
        t = w.node_tree; e = t.nodes.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(hdri(info["hdri"])); m = t.nodes.new("ShaderNodeMix"); m.data_type = "RGBA"; m.blend_type = "MULTIPLY"; m.inputs[0].default_value = 1
        m.inputs[7].default_value = (*info.get("skytint", (.8, .9, 1.15)), 1); t.links.new(e.outputs[0], m.inputs[6]); t.links.new(m.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = info["hdrik"]
    if "water" in info: water(info["water"], night)
    sun = info.get("sun", (1.0, .52, -.35, 14., (1, .8, .56)) if not night else (1., .9, -.4, .12, (.55, .7, 1)))
    from mathutils import Vector
    l = bpy.data.lights.new("sun", "SUN"); l.energy = sun[3]; l.color = sun[4]; l.angle = .012
    o = bpy.data.objects.new("sun", l); o.rotation_euler = Vector((sun[0], -sun[2], sun[1])).to_track_quat("Z", "Y").to_euler(); bpy.context.collection.objects.link(o)
    return s, k, info, (solid, sd), (light, ld), (door, dd)


def hdri(name):
    p = os.path.join(kit.CACHE, name + "_4k.hdr")
    if not os.path.exists(p): open(p, "wb").write(kit.grab(json.loads(kit.grab("https://api.polyhaven.com/files/" + name))["hdri"]["4k"]["hdr"]["url"]))
    return p


def water(y, night):
    """비치는 물. 굽는 동안과 둘레 그림에만 쓰고, 게임에서는 움직이는 물 재질이 대신한다"""
    me = bpy.data.meshes.new("water"); me.from_pydata([(-160, -160, y), (160, -160, y), (160, 160, y), (-160, 160, y)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("water", me); bpy.context.collection.objects.link(ob); m = bpy.data.materials.new("water"); m.use_nodes = True; me.materials.append(m)
    t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (.006, .014, .016, 1) if night else (.03, .06, .062, 1); b.inputs["Roughness"].default_value = .06
    n = t.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.6; n.inputs["Detail"].default_value = 4; g = t.nodes.new("ShaderNodeTexCoord"); t.links.new(g.outputs["Object"], n.inputs["Vector"])
    u = t.nodes.new("ShaderNodeBump"); u.inputs["Strength"].default_value = .22; u.inputs["Distance"].default_value = .12; t.links.new(n.outputs[0], u.inputs["Height"]); t.links.new(u.outputs[0], b.inputs["Normal"])


def shot(s, path, x, y, z, yaw, pitch, width=960, spp=48):
    c = bpy.data.cameras.new("c"); c.sensor_fit = "VERTICAL"; c.angle = math.radians(68); c.clip_start = .03; o = bpy.data.objects.new("c", c); bpy.context.collection.objects.link(o)
    o.location = (x, -z, y); o.rotation_euler = (math.pi / 2 + pitch, 0, yaw); s.camera = o
    s.render.resolution_x, s.render.resolution_y = int(width), int(width * 9 / 16)
    s.cycles.samples = spp; s.cycles.use_denoising = True; s.cycles.max_bounces = 8
    s.view_settings.exposure = EXPOSE; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.render.filepath = path; s.render.image_settings.file_format = "JPEG"
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(o)


if __name__ == "__main__":
    name, work = sys.argv[1:3]
    S = scene(name)
    if sys.argv[3] == "--shot":
        v = [float(a) for a in sys.argv[4:]]
        for i in range(0, len(v) // 5): shot(S[0], os.path.join(work, "%s_%d.jpg" % (name, i)), *v[i * 5:i * 5 + 5])
    else:
        import bake
        if sys.argv[3] == "--pano": bake.around(name, work, S); sys.exit()
        bake.run(name, work, S, *[int(a) for a in sys.argv[4:]])
