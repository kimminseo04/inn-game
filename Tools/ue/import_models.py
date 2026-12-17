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
    if name.endswith("_rig"):
        # 뼈대 모델: /Game/Rigs/<name>/SK + 동작(Idle/Walk/Run/Greet/Talk)
        base = name[:-4]; folder = "/Game/Rigs/%s/_src" % base
        t = unreal.AssetImportTask(); t.filename = os.path.join(src, f); t.destination_path = folder
        t.automated = True; t.replace_existing = True; t.save = True
        at.import_asset_tasks([t])
        for p in lib.list_assets(folder, recursive=True):
            cls = str(lib.find_asset_data(p).asset_class_path.asset_name); leaf = p.split("/")[-1].split(".")[0]
            dest = None
            if cls == "SkeletalMesh": dest = "SK"
            elif cls == "AnimSequence":
                dest = next((a for a in ("Idle", "Walk", "Run", "Greet", "Talk") if a.lower() in leaf.lower()), None)
            if dest:
                target = "/Game/Rigs/%s/%s" % (base, dest)
                if lib.does_asset_exist(target): lib.delete_asset(target)
                lib.rename_asset(p, target)
            unreal.log("inn rig %s %s %s -> %s" % (base, cls, leaf, dest))
        continue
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
lib.save_directory("/Game/Rigs")
