$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$frontendRoot = Join-Path $projectRoot "frontend"
$venvPython = Join-Path $projectRoot "venv\Scripts\python.exe"

Write-Host "Stopping stale project processes..."
$p = Get-CimInstance Win32_Process | Where-Object {
    $_.Name -eq 'python.exe' -and ($_.CommandLine -match 'backend.main:app' -or $_.CommandLine -match 'uvicorn')
}
if ($p) {
    $p | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
}

$n = Get-CimInstance Win32_Process | Where-Object {
    $_.Name -eq 'node.exe' -and ($_.CommandLine -match 'AiMl-Chatboat\\frontend' -or $_.CommandLine -match 'vite')
}
if ($n) {
    $n | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
}

Write-Host "Installing frontend dependencies..."
Set-Location $frontendRoot
npm install --no-fund --no-audit

Write-Host "Starting backend..."
Start-Process powershell -WorkingDirectory $projectRoot -ArgumentList '-NoExit','-Command',"& '$venvPython' -m uvicorn backend.main:app --host 0.0.0.0 --port 8000"

Write-Host "Starting frontend..."
Start-Process powershell -WorkingDirectory $frontendRoot -ArgumentList '-NoExit','-Command','npm run dev'

Write-Host "Project started."
Write-Host "Backend: http://localhost:8000"
Write-Host "Frontend: http://localhost:5173"
