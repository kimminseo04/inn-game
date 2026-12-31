# 천등여관 언리얼판: 빌드 → 재료 가져오기(바뀌었을 때만) → 실행
#   .\Build-Inn.ps1            빌드하고 게임 실행
#   .\Build-Inn.ps1 -NoRun     빌드와 가져오기만
#   .\Build-Inn.ps1 -Import    재료를 강제로 다시 가져오기
#   .\Build-Inn.ps1 -Package   에디터 없이 도는 실행 파일을 Dist\에 만들기
param([switch]$NoRun, [switch]$Import, [switch]$Package, [string]$Config = "Shipping", [string]$Engine = $env:UE_ROOT)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$project = Join-Path $root 'InnGame.uproject'
if (!$Engine) {
    $Engine = @("$env:USERPROFILE\Epic Games\UE_5.9", "$env:ProgramFiles\Epic Games\UE_5.9") | Where-Object { Test-Path "$_\Engine\Build\BatchFiles\Build.bat" } | Select-Object -First 1
}
if (!$Engine) { throw 'UE 5.9를 찾지 못했어요. UE_ROOT에 설치 폴더를 적어 주세요.' }

& "$Engine\Engine\Build\BatchFiles\Build.bat" InnGameEditor Win64 Development "-Project=$project" -WaitMutex -NoHotReload
if ($LASTEXITCODE) { throw "빌드 실패 ($LASTEXITCODE)" }

New-Item -ItemType Directory -Force "$root\Content\Fonts", "$root\Content\Motion", "$root\Content\World", "$root\Saved" | Out-Null
Copy-Item "$root\RawAssets\fonts\*" "$root\Content\Fonts" -Force
Copy-Item "$root\RawAssets\motion\motion.bin" "$root\Content\Motion" -Force
Copy-Item "$root\RawAssets\world\world.json" "$root\Content\World" -Force

$files = Get-ChildItem "$root\RawAssets\meshes", "$root\RawAssets\textures", "$root\RawAssets\world", "$root\tools\unreal\world\world.hlsl", "$root\tools\unreal\world\water.hlsl", "$root\tools\unreal\world\skin.hlsl", "$root\tools\unreal\world\screen.hlsl", "$root\tools\unreal\world\wound.hlsl", "$root\tools\unreal\wounds.json", "$root\tools\unreal\world\rot.hlsl", "$root\tools\unreal\night.json", "$root\RawAssets\night", "$root\reboot\play-web\cast", "$root\RawAssets\cast_lod", "$root\tools\unreal\import_assets.py", "$root\tools\unreal\merge_cast.py" -Recurse -File | Sort-Object FullName
$stamp = ($files | ForEach-Object { (Get-FileHash $_.FullName -Algorithm SHA1).Hash }) -join ''
$stampFile = "$root\Saved\InnImport.stamp"
$done = "$root\Saved\InnImport.txt"
if ($Import -or !(Test-Path $done) -or !(Test-Path $stampFile) -or (Get-Content $stampFile -Raw).Trim() -ne $stamp) {
    Remove-Item $done -ErrorAction SilentlyContinue
    & "$Engine\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" $project -run=pythonscript "-script=$root\tools\unreal\import_assets.py" -AllowCommandletRendering -unattended -nosplash -stdout | Select-String 'INN |Error:'
    if (!(Test-Path $done)) { throw '재료 가져오기 실패. Saved\Logs\InnGame.log를 보세요.' }
    Set-Content $stampFile $stamp
}

if ($Package) {
    & "$Engine\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=$project" -noP4 -platform=Win64 "-clientconfig=$Config" -build -cook -stage -pak -archive "-archivedirectory=$root\Dist" -unattended
    if ($LASTEXITCODE) { throw "실행 파일 만들기 실패 ($LASTEXITCODE)" }
}
if (!$NoRun -and !$Package) { Start-Process "$Engine\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList "`"$project`" -game -nosplash" }
