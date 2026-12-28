# 언리얼 에디터 파이썬: RawAssets/와 reboot/play-web/cast/*.glb를 /Game/Inn으로 가져오고 재질을 만든다.
# 실행: UnrealEditor-Cmd.exe InnGame.uproject -run=pythonscript -script="<이 파일>" (Build-Inn.ps1이 부른다)
# 성공하면 Saved/InnImport.txt에 OK를 남긴다. 하나라도 어긋나면 오류로 끝난다.
import json, os, struct, traceback
import unreal

ROOT = os.path.abspath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
RAW = os.path.join(ROOT, "RawAssets")
CAST = os.path.join(ROOT, "reboot", "play-web", "cast")
DONE = os.path.join(ROOT, "Saved", "InnImport.txt")
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
LIB = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty


def kind(path):
    return str(LIB.find_asset_data(path).asset_class_path.asset_name)


def bring(source, folder):
    task = unreal.AssetImportTask()
    task.filename = source
    task.destination_path = folder
    task.automated = True
    task.replace_existing = True
    task.save = True
    TOOLS.import_asset_tasks([task])
    return [p.split(".")[0] for p in LIB.list_assets(folder, recursive=True)]


def fresh(name):
    path = "/Game/Inn/Materials/" + name
    if LIB.does_asset_exist(path):
        mat = unreal.load_asset(path)
        MEL.delete_all_material_expressions(mat)
        return mat
    return TOOLS.create_asset(name, "/Game/Inn/Materials", unreal.Material, unreal.MaterialFactoryNew())


class Graph:
    def __init__(self, mat):
        self.m, self.y = mat, 0

    def node(self, cls, **props):
        self.y += 140
        e = MEL.create_material_expression(self.m, cls, -900, self.y)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def vec(self, name, value=(1, 1, 1, 1)):
        return self.node(unreal.MaterialExpressionVectorParameter, parameter_name=name, default_value=unreal.LinearColor(*value))

    def num(self, name, value):
        return self.node(unreal.MaterialExpressionScalarParameter, parameter_name=name, default_value=value)

    def map(self):
        return self.node(unreal.MaterialExpressionTextureSampleParameter2D, parameter_name="Map",
                         texture=unreal.load_asset("/Engine/EngineResources/WhiteSquareTexture"),
                         sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)

    def code(self, text, out, **inputs):
        pins = []
        for k in inputs:
            pin = unreal.CustomInput()
            pin.set_editor_property("input_name", k)
            pins.append(pin)
        e = self.node(unreal.MaterialExpressionCustom, code=text, output_type=out, inputs=pins)
        for k, v in inputs.items():
            src, pin = v if isinstance(v, tuple) else (v, "")
            if not MEL.connect_material_expressions(src, pin, e, k):
                raise RuntimeError("연결 실패 " + k)
        return e

    def out(self, node, prop, pin=""):
        if not MEL.connect_material_property(node, pin, prop):
            raise RuntimeError("출력 연결 실패 " + str(prop))

    def done(self):
        MEL.recompile_material(self.m)
        LIB.save_loaded_asset(self.m)
        return self.m


F1 = unreal.CustomMaterialOutputType.CMOT_FLOAT1
F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT3


def lit(name, skin):
    # three.js MeshStandardMaterial + HemisphereLight와 같은 식. 하늘빛은 재질에서 바로 더해 그림자맵·반사 없이도 색이 맞는다.
    mat = fresh(name)
    mat.set_editor_property("two_sided", skin)
    mat.set_editor_property("used_with_skeletal_mesh" if skin else "used_with_instanced_static_meshes", True)
    g = Graph(mat)
    color, tex, metal = g.vec("Color"), g.map(), g.num("Metal", 0)
    base = g.code("return C.rgb*M.rgb;", F3, C=color, M=(tex, "RGB"))
    normal = g.node(unreal.MaterialExpressionPixelNormalWS)
    glow = g.code("return G.rgb+B*(1-M)*lerp(Lo.rgb,Hi.rgb,saturate(N.z*.5+.5));", F3,
                  G=g.vec("Glow", (0, 0, 0, 1)), B=base, M=metal, Lo=g.vec("Ground", (0, 0, 0, 1)), Hi=g.vec("Sky", (0, 0, 0, 1)), N=normal)
    g.out(base, MP.MP_BASE_COLOR)
    g.out(glow, MP.MP_EMISSIVE_COLOR)
    g.out(metal, MP.MP_METALLIC)
    g.out(g.num("Rough", .52), MP.MP_ROUGHNESS)
    g.out(g.num("Spec", .5), MP.MP_SPECULAR)
    return g.done()


