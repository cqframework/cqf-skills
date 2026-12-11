<#
.SYNOPSIS
Cache the source repository this skill cites, at its pinned commit (Windows equivalent of
fetch-sources.sh).

.DESCRIPTION
Caches the source repository this skill cites, at its pinned commit, for
scripts/lint_skill_questionnaire.py and scripts/check_release.py, in QUESTIONNAIRE_SKILL_CACHE (default
~/.cache/questionnaire-skill). Blobless clones: file contents are fetched only when a citation is
checked. Does the same as fetch-sources.sh.

The skill itself doesn't need it: every citation can be read on GitHub (see
resources/SOURCES.md). This is for maintainers.

Needs: Windows PowerShell 5.1 or PowerShell 7+, git, and network access to GitHub.
To re-pin, change the commit below, in fetch-sources.sh and in resources/SOURCES.md.

.EXAMPLE
powershell -ExecutionPolicy Bypass -File scripts/fetch-sources.ps1
#>
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$CacheDir = if ($env:QUESTIONNAIRE_SKILL_CACHE) { $env:QUESTIONNAIRE_SKILL_CACHE } else { Join-Path (Join-Path $HOME '.cache') 'questionnaire-skill' }

# id | owner/repo | commit | cache name
$Repos = @(
    'CR-4.13.0|cqframework/clinical-reasoning|ccba474a2fba73329353b41d270f9d0001d6cb52|clinical-reasoning'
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
        Invoke-Git @('-C', $dir, 'fetch', '-q', '--filter=blob:none', 'origin', $ref)
        Invoke-Git @('-C', $dir, 'tag', '-f', 'pinned', $ref) | Out-Null
    }
    Write-Host 'Done.'
} catch {
    [Console]::Error.WriteLine("$(Split-Path -Leaf $PSCommandPath): $($_.Exception.Message)")
    exit 1
}
