[CmdletBinding()]
param(
    [switch]$SkipHealthCheck
)

$projectRoot = Split-Path -Parent $PSScriptRoot

if (-not $SkipHealthCheck) {
    & (Join-Path $PSScriptRoot "check-openfic.ps1")
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Push-Location $projectRoot
try {
    uv run pytest tests/unit tests/contract
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
