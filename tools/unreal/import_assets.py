# 언리얼 에디터 파이썬: RawAssets/와 reboot/play-web/cast/*.glb를 /Game/Inn으로 가져오고 재질을 만든다.
# 실행: UnrealEditor-Cmd.exe InnGame.uproject -run=pythonscript -script="<이 파일>" (Build-Inn.ps1이 부른다)
# 성공하면 Saved/InnImport.txt에 OK를 남긴다. 하나라도 어긋나면 오류로 끝난다.
import os, sys, traceback
import unreal

ROOT = os.path.abspath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
RAW = os.path.join(ROOT, "RawAssets")
CAST = os.path.join(ROOT, "reboot", "play-web", "cast")
sys.path.insert(0, os.path.join(ROOT, "tools", "unreal"))
import merge_cast

DONE = os.path.join(ROOT, "Saved", "InnImport.txt")
MERGED = os.path.join(ROOT, "Intermediate", "InnCast")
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


WORLD = os.path.join(RAW, "world")
WT = "/Game/Inn/World/Tex/"
LINEAR = unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
# 언리얼 좌표를 웹판 좌표로. 배경 식은 tools/unreal/world/*.hlsl에 있고 미리보기와 같은 글을 쓴다
HEAD = """#define AROUND(u,l) Texture2DSampleLevel(tAround,tAroundSampler,u,l).rgb
float3 P=float3(P_.y,P_.z,-P_.x)*0.01, N=float3(N_.y,N_.z,-N_.x);
"""


def formula(g, name, four=(), extra="", **inputs):
    """world/<name>.hlsl을 재질 식으로. four는 네 값을 다 쓰는 값들의 이름"""
    text = open(os.path.join(ROOT, "tools", "unreal", "world", name + ".hlsl"), encoding="utf-8").read()
    text = "\n".join(l for l in text.splitlines() if not l.startswith("//"))
    head = "" if name == "screen" else HEAD
    for k, v in four:
        e = g.vec(k, v); inputs[k + "_"] = e; inputs[k + "_a"] = (e, "A"); head += "float4 %s=float4(%s_.rgb,%s_a);\n" % (k, k, k)
    if name != "screen":
        inputs["P_"] = g.node(unreal.MaterialExpressionWorldPosition, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE_NO_OFFSETS)
        inputs["N_"] = g.node(unreal.MaterialExpressionVertexNormalWS)
        inputs["tAround"] = g.node(unreal.MaterialExpressionTextureObjectParameter, parameter_name="Around", texture=unreal.load_asset(WT + "inn_day_around"), sampler_type=LINEAR)
    return g.code(head + extra + text + "\nreturn result;", F3, **inputs)


def picture(g, name, default, channel, kind):
    uv = g.node(unreal.MaterialExpressionTextureCoordinate, coordinate_index=channel)
    e = g.node(unreal.MaterialExpressionTextureSampleParameter2D, parameter_name=name, texture=unreal.load_asset(WT + default), sampler_type=kind)
    if not MEL.connect_material_expressions(uv, "", e, "UVs"):
        raise RuntimeError("좌표 연결 실패 " + name)
    return (e, "RGB")


def bare(name, two_sided=False):
    mat = fresh(name)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", two_sided)
    return mat, Graph(mat)


