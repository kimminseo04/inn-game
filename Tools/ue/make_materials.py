# UE 에디터 파이썬: RawTextures/<이름>/ 의 실사 CC0 텍스처(Poly Haven)로 실사 재질을 만든다.
# 폴더 안 파일: *diff*.jpg(색), *nor_dx*.jpg(노멀), *rough*.jpg(거칠기). 결과: /Game/Materials/MI_<이름>
# 실행: UnrealEditor-Cmd.exe InnGame.uproject -run=pythonscript -AllowCommandletRendering -script="Tools/ue/make_materials.py"
import os, unreal
root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
raw = os.path.join(root, "RawTextures")
at = unreal.AssetToolsHelpers.get_asset_tools()
lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
# 벽지: 진한 빨강을 누르고 무늬가 보이게 (GPT 피드백: 붉은 잔무늬 벽지)
TINT = {"Wallpaper": unreal.LinearColor(0.55, 0.36, 0.32, 1)}
TILE = {"Wallpaper": 30.0, "Frame": 120.0, "Cedar": 120.0, "Honey": 120.0, "Rock": 160.0, "Plum": 80.0, "Brass": 60.0}
METAL = {"Brass"}

def imp(path, dest):
    t = unreal.AssetImportTask(); t.filename = path; t.destination_path = dest
    t.automated = True; t.replace_existing = True; t.save = True
    at.import_asset_tasks([t])
    name = os.path.splitext(os.path.basename(path))[0]
    return unreal.load_asset(dest + "/" + name)

def master():
    path = "/Game/Materials/M_InnPBR"
    if lib.does_asset_exist(path):
        m = unreal.load_asset(path)
        mel.delete_all_material_expressions(m)   # 다시 만든다 (파일은 지우지 않음)
    else:
        m = at.create_asset("M_InnPBR", "/Game/Materials", unreal.Material, unreal.MaterialFactoryNew())
    wat = unreal.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedTexture")
    wan = unreal.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedNormal")
    size = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -900, 0)
    size.set_editor_property("parameter_name", "Tile"); size.set_editor_property("default_value", 120.0)
    def tex(name, y, normal=False):
        o = mel.create_material_expression(m, unreal.MaterialExpressionTextureObjectParameter, -900, y)
        o.set_editor_property("parameter_name", name)
        if normal:
            o.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
            o.set_editor_property("texture", unreal.load_asset("/Engine/EngineMaterials/DefaultNormal"))
        else:
            o.set_editor_property("texture", unreal.load_asset("/Engine/EngineResources/DefaultTexture"))
        f = mel.create_material_expression(m, unreal.MaterialExpressionMaterialFunctionCall, -500, y)
        f.set_editor_property("material_function", wan if normal else wat)
        mel.connect_material_expressions(o, "", f, "TextureObject")
        mel.connect_material_expressions(size, "", f, "TextureSize")
        return f
    c = tex("Color", -300); n = tex("Normal", 0, True); r = tex("Rough", 300)
    tint = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -500, -500)
    tint.set_editor_property("parameter_name", "Tint"); tint.set_editor_property("default_value", unreal.LinearColor(1, 1, 1, 1))
    mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -200, -300)
    mel.connect_material_expressions(c, "XYZ Texture", mul, "A"); mel.connect_material_expressions(tint, "", mul, "B")
    mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(n, "XYZ Texture", unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(r, "XYZ Texture", unreal.MaterialProperty.MP_ROUGHNESS)
    met = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -500, 600)
    met.set_editor_property("parameter_name", "Metal")
    mel.connect_material_property(met, "", unreal.MaterialProperty.MP_METALLIC)
    m.set_editor_property("used_with_instanced_static_meshes", True)
    mel.recompile_material(m); lib.save_asset(path)
    return m

def plain():
    # 색 파라미터만 있는 기본 재질: 물·놋쇠·천 같은 작은 소품의 체크무늬를 없앤다
    path = "/Game/Materials/M_InnColor"
    if lib.does_asset_exist(path):
        m = unreal.load_asset(path); mel.delete_all_material_expressions(m)
    else:
        m = at.create_asset("M_InnColor", "/Game/Materials", unreal.Material, unreal.MaterialFactoryNew())
    c = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -400, 0)
    c.set_editor_property("parameter_name", "Color")
    c.set_editor_property("default_value", unreal.LinearColor(0.5, 0.4, 0.3, 1))
    r = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 200)
    r.set_editor_property("r", 0.55)
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    m.set_editor_property("used_with_instanced_static_meshes", True)
    mel.recompile_material(m); lib.save_asset(path)

plain()
if os.path.isdir(raw):
    base = master()
    for name in sorted(os.listdir(raw)):
        d = os.path.join(raw, name)
        if not os.path.isdir(d):
            continue
        files = os.listdir(d)
        pick = lambda k: next((os.path.join(d, f) for f in files if k in f.lower()), None)
        col, nor, rou = pick("diff"), pick("nor_dx"), pick("rough")
        if not col:
            continue
        dest = "/Game/Textures/" + name
        mp = "/Game/Materials/MI_" + name
        mi = unreal.load_asset(mp) if lib.does_asset_exist(mp) else at.create_asset("MI_" + name, "/Game/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, base)
        mel.set_material_instance_texture_parameter_value(mi, "Color", imp(col, dest))
        if nor:
            t = imp(nor, dest); t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            t.set_editor_property("srgb", False); mel.set_material_instance_texture_parameter_value(mi, "Normal", t)
        if rou:
            t = imp(rou, dest)   # 색 샘플러와 맞추려고 sRGB 유지
            mel.set_material_instance_texture_parameter_value(mi, "Rough", t)
        mel.set_material_instance_scalar_parameter_value(mi, "Tile", TILE.get(name, 120.0))
        mel.set_material_instance_vector_parameter_value(mi, "Tint", TINT.get(name, unreal.LinearColor(1, 1, 1, 1)))
        mel.set_material_instance_scalar_parameter_value(mi, "Metal", 1.0 if name in METAL else 0.0)
        lib.save_asset("/Game/Materials/MI_" + name)
        unreal.log("inn material MI_" + name)
