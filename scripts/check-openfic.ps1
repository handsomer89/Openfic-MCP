[CmdletBinding()]
param(
    [string]$BaseUrl = $(if ($env:OPENFIC_BASE_URL) { $env:OPENFIC_BASE_URL } else { "http://127.0.0.1:8000" }),
    [string]$ApiPrefix = $(if ($env:OPENFIC_API_PREFIX) { $env:OPENFIC_API_PREFIX } else { "/api/v1" })
)

$base = $BaseUrl.TrimEnd('/')
$prefix = '/' + $ApiPrefix.Trim('/')
$healthUri = "$base$prefix/health"

try {
    $health = Invoke-RestMethod -Uri $healthUri -Method Get -Headers @{ Accept = "application/json" } -TimeoutSec 5
    Write-Output ("OpenFic is reachable at {0}" -f $healthUri)
    $health | ConvertTo-Json -Depth 8
} catch {
    Write-Error ("OpenFic health check failed at {0}: {1}" -f $healthUri, $_.Exception.Message)
    exit 1
}