def unlit(name, fade):
    mat = fresh(name)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    if fade:
        mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    else:
        mat.set_editor_property("used_with_instanced_static_meshes", True)
    g = Graph(mat)
    color, tex = g.vec("Color"), g.map()
    g.out(g.code("return C.rgb*M.rgb;", F3, C=color, M=(tex, "RGB")), MP.MP_EMISSIVE_COLOR)
    if fade:
        g.out(g.code("return 1-pow(saturate(1-A*O),P);", F1, A=(tex, "A"), O=g.num("Opacity", 1), P=g.num("Curve", 1)), MP.MP_OPACITY)
    return g.done()


SCREEN = """
float3 c=max(S.rgb,0)*(Exposure/0.6);
c=float3(dot(c,float3(0.59719,0.35458,0.04823)),dot(c,float3(0.07600,0.90834,0.01566)),dot(c,float3(0.02840,0.13383,0.83777)));
c=(c*(c+0.0245786)-0.000090537)/(c*(0.983729*c+0.4329510)+0.238081);
c=saturate(float3(dot(c,float3(1.60475,-0.53108,-0.07367)),dot(c,float3(-0.10208,1.10813,-0.00605)),dot(c,float3(-0.00327,-0.07276,1.07602))));
c=lerp(c*12.92,1.055*pow(max(c,0.0031308),1/2.4)-0.055,step(0.0031308,c));
float z=D.r*0.01*FogDensity;
c=lerp(c,Fog.rgb,1-exp(-z*z));
float2 p=U*2-1;
c=lerp(c,float3(0.0078,0.0353,0.0706),0.667*saturate((length(p)*0.70711-0.46)/0.54));
float2 e=min(U,1-U)*Px.rg;
float2 a=1/(1+exp(-1.7*e/60)),b=1/(1+exp(-1.7*(e-120)/130));
c=lerp(c,float3(0.7569,0.1451,0.0980),Alarm*(1-a.x*a.y));
c=lerp(c,0,Hide*(1-b.x*b.y));
return c;
"""


