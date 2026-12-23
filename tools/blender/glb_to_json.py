# glb → 한 파일짜리 glTF(JSON, 그림·데이터는 base64로 안에 넣음). glb를 못 올리는 곳(claude 페이지)에 올릴 때 쓴다.
# 실행: blender -b --factory-startup --python tools/blender/glb_to_json.py -- <입력.glb> <출력.json>
import base64, json, struct, sys
src, dst = sys.argv[sys.argv.index("--") + 1:][:2]
d = open(src, "rb").read()
jl = struct.unpack("<I", d[12:16])[0]
j = json.loads(d[20:20 + jl])
bl = struct.unpack("<I", d[20 + jl:24 + jl])[0]
blob = d[28 + jl:28 + jl + bl]
j["buffers"] = [{"byteLength": len(blob), "uri": "data:application/octet-stream;base64," + base64.b64encode(blob).decode()}]
open(dst, "w").write(json.dumps(j, separators=(",", ":")))
print("JSON", dst)
