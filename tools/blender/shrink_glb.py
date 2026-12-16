# 인물 glb 안의 PNG 그림을 JPEG로 바꿔 파일을 줄인다 (뼈대·동작·모양은 그대로). 웹에서 빨리 열리게.
# 실행: blender -b --factory-startup --python tools/blender/shrink_glb.py -- <폴더>
import bpy, json, os, struct, sys, tempfile

def pad(b, c=b"\0"):
    return b + c * ((4 - len(b) % 4) % 4)

def shrink(path, quality=88, max_size=2048):
    data = open(path, "rb").read()
    jl = struct.unpack("<I", data[12:16])[0]
    j = json.loads(data[20:20 + jl])
    bin_off = 20 + jl + 8
    blob = data[bin_off:bin_off + struct.unpack("<I", data[20 + jl:24 + jl])[0]]
    views = j["bufferViews"]
    chunks = [blob[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]] for v in views]
    for img in j.get("images", []):
        if img.get("mimeType") != "image/png": continue
        i = img["bufferView"]
        tmp = tempfile.mkdtemp()
        src = os.path.join(tmp, "a.png"); open(src, "wb").write(chunks[i])
        im = bpy.data.images.load(src)
        if max(im.size) > max_size:
            s = max_size / max(im.size); im.scale(int(im.size[0] * s), int(im.size[1] * s))
        sc = bpy.context.scene
        sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = quality
        sc.render.image_settings.color_mode = "RGB"
        dst = os.path.join(tmp, "a.jpg"); im.save_render(dst, scene=sc)
        chunks[i] = open(dst, "rb").read(); img["mimeType"] = "image/jpeg"
        bpy.data.images.remove(im)
    out, off = b"", 0
    for v, c in zip(views, chunks):
        v["byteOffset"] = off; v["byteLength"] = len(c)
        c = pad(c); out += c; off += len(c)
    j["buffers"][0]["byteLength"] = len(out)
    js = pad(json.dumps(j, separators=(",", ":")).encode(), b" ")
    glb = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(out))
    glb += struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(out), 0x004E4942) + out
    open(path, "wb").write(glb)
    print("SHRUNK", os.path.basename(path), len(data) // 1024, "->", len(glb) // 1024, "KB")

folder = sys.argv[sys.argv.index("--") + 1]
for f in sorted(os.listdir(folder)):
    if f.endswith(".glb"): shrink(os.path.join(folder, f))
