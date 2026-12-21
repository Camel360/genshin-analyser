$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$taskTemp = Join-Path $PSScriptRoot '.tmp'
New-Item -ItemType Directory -Force -Path $taskTemp | Out-Null
$env:TEMP = $taskTemp
$env:TMP = $taskTemp
$projectPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $projectPython)) {
    $pythonCandidates = @()
    if ($env:GENSHIN_PYTHON) { $pythonCandidates += $env:GENSHIN_PYTHON }
    $pythonCandidates += 'python', 'py'
    $pythonCandidates += (Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe')
    $pythonFound = $false
    foreach ($candidate in $pythonCandidates) {
        try {
            & $candidate -c "import sys; sys.exit(0 if sys.version_info >= (3,12) else 1)" 2>$null
            if ($LASTEXITCODE -eq 0) {
                & $candidate -m venv .venv
                if ($LASTEXITCODE -ne 0) { throw 'Could not create virtual environment.' }
                $pythonFound = $true
                break
            }
        } catch { continue }
    }
    if (-not $pythonFound) { throw 'Python 3.12+ was not found. Install Python or set GENSHIN_PYTHON to an existing executable.' }
}
& $projectPython -m ensurepip --upgrade
if ($LASTEXITCODE -ne 0) { throw 'Unable to initialize pip.' }
& $projectPython -m pip install --upgrade pip==26.2.1
if ($LASTEXITCODE -ne 0) { throw 'Unable to update the project package installer.' }
& $projectPython -m pip install -r requirements-lock.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency setup failed. Check your internet connection and retry.' }
Write-Host 'Genshin Team Lab is ready.'