def world():
    mat, g = bare("M_World")
    at = lambda i: g.node(unreal.MaterialExpressionTextureCoordinate, coordinate_index=i)
    g.out(formula(g, "world", (("Eye", (0, 0, 0, 0)), ("Color", (1, 1, 1, 1)), ("Glow", (0, 0, 0, 1)), ("Yun", (0, -99, 0, 0)), ("YunLight", (0, 0, 0, 0)), ("K", (1, 1, 1, 0)), ("Room", (8, 2.05, 8.85, 0)), ("Mean", (.1, .9, 0, 0))),
                  A=picture(g, "Map", "plain_a", 0, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR), T=picture(g, "Relief", "plain_n", 0, LINEAR), S=picture(g, "Light", "inn_day_light", 1, LINEAR), Q=at(0), G=at(2)), MP.MP_EMISSIVE_COLOR)
    g.done()
    mat, g = bare("M_Water")
    g.out(formula(g, "water", (("Eye", (0, 0, 0, 0)), ("Deep", (0, 0, 0, 1)), ("K", (1, .035, 40, 0))), Time=g.node(unreal.MaterialExpressionTime)), MP.MP_EMISSIVE_COLOR)
    g.done()
    mat, g = bare("M_Sky", True)
    g.out(g.code("float3 d=normalize(float3(P_.y,P_.z,-P_.x));return pow(max(Texture2DSampleLevel(tSky,tSkySampler,float2(.5+atan2(-d.z,-d.x)*.1591549,.5-asin(clamp(d.y,-1,1))*.3183099),0).rgb,0),2.2)*Scale;", F3,
                 P_=g.node(unreal.MaterialExpressionWorldPosition, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE_NO_OFFSETS),
                 tSky=g.node(unreal.MaterialExpressionTextureObjectParameter, parameter_name="Sky", texture=unreal.load_asset(WT + ("sky_night" if LIB.does_asset_exist(WT + "sky_night") else "inn_day_around")), sampler_type=LINEAR), Scale=g.num("Scale", 2)), MP.MP_EMISSIVE_COLOR)
    g.done()


def lit(name, skin):
    # 배경을 구울 때 얻은 여섯 방향의 빛을 받는다. 실시간 등불이 없어 가볍고, 배경과 같은 빛을 받는다
    mat, g = bare(name, skin)
    if skin:
        mat.set_editor_property("used_with_skeletal_mesh", True)
        # 합친 인물(merge_cast.py)은 색과 재질 값을 UV 네 벌에 담고 있다. y가 .75로 읽히면 엔진이 V를 뒤집은 것이다.
        uv = [g.node(unreal.MaterialExpressionTextureCoordinate, coordinate_index=i) for i in range(4)]
        base = g.code("return float3(A.x,F.y>.5?1-A.y:A.y,B.x);", F3, A=uv[0], B=uv[1], F=uv[3])
        metal = g.code("return F.y>.5?1-B.y:B.y;", F1, B=uv[1], F=uv[3])
        # 밤의 상처. 뼈대로 움직이기 전 자리를 점마다 구해 넘기므로 몸이 움직여도 살갗에 붙어 있다
        rest = g.node(unreal.MaterialExpressionVertexInterpolator)
        if not MEL.connect_material_expressions(g.node(unreal.MaterialExpressionPreSkinnedPosition), "", rest, ""):
            raise RuntimeError("연결 실패 처음 자세")
        text = open(os.path.join(ROOT, "tools", "unreal", "world", "wound.hlsl"), encoding="utf-8").read()
        text = "\n".join(l for l in text.splitlines() if not l.startswith("//"))
        head, pins = "float3 Q=float3(V_.x,V_.z,V_.y)*0.01; float Mark=abs(R_.y-.5), Flag=Mark<.18||Mark>.45?1:0, Sort=round((.25-abs(S_.y-.5))/.05);\n", dict(B=base, V_=rest, R_=uv[2], S_=uv[3])
        for k, v in [("W0", (0, 0, 0, 0)), ("W1", (1, 1, 1, 0)), ("W2", (0, 0, 0, 0)), ("W3", (0, 0, 0, 0)), ("R0", (0, 0, 0, 0)), ("R1", (0, 0, 0, 0))] + [("S%d" % i, (9, 9, 9, 9)) for i in range(8)]:
            e = g.vec(k, v)
            pins[k + "_"], pins[k + "_a"] = e, (e, "A")
            head += "float4 %s=float4(%s_.rgb,%s_a);\n" % (k, k, k)
        night = pins["R0_a"]
        rot = open(os.path.join(ROOT, "tools", "unreal", "world", "rot.hlsl"), encoding="utf-8").read()
        rot = "\n".join(l for l in rot.splitlines() if not l.startswith("//"))
        rot = g.code(head + "if(R0.w<=0||Sort<.5) return B;\n" + rot + "\nreturn rot;", F3, **pins)
        pins["B"] = rot
        base = g.code(head + "if(W1.w<=0) return B;\n" + text + "\nreturn hurt;", F3, **pins)
        # 어려움 밤에는 원래 가면을 바닥 아래로 치우고 악몽 가면(M_Night)을 대신 씌운다
        g.out(g.code("float m=abs(R.y-.5);return float3(0,0,m>.35?-100000*On:0);", F3, R=uv[2], On=night), MP.MP_WORLD_POSITION_OFFSET)
        rough, spec = g.code("return R.x;", F1, R=uv[2]), g.code("return S.x;", F1, S=uv[3])
    else:
        base, metal, rough, spec = g.vec("Color"), g.num("Metal", 0), g.num("Rough", .52), g.num("Spec", .5)
    side = [("C%d" % i, (.1, .1, .1, 1)) for i in range(6)]
    g.out(formula(g, "skin", side + [("K", (1, .1, .4, 0)), ("Shine", (0, 0, 0, 1))], B=base, M=metal, R=rough, F0=spec), MP.MP_EMISSIVE_COLOR)
    return g.done()


