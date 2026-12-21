$ErrorActionPreference = 'Stop'
try {
    $health = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/health' -TimeoutSec 3
} catch {
    Write-Host 'Genshin Team Lab is not responding on port 8000. No process was stopped.'
    exit 0
}
if ($health.application -ne 'Genshin Team Lab') {
    throw 'Port 8000 belongs to another application. No process was stopped.'
}
$listeners = @(Get-NetTCPConnection -LocalAddress '127.0.0.1' -LocalPort 8000 -State Listen)
if ($listeners.Count -ne 1) { throw 'Could not identify a single local Team Lab server. No process was stopped.' }
Stop-Process -Id $listeners[0].OwningProcess
Write-Host 'Genshin Team Lab stopped. Double-click launch.cmd to start it again.'
