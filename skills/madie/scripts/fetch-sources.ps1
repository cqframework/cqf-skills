<#
.SYNOPSIS
Cache the source repositories this skill cites, at their pinned commits (Windows equivalent of
fetch-sources.sh).

.DESCRIPTION
Caches the source repositories this skill cites, at their pinned commits, for
scripts/lint_skill_madie.py and scripts/check_release.py, in MADIE_SKILL_CACHE (default
~/.cache/madie-skill). Blobless clones: file contents are fetched only when a citation is
checked. Does the same as fetch-sources.sh.

The skill itself doesn't need these: every citation can be read on GitHub (see
resources/SOURCES.md). This is for maintainers.

Needs: Windows PowerShell 5.1 or PowerShell 7+, git, and network access to GitHub.
To re-pin, change the commits below, in fetch-sources.sh and in resources/SOURCES.md.

.EXAMPLE
powershell -ExecutionPolicy Bypass -File scripts/fetch-sources.ps1
#>
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$CacheDir = if ($env:MADIE_SKILL_CACHE) { $env:MADIE_SKILL_CACHE } else { Join-Path (Join-Path $HOME '.cache') 'madie-skill' }

# id | owner/repo | commit | cache name
$Repos = @(
    'MEASURE-18c8d4d|MeasureAuthoringTool/madie-measure|18c8d4db1cfe94730474daa425b11cd551cfecd9|madie-measure'
    'MSVC-251a73d|MeasureAuthoringTool/measure-service|251a73d9197a48dc1608acb418d4419cf9e548ac|measure-service'
    'FHIRSVC-51b9b37|MeasureAuthoringTool/madie-fhir-service|51b9b37ab5543ace25f0aae10211da966f18c456|madie-fhir-service'
    'PKGUTIL-dd71537|MeasureAuthoringTool/packaging-utility|dd71537d6eea7253fcd77444f86f2eec4970ebd1|packaging-utility'
    'JMODELS-49ffdec|MeasureAuthoringTool/madie-java-models|49ffdec50b29635bbe2e88a6a4fbbdd3c75f4af2|madie-java-models'
    'TSMODELS-960ea63|MeasureAuthoringTool/madie-models|960ea6339f0e00178d32c14684fa9e65bd26f589|madie-models'
    'EDITOR-e2635c7|MeasureAuthoringTool/madie-editor|e2635c76318164a282fcad7e8c204b4bbc7a822d|madie-editor'
    'VSCQL-855eac7|cqframework/vscode-cql|855eac7b5f21c788d0e0e856d741cadc35e6bda9|vscode-cql'
    'CQLLS-68e601f|cqframework/cql-language-server|68e601fa6b8ef7df99f8ef29b86d4464d94bd400|cql-language-server'
    'FQM-8f1038a|projecttacoma/fqm-execution|8f1038add3658f720b1b851100b50454e40a431d|fqm-execution'
    'CQLMCP-a2895f0|cqframework/cql-mcp|a2895f0ca2632845b305e70e274bce7c447cfbcf|cql-mcp'
    'CQLTESTS-5747d2b|cqframework/cql-tests|5747d2b72f29d733fbc114383c4a15a30999ffaf|cql-tests'
    'DQMCMS-757d7c6|cqframework/dqm-content-cms-2026|757d7c6fd01998287d622d03fb02e133c700e22a|dqm-content-cms-2026'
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
