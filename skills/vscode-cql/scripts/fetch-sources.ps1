<#
.SYNOPSIS
Cache the source repositories this skill cites, at their pinned refs (Windows equivalent of
fetch-sources.sh).

.DESCRIPTION
Caches the source repositories this skill cites, at their pinned refs, for
scripts/lint_skill_vscql.py and scripts/check_release.py, in VSCQL_SKILL_CACHE (default
~/.cache/vscode-cql-skill). Blobless clones: file contents are fetched only when a citation is
checked. Does the same as fetch-sources.sh.

The skill itself doesn't need these: every citation can be read on GitHub (see
resources/SOURCES.md). This is for maintainers.

Needs: Windows PowerShell 5.1 or PowerShell 7+, git, and network access to GitHub.
To re-pin, change the refs below, in fetch-sources.sh and in resources/SOURCES.md.

.EXAMPLE
powershell -ExecutionPolicy Bypass -File scripts/fetch-sources.ps1
#>
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$CacheDir = if ($env:VSCQL_SKILL_CACHE) { $env:VSCQL_SKILL_CACHE } else { Join-Path (Join-Path $HOME '.cache') 'vscode-cql-skill' }

# id | owner/repo | ref | cache name
$Repos = @(
    'VSCQL-1.0.0|cqframework/vscode-cql|v1.0.0|vscode-cql'
    'CQLLS-5.0.0|cqframework/cql-language-server|v5.0.0|cql-language-server'
    'WIKI-c9e1023|cqframework/vscode-cql.wiki|c9e1023710ba39d65b3750d8e79e19814bdf30d7|vscode-cql.wiki'
)

# Run git; fail if it exits non-zero. The local 'Continue' stops Windows PowerShell 5.1 from
# treating git's stderr output as a terminating error when output is redirected.
function Invoke-Git([string[]]$GitArgs) {
    $ErrorActionPreference = 'Continue'
    & git @GitArgs
    if ($LASTEXITCODE -ne 0) { throw "git $($GitArgs -join ' ') failed with exit code $LASTEXITCODE" }
}

try {
    if (-not (Get-Command -Name 'git' -CommandType Application -ErrorAction SilentlyContinue)) {
        throw 'git was not found on PATH. Install Git for Windows from https://git-scm.com/download/win (Git Bash is not needed).'
    }
    [void][IO.Directory]::CreateDirectory($CacheDir)
    foreach ($entry in $Repos) {
        $id, $repo, $ref, $name = $entry -split '\|'
        $dir = Join-Path $CacheDir "$name.git"
        Write-Host "Caching $repo@$ref ($id) in $dir"
        if (-not (Test-Path -LiteralPath $dir -PathType Container)) {
            Invoke-Git @('init', '-q', '--bare', $dir)
            Invoke-Git @('-C', $dir, 'remote', 'add', 'origin', "https://github.com/$repo.git")
        }
        if ($ref -cmatch '^[0-9a-f]{40}$') {
            Invoke-Git @('-C', $dir, 'fetch', '-q', '--filter=blob:none', 'origin', $ref)
            Invoke-Git @('-C', $dir, 'tag', '-f', 'pinned', $ref) | Out-Null
        } else {
            Invoke-Git @('-C', $dir, 'fetch', '-q', '--depth', '1', '--filter=blob:none', 'origin', "refs/tags/${ref}:refs/tags/$ref")
        }
    }
    Write-Host 'Done.'
} catch {
    [Console]::Error.WriteLine("$(Split-Path -Leaf $PSCommandPath): $($_.Exception.Message)")
    exit 1
}
