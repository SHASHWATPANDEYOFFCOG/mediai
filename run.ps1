# ─────────────────────────────────────────────────────────────────────────────
# MediAI one-command launcher.  Run from the project root:   .\run.ps1
# (or double-click run.bat)
#
# - Starts the web app (http://localhost:3000) in its own minimized window.
# - Runs the backend (http://127.0.0.1:8077) in THIS window and AUTO-RESTARTS it
#   if it ever crashes. Keep this window open. Press Ctrl+C to stop the backend.
# - Opens your browser automatically.
# ─────────────────────────────────────────────────────────────────────────────
$root = $PSScriptRoot
$backend = Join-Path $root "backend"
$frontend = Join-Path $root "frontend"
$py = Join-Path $backend ".venv\Scripts\python.exe"

Write-Host "Stopping any previous MediAI servers..." -ForegroundColor DarkGray
# Free port 8077 (old backend)
$old = (Get-NetTCPConnection -LocalPort 8077 -State Listen -ErrorAction SilentlyContinue).OwningProcess
if ($old) { $old | ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue } }
# Stop an old Next dev/prod server (NOT your other Node apps)
Get-CimInstance Win32_Process -Filter "Name='node.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -like "*next*start*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 2

Write-Host "Starting the web app (http://localhost:3000)..." -ForegroundColor Cyan
if (-not (Test-Path (Join-Path $frontend ".next"))) {
    Write-Host "  (first run: building the web app once, please wait...)" -ForegroundColor Yellow
    Start-Process -FilePath "node" -ArgumentList "node_modules/next/dist/bin/next", "build" `
        -WorkingDirectory $frontend -Wait
}
Start-Process -FilePath "node" -ArgumentList "node_modules/next/dist/bin/next", "start", "-p", "3000" `
    -WorkingDirectory $frontend -WindowStyle Minimized

# Open the browser once things are warming up (runs in the background).
Start-Job -ScriptBlock { Start-Sleep -Seconds 12; Start-Process "http://localhost:3000" } | Out-Null

Write-Host ""
Write-Host "  Web  -> http://localhost:3000" -ForegroundColor Green
Write-Host "  API  -> http://127.0.0.1:8077/docs" -ForegroundColor Green
Write-Host "  This window is the backend supervisor (auto-restarts). Ctrl+C to stop.`n" -ForegroundColor DarkGray

# Backend auto-restart loop, foreground in this window.
Set-Location $backend
while ($true) {
    Write-Host "[backend] starting on http://127.0.0.1:8077 ..." -ForegroundColor Cyan
    & $py -m uvicorn app.main:app --host 127.0.0.1 --port 8077
    Write-Host "[backend] stopped. Restarting in 2s (Ctrl+C to quit)." -ForegroundColor Yellow
    Start-Sleep -Seconds 2
}