def screen():
    # three.js의 ACES 톤매핑 → sRGB → FogExp2 순서 그대로. 가장자리 어둠, 추격(붉은빛), 은신(검은빛)도 여기서 그린다.
    mat = fresh("M_Screen")
    mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    loc = next(getattr(unreal.BlendableLocation, n) for n in ("BL_REPLACING_TONEMAPPER", "BL_REPLACING_THE_TONEMAPPER") if hasattr(unreal.BlendableLocation, n))
    mat.set_editor_property("blendable_location", loc)
    g = Graph(mat)
    scene = g.node(unreal.MaterialExpressionSceneTexture, scene_texture_id=unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    depth = g.node(unreal.MaterialExpressionSceneTexture, scene_texture_id=unreal.SceneTextureId.PPI_SCENE_DEPTH)
    uv = g.node(unreal.MaterialExpressionScreenPosition)
    g.out(g.code(SCREEN, F3, S=(scene, "Color"), D=(depth, "Color"), U=(uv, "ViewportUV"), Fog=g.vec("Fog"), Px=g.vec("Px", (1600, 900, 0, 0)),
                 Exposure=g.num("Exposure", 1.18), FogDensity=g.num("FogDensity", 0), Alarm=g.num("Alarm", 0), Hide=g.num("Hide", 0)), MP.MP_EMISSIVE_COLOR)
    return g.done()


def glb_materials(path):
    data = open(path, "rb").read()
    n = struct.unpack("<I", data[12:16])[0]
    out = {}
    for m in json.loads(data[20:20 + n])["materials"]:
        p, x = m.get("pbrMetallicRoughness", {}), m.get("extensions", {})
        s, tint = x.get("KHR_materials_specular", {}), x.get("KHR_materials_specular", {}).get("specularColorFactor", [1, 1, 1])
        k = x.get("KHR_materials_emissive_strength", {}).get("emissiveStrength", 1)
        out[m["name"]] = dict(color=p.get("baseColorFactor", [1, 1, 1, 1]), metal=p.get("metallicFactor", 1), rough=p.get("roughnessFactor", 1),
                              spec=.5 * min(1, s.get("specularFactor", 1) * (.2126 * tint[0] + .7152 * tint[1] + .0722 * tint[2])),
                              glow=[v * k for v in m.get("emissiveFactor", [0, 0, 0])])
    return out


def cast(key, base):
    folder = "/Game/Inn/Cast/" + key
    if LIB.does_directory_exist(folder):
        LIB.delete_directory(folder)
    assets = bring(os.path.join(CAST, key + ".glb"), folder)
    table = glb_materials(os.path.join(CAST, key + ".glb"))
    meshes = [p for p in assets if kind(p) == "SkeletalMesh"]
    clips = [p for p in assets if kind(p) == "AnimSequence"]
    if not meshes or len(clips) != 1:
        raise RuntimeError("%s: 몸 %d개, 동작 %d개" % (key, len(meshes), len(clips)))
    made, used = {}, 0
    for path in meshes:
        mesh = unreal.load_asset(path)
        slots = mesh.get_editor_property("materials")
        for i, slot in enumerate(slots):
            old = slot.get_editor_property("material_interface")
            name = next((n for n in (str(slot.get_editor_property("material_slot_name")), old.get_name() if old else "") if n in table), None)
            if not name:
                raise RuntimeError("%s: 모르는 재질 %s / %s" % (key, slot.get_editor_property("material_slot_name"), old))
            if name not in made:
                v = table[name]
                mi = TOOLS.create_asset("MI_" + name, folder + "/Skin", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
                MEL.set_material_instance_parent(mi, base)
                MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*v["color"]))
                MEL.set_material_instance_vector_parameter_value(mi, "Glow", unreal.LinearColor(*v["glow"], 1))
                for p, k in (("Metal", "metal"), ("Rough", "rough"), ("Spec", "spec")):
                    MEL.set_material_instance_scalar_parameter_value(mi, p, v[k])
                LIB.save_loaded_asset(mi)
                made[name] = mi
            slot.set_editor_property("material_interface", made[name])
            slots[i] = slot   # 목록에서 꺼낸 것은 복사본이라 다시 넣어야 남는다
            used += 1
        mesh.set_editor_property("materials", slots)
        if any(s.get_editor_property("material_interface") not in made.values() for s in mesh.get_editor_property("materials")):
            raise RuntimeError("%s: 재질이 붙지 않음 %s" % (key, path))
        LIB.save_loaded_asset(mesh)
    for p in assets:
        if kind(p).startswith("Material"):
            LIB.delete_asset(p)
    clip = unreal.load_asset(clips[0])
    unreal.log("INN cast %s 몸 %d 재질칸 %d/%d 동작 %.3f초" % (key, len(meshes), used, len(table), clip.get_play_length()))


def main():
    if os.path.exists(DONE):
        os.remove(DONE)
    skin = lit("M_Skin", True)
    lit("M_Lit", False)
    unlit("M_Unlit", False)
    unlit("M_Fade", True)
    screen()
    folder = os.path.join(RAW, "textures")
    for f in sorted(os.listdir(folder)):
        bring(os.path.join(folder, f), "/Game/Inn/Textures")
        tex = unreal.load_asset("/Game/Inn/Textures/" + f[:-4])
        if f != "Boards.png":
            tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI if f.startswith("Shade") else unreal.TextureGroup.TEXTUREGROUP_WORLD)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)   # 압축 얼룩 없이
        tex.set_editor_property("srgb", True)
        LIB.save_loaded_asset(tex)
    folder = os.path.join(RAW, "meshes")
    for f in sorted(os.listdir(folder)):
        name = f[:-4]
        dest = "/Game/Inn/Meshes/" + name
        if LIB.does_directory_exist(dest):
            LIB.delete_directory(dest)
        found = [p for p in bring(os.path.join(folder, f), dest) if kind(p) == "StaticMesh"]
        if len(found) != 1:
            raise RuntimeError("도형 %s: %d개" % (name, len(found)))
        box = unreal.load_asset(found[0]).get_bounding_box()
        unreal.log("INN mesh %s %s ~ %s" % (name, box.min, box.max))
    for f in sorted(os.listdir(CAST)):
        if f != "Guest.glb":   # 웹판에서도 쓰지 않는다
            cast(f[:-4], skin)
    LIB.save_directory("/Game/Inn", only_if_is_dirty=False)
    with open(DONE, "w") as f:
        f.write("OK")
    unreal.log("INN import OK")


try:
    main()
except Exception:
    unreal.log_error("INN import FAIL\n" + traceback.format_exc())
    raise
