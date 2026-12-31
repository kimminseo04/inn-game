# 인물 GLB의 몸 3개·재질 34개 안팎을 한 몸, 재질칸 1~2개로 합친다. 점·면·뼈·동작·색 값은 그대로다.
# 색과 재질 값은 점마다 UV 네 벌에 적고 M_Skin이 읽는다: (빨강, 초록) (파랑, 금속) (거칠기, .25) (반사, .25)
# 거칠기 칸의 y는 .25, 상처가 놓일 재질(wounds.json) .4, 어려움 밤에 악몽 가면으로 바뀌는 원래 가면(night.json) .1, 둘 다면 0.
# 반사 칸의 y는 .25에 옷 .05, 장식 .1, 살갗 .15를 더해 어려움 밤의 얼룩을 나눈다.
# 확인: Tests/unreal-core/merge-check.mjs. .25는 엔진이 V를 뒤집어 읽는지 알아보는 표시다. 스스로 빛나는 재질만 칸을 따로 둔다.
import json, os, struct, zlib
from array import array


def values(m):
    p, x = m.get("pbrMetallicRoughness", {}), m.get("extensions", {})
    s = x.get("KHR_materials_specular", {})
    t = s.get("specularColorFactor", [1, 1, 1])
    k = x.get("KHR_materials_emissive_strength", {}).get("emissiveStrength", 1)
    spec = .5 * min(1, s.get("specularFactor", 1) * (.2126 * t[0] + .7152 * t[1] + .0722 * t[2]))
    c = p.get("baseColorFactor", [1, 1, 1, 1])
    return (c[0], c[1], c[2], p.get("metallicFactor", 1), p.get("roughnessFactor", 1), .25, spec, .25), tuple(v * k for v in m.get("emissiveFactor", [0, 0, 0]))


def soften(verts, start, index, names):
    """치마 자락이 무릎 아래 뼈를 그대로 따라가 걸을 때 뒤집히던 것을, 허벅지와 골반이 나눠 끌게 바꾼다. 모양은 그대로다."""
    count = len(verts) // 76
    root, same = list(range(count)), {}

    def find(i):
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i

    points = {}
    for i in range(start, count):
        p = struct.unpack_from("<3f", verts, i * 76)
        points[i] = p
        root[i] = same.setdefault(tuple(round(v, 4) for v in p), i)
    for k in range(0, len(index), 3):
        a = find(index[k])
        root[find(index[k + 1])] = a
        root[find(index[k + 2])] = a
    box = {}
    for i in range(start, count):
        b = box.setdefault(find(i), [9, -9])
        b[0], b[1] = min(b[0], points[i][2]), max(b[1], points[i][2])
    pelvis = names.index("Pelvis")
    follow = {}
    for s in "LR":
        shin, thigh = names.index("Shin." + s), names.index("Thigh." + s)
        follow[shin] = (shin, .4), (thigh, .5), (pelvis, .1)
        follow[thigh] = (thigh, .93), (pelvis, .07)
    for i in range(start, count):
        lo, hi = box[find(i)]
        if lo < -.03 and hi > .03:   # 다리를 빙 두르는 바지와 장화
            continue
        joints, weights = struct.unpack_from("<4B", verts, i * 76 + 24), struct.unpack_from("<4f", verts, i * 76 + 28)
        if not any(j in follow and w > 0 for j, w in zip(joints, weights)):
            continue
        mix = {}
        for j, w in zip(joints, weights):
            for to, part in (follow.get(j, ((j, 1),))):
                mix[to] = mix.get(to, 0) + w * part
        best = sorted(((w, j) for j, w in mix.items() if w > 0), reverse=True)[:4]
        total = sum(w for w, _ in best)
        best += [(0, 0)] * (4 - len(best))
        struct.pack_into("<4B4f", verts, i * 76 + 24, *(j for _, j in best), *(w / total for w, _ in best))


