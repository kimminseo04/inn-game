# UE 에디터 파이썬: game/assets/models/*.glb(원화 기반 Blender 모델)를 /Game/Models 로 가져온다.
# 실행: UnrealEditor-Cmd.exe InnGame.uproject -run=pythonscript -script="Tools/ue/import_models.py"
import os, unreal
root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
src = os.path.join(root, "game", "assets", "models")
at = unreal.AssetToolsHelpers.get_asset_tools()
lib = unreal.EditorAssetLibrary
for f in sorted(os.listdir(src)):
    if not f.endswith(".glb"):
        continue
    name = f[:-4]
    folder = "/Game/Models/" + name + "_src"
    t = unreal.AssetImportTask()
    t.filename = os.path.join(src, f)
    t.destination_path = folder
    t.automated = True
    t.replace_existing = True
    t.save = True
    at.import_asset_tasks([t])
    meshes = [p for p in lib.list_assets(folder, recursive=True)
              if lib.find_asset_data(p).asset_class_path.asset_name == "StaticMesh"]
    target = "/Game/Models/" + name
    if lib.does_asset_exist(target):
        lib.delete_asset(target)
    if meshes:
        lib.rename_asset(meshes[0], target)
    unreal.log("inn import %s -> %s (%d meshes)" % (f, target, len(meshes)))
lib.save_directory("/Game/Models")
