$envFile = Join-Path $PSScriptRoot 'mcp.env'
if (-not (Test-Path -LiteralPath $envFile)) {
    throw 'Create mcp.env in the project root with a DATABASE_URI entry.'
}

$entry = @(Get-Content -LiteralPath $envFile | Where-Object { $_ -match '^DATABASE_URI=' })
if ($entry.Count -ne 1 -or $entry[0].Length -eq 'DATABASE_URI='.Length) {
    throw 'mcp.env must contain exactly one non-empty DATABASE_URI entry.'
}

$previousUri = $env:DATABASE_URI
try {
    $env:DATABASE_URI = $entry[0].Substring('DATABASE_URI='.Length)
    & codex -C $PSScriptRoot @args
} finally {
    $env:DATABASE_URI = $previousUri
}