def lighter(key, level, groups):
    """make_lods.mjs가 고른 면만 남긴다. 점은 원본 그대로이고 쓰지 않는 점만 뺀다"""
    data = zlib.decompress(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../RawAssets/cast_lod", key + ".bin"), "rb").read())
    size = struct.unpack_from("<I", data)[0]
    head, at = json.loads(data[4:4 + size]), 4 + size
    if len(head["crc"]) != len(groups):
        raise RuntimeError(key + ": 가벼운 몸이 원본과 다름. make_lods.mjs를 다시 돌려야 함")
    for (glow, (verts, _)), crc, counts in zip(sorted(groups.items()), head["crc"], head["counts"]):
        if zlib.crc32(verts) != crc:
            raise RuntimeError(key + ": 가벼운 몸이 원본과 다름. make_lods.mjs를 다시 돌려야 함")
        for i, count in enumerate(counts):
            if i == level:
                last, new, out, index = 0, {}, bytearray(), array("I")
                for step in struct.unpack_from("<%di" % count, data, at):
                    last += step
                    if last not in new:
                        new[last] = len(new)
                        out += verts[last * 76:last * 76 + 76]
                    index.append(new[last])
                groups[glow] = (out, index)
            at += count * 4


def merge(source, target, soft=True, level=None):
    """합친 GLB를 쓰고 {재질칸 이름: 빛 색}을 돌려준다"""
    data = open(source, "rb").read()
    n = struct.unpack("<I", data[12:16])[0]
    g = json.loads(data[20:20 + n])
    old = memoryview(data)[28 + n:]
    out, views, accs = bytearray(), [], []

    def add(raw, acc, stride=None):
        while len(out) % 4:
            out.append(0)
        views.append(dict(buffer=0, byteOffset=len(out), byteLength=len(raw), **({"byteStride": stride} if stride else {})))
        out.extend(raw)
        accs.append(dict(acc, bufferView=len(views) - 1))
        return len(accs) - 1

    size = {5121: 1, 5123: 2, 5125: 4, 5126: 4}
    wide = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}

    def at(i):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        return a, v.get("byteOffset", 0) + a.get("byteOffset", 0), v.get("byteStride")

    groups = {}
    layout = (("POSITION", 5126, "VEC3"), ("NORMAL", 5126, "VEC3"), ("JOINTS_0", 5121, "VEC4"), ("WEIGHTS_0", 5126, "VEC4"))
    bodies = [node for node in g["nodes"] if "mesh" in node]
    if len({node["skin"] for node in bodies}) != 1 or any(k in node for node in bodies for k in ("matrix", "translation", "rotation", "scale")):
        raise RuntimeError(source + ": 몸마다 뼈대나 자리가 달라 합칠 수 없음")
    key = os.path.splitext(os.path.basename(source))[0]
    wound = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wounds.json"))).get(key, {})
    night = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "night.json"))).get(key, {})
    marked = 0
    seen = set()
    names = [g["nodes"][j]["name"] for j in g["skins"][0]["joints"]]
    for node in bodies:
        for p in g["meshes"][node["mesh"]]["primitives"]:
            look, glow = values(g["materials"][p["material"]])
            if wound and node["name"].endswith(key + "_" + wound["part"]) and g["materials"][p["material"]].get("name") in wound["materials"]:
                look, marked = look[:5] + (.4,) + look[6:], marked + 1
            if night:
                stuff = g["materials"][p["material"]].get("name")
                if node["name"].endswith(key + "_Mask"):
                    look = look[:5] + (0.0 if look[5] > .3 else .1,) + look[6:]
                sort = "adorn" if node["name"].endswith("_Portrait") else "cloth" if stuff in night["cloth"] else "skin"
                if not node["name"].endswith("_Mask") and stuff in night[sort]:
                    look = look[:7] + (.25 + {"cloth": .05, "adorn": .1, "skin": .15}[sort],)
                    seen.add(stuff)
            tail = struct.pack("<8f", *look)
            verts, index = groups.setdefault(glow, (bytearray(), array("I")))
            columns = []
            for name, component, shape in layout:
                a, start, stride = at(p["attributes"][name])
                if (a["componentType"], a["type"]) != (component, shape) or a.get("sparse"):
                    raise RuntimeError(source + ": 뜻밖의 자료형 " + name)
                w = size[component] * wide[shape]
                columns.append((start, stride or w, w))
            first = len(verts) // 76
            for i in range(g["accessors"][p["attributes"]["POSITION"]]["count"]):
                for start, stride, w in columns:
                    verts += old[start + i * stride:start + i * stride + w]
                verts += tail
            a, start, _ = at(p["indices"])
            part = array("H" if a["componentType"] == 5123 else "I")
            part.frombytes(bytes(old[start:start + a["count"] * part.itemsize]))
            part = [first + v for v in part]
            index.extend(part)
            if soft and node["name"].endswith("_Wardrobe"):
                soften(verts, first, part, names)

    if level is not None:
        lighter(key, level, groups)
        if level:
            g["animations"] = []
    if night and seen != set(night["cloth"] + night["adorn"] + night["skin"]):
        raise RuntimeError(source + ": 어려움 밤의 얼룩이 놓일 재질을 못 찾음")
    if wound and not marked:
        raise RuntimeError(source + ": 상처가 놓일 재질을 못 찾음")
    keep, materials, prims, slots = {}, [], [], {}

    def carry(i):
        if i not in keep:
            a, start, stride = at(i)
            w = size[a["componentType"]] * wide[a["type"]]
            if stride and stride != w:
                raise RuntimeError(source + ": 뜻밖의 간격")
            keep[i] = add(old[start:start + a["count"] * w], {k: v for k, v in a.items() if k not in ("bufferView", "byteOffset")})
        return keep[i]

    for glow, (verts, index) in sorted(groups.items()):
        count = len(verts) // 76
        points = [struct.unpack_from("<3f", verts, i * 76) for i in range(count)]
        base = add(verts, dict(componentType=5126, count=count, type="VEC3", min=[min(p[k] for p in points) for k in range(3)], max=[max(p[k] for p in points) for k in range(3)]), 76)
        view = accs[base]["bufferView"]
        attr = {"POSITION": base}
        for name, offset, component, shape in (("NORMAL", 12, 5126, "VEC3"), ("JOINTS_0", 24, 5121, "VEC4"), ("WEIGHTS_0", 28, 5126, "VEC4"),
                                               ("TEXCOORD_0", 44, 5126, "VEC2"), ("TEXCOORD_1", 52, 5126, "VEC2"), ("TEXCOORD_2", 60, 5126, "VEC2"), ("TEXCOORD_3", 68, 5126, "VEC2")):
            accs.append(dict(bufferView=view, byteOffset=offset, componentType=component, count=count, type=shape))
            attr[name] = len(accs) - 1
        name = "Glow%d" % len(slots) if any(glow) else "Skin"
        slots[name] = glow
        materials.append(dict(name=name, doubleSided=True))
        prims.append(dict(attributes=attr, indices=add(index.tobytes(), dict(componentType=5125, count=len(index), type="SCALAR")), material=len(materials) - 1))

    for s in g["skins"]:
        s["inverseBindMatrices"] = carry(s["inverseBindMatrices"])
    for a in g["animations"]:
        for s in a["samplers"]:
            s["input"], s["output"] = carry(s["input"]), carry(s["output"])
    drop = {i for i, node in enumerate(g["nodes"]) if any(node is b for b in bodies[1:])}
    bodies[0]["mesh"] = 0
    for b in bodies[1:]:
        del b["mesh"], b["skin"]
    for node in g["nodes"]:
        if "children" in node:
            node["children"] = [c for c in node["children"] if c not in drop]
    shift = {}
    left = []
    for i, node in enumerate(g["nodes"]):
        if i not in drop:
            shift[i] = len(left)
            left.append(node)
    for node in left:
        if "children" in node:
            node["children"] = [shift[c] for c in node["children"]]
    for s in g["skins"]:
        s["joints"] = [shift[c] for c in s["joints"]]
        if "skeleton" in s:
            s["skeleton"] = shift[s["skeleton"]]
    for a in g["animations"]:
        for c in a["channels"]:
            c["target"]["node"] = shift[c["target"]["node"]]
    for s in g["scenes"]:
        s["nodes"] = [shift[c] for c in s["nodes"]]
    while len(out) % 4:
        out.append(0)
    g.update(nodes=left, meshes=[dict(name=bodies[0]["name"], primitives=prims)], materials=materials, accessors=accs, bufferViews=views, buffers=[dict(byteLength=len(out))])
    g.pop("extensionsUsed", None)
    g.pop("extensionsRequired", None)
    if not g["animations"]:
        del g["animations"]
    text = json.dumps(g, ensure_ascii=False, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with open(target, "wb") as f:
        f.write(struct.pack("<4sIIII", b"glTF", 2, 28 + len(text) + len(out), len(text), 0x4E4F534A) + text + struct.pack("<II", len(out), 0x004E4942) + out)
    return slots


if __name__ == "__main__":
    import sys
    print(merge(sys.argv[1], sys.argv[2], "--exact" not in sys.argv, int(sys.argv[sys.argv.index("--level") + 1]) if "--level" in sys.argv else None))
