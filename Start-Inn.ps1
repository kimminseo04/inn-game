param([string]$EngineRoot = $env:UE_ROOT, [switch]$Package, [switch]$Check)
$ErrorActionPreference = 'Stop'
$project = Join-Path $PSScriptRoot 'InnGame.uproject'
if (!$EngineRoot) {
    $EngineRoot = Get-ChildItem -Path @("$env:ProgramFiles\Epic Games\UE_5.*", "$env:USERPROFILE\Epic Games\UE_5.*") -Directory -ErrorAction SilentlyContinue |
        Where-Object {Test-Path (Join-Path $_.FullName 'Engine\Binaries\Win64\UnrealEditor.exe')} |
        Sort-Object { [version]$_.Name.Substring(3) } -Descending |
        Select-Object -First 1 -ExpandProperty FullName
}
if (!$EngineRoot) {throw 'UE5 not found. Set UE_ROOT to the installed Unreal Engine 5 directory.'}
$editor = Join-Path $EngineRoot 'Engine\Binaries\Win64\UnrealEditor.exe'
$build = Join-Path $EngineRoot 'Engine\Build\BatchFiles\Build.bat'
$uat = Join-Path $EngineRoot 'Engine\Build\BatchFiles\RunUAT.bat'
foreach ($file in @($editor,$build,$uat,$project)) { if (!(Test-Path -LiteralPath $file)) {throw "Missing $file"} }
if ($Check) { Write-Output "UE5 tools found in $EngineRoot"; return }
New-Item -ItemType Directory -Path (Join-Path $PSScriptRoot 'Content') -Force | Out-Null
& $build InnGameEditor Win64 Development "-Project=$project" -WaitMutex
if ($LASTEXITCODE -ne 0) {throw "Editor build failed ($LASTEXITCODE)"}
if ($Package) {
    & $uat BuildCookRun "-project=$project" -noP4 -platform=Win64 -clientconfig=Development -build -cook -map=/Engine/Maps/Entry -stage -pak -archive "-archivedirectory=$PSScriptRoot\Builds\Win64"
    if ($LASTEXITCODE -ne 0) {throw "Packaging failed ($LASTEXITCODE)"}
} else {
    & $editor $project /Engine/Maps/Entry -game -windowed -ResX=1600 -ResY=900 -log
}
