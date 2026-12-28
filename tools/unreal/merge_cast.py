# 인물 GLB의 몸 3개·재질 34개 안팎을 한 몸, 재질칸 1~2개로 합친다. 점·면·뼈·동작·색 값은 그대로다.
# 색과 재질 값은 점마다 UV 네 벌에 적고 M_Skin이 읽는다: (빨강, 초록) (파랑, 금속) (거칠기, .25) (반사, .25)
# 확인: Tests/unreal-core/merge-check.mjs. .25는 엔진이 V를 뒤집어 읽는지 알아보는 표시다. 스스로 빛나는 재질만 칸을 따로 둔다.
import json, struct
from array import array


def values(m):
    p, x = m.get("pbrMetallicRoughness", {}), m.get("extensions", {})
    s = x.get("KHR_materials_specular", {})
    t = s.get("specularColorFactor", [1, 1, 1])
    k = x.get("KHR_materials_emissive_strength", {}).get("emissiveStrength", 1)
    spec = .5 * min(1, s.get("specularFactor", 1) * (.2126 * t[0] + .7152 * t[1] + .0722 * t[2]))
    c = p.get("baseColorFactor", [1, 1, 1, 1])
    return (c[0], c[1], c[2], p.get("metallicFactor", 1), p.get("roughnessFactor", 1), .25, spec, .25), tuple(v * k for v in m.get("emissiveFactor", [0, 0, 0]))


def merge(source, target):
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
    for node in bodies:
        for p in g["meshes"][node["mesh"]]["primitives"]:
            look, glow = values(g["materials"][p["material"]])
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
            index.extend(first + v for v in part)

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
    text = json.dumps(g, ensure_ascii=False, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with open(target, "wb") as f:
        f.write(struct.pack("<4sIIII", b"glTF", 2, 28 + len(text) + len(out), len(text), 0x4E4F534A) + text + struct.pack("<II", len(out), 0x004E4942) + out)
    return slots


if __name__ == "__main__":
    import sys
    print(merge(sys.argv[1], sys.argv[2]))
