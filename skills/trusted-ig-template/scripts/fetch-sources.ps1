<#
.SYNOPSIS
Cache the source repositories this skill cites, at their pinned commits (Windows equivalent of
fetch-sources.sh).

.DESCRIPTION
Caches the source repositories this skill cites, at their pinned commits, for
scripts/lint_skill_trusted_ig_template.py and scripts/check_release.py, in TRUSTED_IG_TEMPLATE_SKILL_CACHE (default
~/.cache/trusted-ig-template-skill). Blobless clones: file contents are fetched only when a citation is
checked. Does the same as fetch-sources.sh.

The skill itself doesn't need them: every citation can be read on GitHub (see
resources/SOURCES.md). This is for maintainers.

Needs: Windows PowerShell 5.1 or PowerShell 7+, git, and network access to GitHub.
To re-pin, change the commits below, in fetch-sources.sh, in resources/SOURCES.md and in
scripts/lint_skill_trusted_ig_template.py.

.EXAMPLE
powershell -ExecutionPolicy Bypass -File scripts/fetch-sources.ps1
#>
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$CacheDir = if ($env:TRUSTED_IG_TEMPLATE_SKILL_CACHE) { $env:TRUSTED_IG_TEMPLATE_SKILL_CACHE } else { Join-Path (Join-Path $HOME '.cache') 'trusted-ig-template-skill' }

# id | owner/repo | commit | cache name
$Repos = @(
    'BASE2-1.1.1|HL7/ig-template-base2|7d3008570cb5800a8031b9ad07dd2dfbffa3694b|ig-template-base2'
    'PUB-3.0.11|HL7/fhir-ig-publisher|faaea65c941abc676b68465bc5db342baadbfffd|fhir-ig-publisher'
    'CORE-7.0.10|hapifhir/org.hl7.fhir.core|a483447cc40ff9885e59bd722821929f173ecec9|org.hl7.fhir.core'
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