def night():
    """어려움 밤의 악몽 가면. 그림 또는 점의 색을 쓰고, 인물과 같은 빛을 받는다"""
    mat, g = bare("M_Night", True)
    uv = [g.node(unreal.MaterialExpressionTextureCoordinate, coordinate_index=i) for i in range(3)]
    base = g.code("return B.y>.5?float3(A.x,A.y,B.x):T;", F3, A=uv[1], B=uv[2], T=(g.map(), "RGB"))
    side = [("C%d" % i, (.1, .1, .1, 1)) for i in range(6)]
    g.out(formula(g, "skin", side + [("K", (1, .1, .4, 0)), ("Shine", (0, 0, 0, 1))], B=base, M=g.num("Metal", 0), R=g.num("Rough", .86), F0=g.num("Spec", .5)), MP.MP_EMISSIVE_COLOR)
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


def screen():
    # 노출, 안개, AgX 필름 색감. 가장자리 어둠, 추격(붉은빛), 은신(검은빛)도 여기서 그린다.
    mat = fresh("M_Screen")
    mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    loc = next(getattr(unreal.BlendableLocation, n) for n in ("BL_REPLACING_TONEMAPPER", "BL_REPLACING_THE_TONEMAPPER") if hasattr(unreal.BlendableLocation, n))
    mat.set_editor_property("blendable_location", loc)
    g = Graph(mat)
    scene = g.node(unreal.MaterialExpressionSceneTexture, scene_texture_id=unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    depth = g.node(unreal.MaterialExpressionSceneTexture, scene_texture_id=unreal.SceneTextureId.PPI_SCENE_DEPTH)
    uv = g.node(unreal.MaterialExpressionScreenPosition)
    g.out(formula(g, "screen", (("Fog", (0, 0, 0, 0)), ("Px", (1600, 900, 0, 0))), "float3 C=S_.rgb; float z=D_.r*0.01;\n", S_=(scene, "Color"), D_=(depth, "Color"), U=(uv, "ViewportUV"),
                  Exposure=g.num("Exposure", 1.75), FogDensity=g.num("FogDensity", 0), Alarm=g.num("Alarm", 0), Hide=g.num("Hide", 0)), MP.MP_EMISSIVE_COLOR)
    return g.done()


def cast(key, base):
    folder = "/Game/Inn/Cast/" + key
    if LIB.does_directory_exist(folder):
        LIB.delete_directory(folder)
    os.makedirs(MERGED, exist_ok=True)
    for level in range(3):   # 가까이, 조금 멀리, 멀리. 거리에 따라 InnStage가 바꿔 보인다
        body(key, base, "%s/L%d" % (folder, level), level)


def body(key, base, folder, level):
    one = os.path.join(MERGED, "%s%d.glb" % (key, level))
    table = merge_cast.merge(os.path.join(CAST, key + ".glb"), one, level=level)
    assets = bring(one, folder)
    meshes = [p for p in assets if kind(p) == "SkeletalMesh"]
    clips = [p for p in assets if kind(p) == "AnimSequence"]
    if len(meshes) != 1 or len(clips) != (0 if level else 1):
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
                mi = TOOLS.create_asset("MI_" + name, folder + "/Skin", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
                MEL.set_material_instance_parent(mi, base)
                MEL.set_material_instance_vector_parameter_value(mi, "Shine", unreal.LinearColor(*table[name], 1))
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
    unreal.log("INN cast %s L%d 몸 %d 재질칸 %d/%d" % (key, level, len(meshes), used, len(table)))


def places():
    """구운 배경: 질감, 그림자 지도, 둘레 그림, 장소 모형"""
    def tex(path, srgb, mips=True, big=False):
        bring(path, WT[:-1])
        t = unreal.load_asset(WT + os.path.basename(path)[:-4])
        t.set_editor_property("srgb", srgb)
        t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_BC7 if big or not srgb else unreal.TextureCompressionSettings.TC_DEFAULT)
        t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
        if not mips:
            t.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        if big:
            t.set_editor_property("never_stream", True)
        LIB.save_loaded_asset(t)
    for f in sorted(os.listdir(os.path.join(WORLD, "tex"))):
        tex(os.path.join(WORLD, "tex", f), f.endswith("_a.jpg"))
    for f in sorted(os.listdir(WORLD)):
        if f.endswith(".jpg"):
            tex(os.path.join(WORLD, f), False, f.endswith("_around.jpg"), True)
            if f.endswith("_light.jpg"):
                t = unreal.load_asset(WT + f[:-4])
                t.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
                t.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
                LIB.save_loaded_asset(t)


def models(source, target, mat):
    # -run=pythonscript에서는 이 도구가 준비되지 않아 None이다. 함수뿐이라 직접 만들어 써도 같다
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem) or unreal.new_object(unreal.StaticMeshEditorSubsystem)
    for f in sorted(os.listdir(source)):
        if not f.endswith(".glb"):
            continue
        dest = target + f[:-4]
        if LIB.does_directory_exist(dest):
            LIB.delete_directory(dest)
        assets = bring(os.path.join(source, f), dest)
        found = [p for p in assets if kind(p) == "StaticMesh"]
        if len(found) != 1:
            raise RuntimeError("배경 %s: 모형 %d개" % (f, len(found)))
        mesh = unreal.load_asset(found[0])
        # 가져오면 Nanite가 켜지는데, DX11에서는 단순하게 줄인 대체 모형이 그려져 등롱과 문살이 뭉개진다
        nano = mesh.get_editor_property("nanite_settings")
        nano.set_editor_property("enabled", False)
        mesh.set_editor_property("nanite_settings", nano)
        opt = sub.get_lod_build_settings(mesh, 0)
        for k, v in (("use_full_precision_u_vs", True), ("generate_lightmap_u_vs", False), ("recompute_normals", False), ("recompute_tangents", False), ("remove_degenerates", False)):
            opt.set_editor_property(k, v)
        sub.set_lod_build_settings(mesh, 0, opt)
        slots = mesh.get_editor_property("static_materials")
        names = []
        for i in range(len(slots)):
            s = slots[i]
            names.append(str(s.get_editor_property("material_slot_name")))
            s.set_editor_property("material_interface", mat)
            slots[i] = s
        mesh.set_editor_property("static_materials", slots)
        LIB.save_loaded_asset(mesh)
        for p in assets:
            if kind(p).startswith("Material"):
                LIB.delete_asset(p)
        if sub.get_num_uv_channels(mesh, 0) < 3:
            raise RuntimeError("배경 %s: 좌표가 %d벌뿐" % (f, sub.get_num_uv_channels(mesh, 0)))
        box = mesh.get_bounding_box()
        unreal.log("INN world %s 재질 %d %s ~ %s %s" % (f, len(names), box.min, box.max, " ".join(names)))


def main():
    if os.path.exists(DONE):
        os.remove(DONE)
    places()
    world()
    models(WORLD, "/Game/Inn/World/", unreal.load_asset("/Game/Inn/Materials/M_World"))
    dark = night()
    models(os.path.join(RAW, "night"), "/Game/Inn/Night/", dark)
    for f in sorted(os.listdir(os.path.join(RAW, "night"))):
        if f.endswith(".png"):
            bring(os.path.join(RAW, "night", f), "/Game/Inn/Night/Tex")
            tex = unreal.load_asset("/Game/Inn/Night/Tex/" + f[:-4])
            tex.set_editor_property("srgb", True)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_BC7)
            tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
            LIB.save_loaded_asset(tex)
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
        tex.set_editor_property("srgb", not f.startswith("Shade"))   # 웹판의 발밑 그늘은 색 공간 표시가 없는 그림이라 값을 그대로 쓴다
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
