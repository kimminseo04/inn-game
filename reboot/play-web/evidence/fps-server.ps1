# FPS 측정용 작은 서버 (Windows PowerShell, 설치 필요 없음)
# 사용: powershell -ExecutionPolicy Bypass -File reboot\play-web\evidence\fps-server.ps1
# 그다음 Edge/Chrome으로 http://localhost:8780/evidence/fps.html 을 열고 창을 최대화한 채 기다린다(약 2분).
# 결과는 reboot\play-web\evidence\fps-result.jsonl 에 한 줄씩 쌓이고, 끝나면 서버가 스스로 멈춘다.
$root = Split-Path -Parent $PSScriptRoot
$out = Join-Path $PSScriptRoot 'fps-result.jsonl'
Remove-Item $out -ErrorAction SilentlyContinue
$types = @{ '.html'='text/html; charset=utf-8'; '.js'='text/javascript'; '.mjs'='text/javascript'; '.glb'='model/gltf-binary'; '.json'='application/json'; '.png'='image/png'; '.jpg'='image/jpeg'; '.wasm'='application/wasm' }
$l = New-Object System.Net.HttpListener; $l.Prefixes.Add('http://localhost:8780/'); $l.Start()
Write-Host "serving $root on http://localhost:8780/"
$done = $false
while (-not $done) {
  $c = $l.GetContext(); $q = $c.Request; $s = $c.Response
  if ($q.HttpMethod -eq 'POST') {
    $body = (New-Object IO.StreamReader($q.InputStream, [Text.Encoding]::UTF8)).ReadToEnd()
    Add-Content -Path $out -Value $body -Encoding UTF8; Write-Host $body
    if ($body -match '"done":true') { $done = $true }
    $s.StatusCode = 204; $s.Close(); continue
  }
  $rel = [Uri]::UnescapeDataString($q.Url.AbsolutePath.TrimStart('/')) -replace '/', '\'
  $f = Join-Path $root $rel
  if ((Test-Path $f -PathType Leaf) -and ([IO.Path]::GetFullPath($f)).StartsWith([IO.Path]::GetFullPath($root))) {
    $b = [IO.File]::ReadAllBytes($f); $e = [IO.Path]::GetExtension($f).ToLower()
    if ($types[$e]) { $s.ContentType = $types[$e] }
    $s.ContentLength64 = $b.Length; $s.OutputStream.Write($b, 0, $b.Length)
  } else { $s.StatusCode = 404 }
  $s.Close()
}
$l.Stop()
