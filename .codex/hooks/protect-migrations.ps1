$ErrorActionPreference = 'Stop'
$hookInput = [Console]::In.ReadToEnd() | ConvertFrom-Json
$root = (git rev-parse --show-toplevel).Trim()
$migrationRoot = [IO.Path]::GetFullPath((Join-Path $root 'backend/migrations')) + [IO.Path]::DirectorySeparatorChar

foreach ($line in ($hookInput.tool_input.command -split "`n")) {
    if ($line -notmatch '^\*\*\* (Add File|Update File|Delete File|Move to): (.+)\r?$') {
        continue
    }

    $requestedPath = $Matches[2].TrimEnd("`r")
    if (-not [IO.Path]::IsPathRooted($requestedPath)) {
        $requestedPath = Join-Path $root $requestedPath
    }
    $path = [IO.Path]::GetFullPath($requestedPath)
    if (-not $path.StartsWith($migrationRoot, [StringComparison]::OrdinalIgnoreCase)) {
        continue
    }

    $relativePath = $path.Substring($root.Length + 1).Replace('\', '/')
    $ErrorActionPreference = 'Continue'
    git -C $root cat-file -e "HEAD:$relativePath" 2>$null
    $ErrorActionPreference = 'Stop'
    if ($LASTEXITCODE -eq 0) {
        @{ hookSpecificOutput = @{
            hookEventName = 'PreToolUse'
            permissionDecision = 'deny'
            permissionDecisionReason = "Committed migration cannot be changed or deleted: $relativePath"
        } } | ConvertTo-Json -Compress
        exit 0
    }
}
