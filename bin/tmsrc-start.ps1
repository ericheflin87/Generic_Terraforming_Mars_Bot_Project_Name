# Start the local Terraforming Mars server (same open-source code as terraforming-mars.herokuapp.com).
# Play at http://localhost:8765 . Games are saved under C:\tmsrc\db (LOCAL_FS_DB).
# One-time setup (in C:\tmsrc):  npm ci   then   npm run build
param([string]$Src = "C:\tmsrc", [int]$Port = 8765)
if (-not (Test-Path "$Src\build\src\server\server.js")) {
    Write-Host "Server isn't built yet. Run these once in $Src :  npm ci   then   npm run build"
    exit 1
}
New-Item -ItemType Directory -Force "$Src\db\files" | Out-Null  # the server won't create this itself
$env:HOST = "127.0.0.1"
$env:PORT = "$Port"
$env:LOCAL_FS_DB = "1"
Set-Location $Src
Write-Host "Terraforming Mars running at http://localhost:$Port  (Ctrl+C to stop)"
node build/src/server/server.js
