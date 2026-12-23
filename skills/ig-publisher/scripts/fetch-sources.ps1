<#
.SYNOPSIS
Download the pinned sources this skill cites into resources/sources/ (Windows equivalent of
fetch-sources.sh).

.DESCRIPTION
Downloads the pinned sources this skill cites and copies them, unmodified, under
resources/sources/. Also keeps shallow git clones of the cited source repos at their pinned refs
in a cache outside the skill (IGPUB_SKILL_CACHE, default ~/.cache/ig-publisher-skill), for
scripts/lint_skill_igpub.py. The output is the same as fetch-sources.sh's.

Nothing in resources/sources/ is hand-edited. Binary assets (images, jars, package indexes) are
skipped; every other file is copied byte for byte.

Needs: Windows PowerShell 5.1 or PowerShell 7+, git, and network access to packages.fhir.org and
GitHub. Uses the tar.exe built into Windows 10 1803+ and 11, or .NET if tar is missing.
To re-pin a source, edit the variables below and in fetch-sources.sh, re-run, then update
resources/SOURCES.md and re-run scripts/gen_ig_parameters.py.

Environment:
  HTTPS_PROXY        Proxy for downloads. pwsh 7 also reads HTTP_PROXY, ALL_PROXY and NO_PROXY;
                     both use the Windows system proxy when none is set.
  CQF_SKILLS_NO_TAR  Set to 1 to extract with .NET instead of tar (for testing the fallback).

.EXAMPLE
powershell -ExecutionPolicy Bypass -File scripts/fetch-sources.ps1
#>
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$PackagesUrl = 'https://packages.fhir.org'

# id | package | version | local folder
$Pkgs = @(
    'TOOLS-1.3.1|hl7.fhir.uv.tools|1.3.1|tools-1.3.1'
    'TPL-CQF-2.2.0|cqf.fhir.template|2.2.0|tpl-cqf-2.2.0'
    'TPL-BASE2-1.1.1|fhir2.base.template|1.1.1|tpl-base2-1.1.1'
    'TPL-BASE-1.0.0|fhir.base.template|1.0.0|tpl-base-1.0.0'
)

# id | owner/repo | ref | cache name
$Repos = @(
    'IGPUB-3.0.11|HL7/fhir-ig-publisher|3.0.11|fhir-ig-publisher'
    'CORE-7.0.10|hapifhir/org.hl7.fhir.core|7.0.10|org.hl7.fhir.core'
)

$IgpubRef = '3.0.11'
$IgpubDocs = @('README.md', 'documentation.md', 'multi-version-IGs.md', 'multi-lingual-IGs.md', 'hta-copyright-rules.md')

# The tools IG's narrative pages; the package holds only the resources. No release tag exists:
# dc094ca is "qa clean up + publication request" (2026-12-01), the head when the 1.3.1 package was built.
$ToolsSrcRef = 'dc094ca8b6f970489b597c654af2a1168b0aa026'

$SampleRef = '74c54cd5ffdf02b4ac96b32fb45ef1929bfc4963'
$SampleFiles = @(
    'ig.ini', 'README.md', 'package-list.json', '_genonce.sh', '_genonce.bat', '_updatePublisher.sh',
    'input/myig.xml', 'input/ignoreWarnings.txt', 'input/includes/menu.xml',
    'input/cql/cql-options.json', 'input/cql/example.cql', 'input/cql/notincluded.cql',
    'input/examples/Library-example.json'
)

# Text files only: the extensions worth reading. Everything else is skipped.
$TextPatterns = @('*.json', '*.ini', '*.md', '*.xml', '*.xslt', '*.txt', '*.html', '*.yml', '*.yaml',
    '*.css', '*.js', '*.liquid', '*.cql', '*.sh')

# --- Helpers (Windows PowerShell 5.1 and PowerShell 7+) ---

$script:OnWindows = [IO.Path]::DirectorySeparatorChar -eq '\'

if ($PSVersionTable.PSVersion.Major -lt 6) {
    # Windows PowerShell 5.1 may default to TLS 1.0; packages.fhir.org and GitHub need TLS 1.2.
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    # Authenticate to the system proxy as the signed-in user.
    if ([Net.WebRequest]::DefaultWebProxy) {
        [Net.WebRequest]::DefaultWebProxy.Credentials = [Net.CredentialCache]::DefaultNetworkCredentials
    }
}

function Write-Step([string]$Message) {
    Write-Host $Message
}

# Run a native command; fail if it exits non-zero. Its output passes through.
# The local 'Continue' stops Windows PowerShell 5.1 from treating a tool's stderr output
# (git progress, Java warnings) as a terminating error when output is redirected.
function Invoke-Native {
    param([Parameter(Mandatory)][string]$FilePath, [string[]]$ArgumentList = @())
    $ErrorActionPreference = 'Continue'
    & $FilePath @ArgumentList
    if ($LASTEXITCODE -ne 0) {
        throw ('{0} {1} failed with exit code {2}' -f $FilePath, ($ArgumentList -join ' '), $LASTEXITCODE)
    }
}

function Assert-Command([string]$Name, [string]$Hint) {
    if (-not (Get-Command -Name $Name -CommandType Application -ErrorAction SilentlyContinue)) {
        throw "$Name was not found on PATH. $Hint"
    }
}

# A fresh, empty folder under the system temp folder (like mktemp -d). Remove it with Remove-Tree.
function New-WorkDir {
    $dir = Join-Path ([IO.Path]::GetTempPath()) ('cqf-skills-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $dir | Out-Null
    return $dir
}

function Remove-Tree([string]$Path) {
    if ($Path -and (Test-Path -LiteralPath $Path)) {
        Remove-Item -LiteralPath $Path -Recurse -Force
    }
}

function New-Dir([string]$Path) {
    [void][IO.Directory]::CreateDirectory($Path)
}

# Write lines with LF endings and no BOM, as bash's echo does.
function Write-LfFile([string]$Path, [string[]]$Lines) {
    $text = -join ($Lines | ForEach-Object { $_ + "`n" })
    [IO.File]::WriteAllText($Path, $text, (New-Object Text.UTF8Encoding $false))
}

# Files directly in a folder matching a case-sensitive wildcard, skipping dot-files (like a bash glob),
# sorted by name.
function Get-GlobFiles([string]$Path, [string]$Pattern) {
    if (-not (Test-Path -LiteralPath $Path -PathType Container)) { return @() }
    return @(Get-ChildItem -LiteralPath $Path -File -Force |
        Where-Object { $_.Name -clike $Pattern -and -not $_.Name.StartsWith('.') } |
        Sort-Object -Property Name)
}

function Copy-FileTo([string]$Source, [string]$Destination) {
    [IO.File]::Copy($Source, $Destination, $true)
}

# Download a URL to a file (curl -sSfL). Follows redirects and fails on an HTTP error.
function Save-Url([string]$Url, [string]$OutFile) {
    $ProgressPreference = 'SilentlyContinue'   # the progress bar makes 5.1 downloads very slow
    $params = @{ Uri = $Url; OutFile = $OutFile; UseBasicParsing = $true }
    if ($PSVersionTable.PSVersion.Major -lt 6) {
        # 5.1 ignores proxy environment variables (pwsh 7 reads them itself); honour them as curl does.
        $proxy = @($env:HTTPS_PROXY, $env:https_proxy, $env:ALL_PROXY, $env:all_proxy) |
            Where-Object { $_ } | Select-Object -First 1
        if ($proxy) {
            $params.Proxy = $proxy
            $params.ProxyUseDefaultCredentials = $true
        }
    }
    try {
        Invoke-WebRequest @params
    } catch {
        throw "Download failed: $Url`n$($_.Exception.Message)"
    }
}

function Get-TarCommand {
    if ($env:CQF_SKILLS_NO_TAR -eq '1') { return $null }
    if ($script:OnWindows) {
        # Only the bsdtar built into Windows 10 1803+ and 11: a GNU tar from Git or MSYS on PATH
        # reads C:\... as a remote host.
        $tar = Join-Path $env:SystemRoot (Join-Path 'System32' 'tar.exe')
        if (Test-Path -LiteralPath $tar -PathType Leaf) { return $tar }
        return $null
    }
    $cmd = Get-Command -Name 'tar' -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($cmd) { return $cmd.Path }
    return $null
}

# Extract a .tgz into Destination (tar -xzf ARCHIVE -C DEST [--strip-components=N]).
function Expand-Tgz {
    param([string]$Archive, [string]$Destination, [int]$StripComponents = 0)
    New-Dir $Destination
    $tar = Get-TarCommand
    if ($tar) {
        $tarArgs = @('-xzf', $Archive, '-C', $Destination)
        if ($StripComponents -gt 0) { $tarArgs += "--strip-components=$StripComponents" }
        Invoke-Native -FilePath $tar -ArgumentList $tarArgs
    } else {
        Expand-TgzDotNet -Archive $Archive -Destination $Destination -StripComponents $StripComponents
    }
}

function Read-Block([IO.Stream]$Stream, [byte[]]$Buffer, [int]$Count) {
    $read = 0
    while ($read -lt $Count) {
        $n = $Stream.Read($Buffer, $read, $Count - $read)
        if ($n -le 0) { break }
        $read += $n
    }
    return $read
}

function Get-TarString([byte[]]$Header, [int]$Offset, [int]$Length) {
    $end = $Offset
    while ($end -lt $Offset + $Length -and $Header[$end] -ne 0) { $end++ }
    return [Text.Encoding]::UTF8.GetString($Header, $Offset, $end - $Offset)
}

# Copy (or, with no Target, skip) Size bytes of entry data, then the padding to the next block.
function Read-TarData([IO.Stream]$Stream, [long]$Size, [IO.Stream]$Target) {
    $buffer = New-Object byte[] 65536
    $left = $Size
    while ($left -gt 0) {
        $want = [int][Math]::Min([long]$buffer.Length, $left)
        $n = Read-Block $Stream $buffer $want
        if ($n -lt $want) { throw 'Unexpected end of archive' }
        if ($Target) { $Target.Write($buffer, 0, $n) }
        $left -= $n
    }
    $pad = [int]((512 - ($Size % 512)) % 512)
    if ($pad -gt 0 -and (Read-Block $Stream $buffer $pad) -lt $pad) { throw 'Unexpected end of archive' }
}

# Fallback when tar isn't available: gzip with System.IO.Compression, tar (ustar, pax and GNU long
# names) parsed here. Regular files and directories only; links are skipped with a warning.
# Reads single-member gzip only (as FHIR packages and GitHub tarballs are): 5.1's GZipStream stops
# at the end of the first member.
function Expand-TgzDotNet {
    param([string]$Archive, [string]$Destination, [int]$StripComponents = 0)
    $root = [IO.Path]::GetFullPath($Destination)
    $file = [IO.File]::OpenRead($Archive)
    $gz = $null
    try {
        $gz = New-Object IO.Compression.GZipStream($file, [IO.Compression.CompressionMode]::Decompress)
        $header = New-Object byte[] 512
        $nextName = $null
        while ($true) {
            $n = Read-Block $gz $header 512
            if ($n -eq 0 -or $header[0] -eq 0) { break }   # end of archive
            if ($n -lt 512) { throw 'Unexpected end of archive' }
            $sizeField = (Get-TarString $header 124 12).Trim()
            $size = if ($sizeField) { [Convert]::ToInt64($sizeField, 8) } else { [long]0 }
            $type = [char]$header[156]
            $name = Get-TarString $header 0 100
            if ((Get-TarString $header 257 5) -eq 'ustar') {
                $prefix = Get-TarString $header 345 155
                if ($prefix) { $name = "$prefix/$name" }
            }
            if ($type -eq 'L' -or $type -eq 'x') {
                # GNU long name, or pax extended header: applies to the next entry.
                $ms = New-Object IO.MemoryStream
                Read-TarData $gz $size $ms
                $text = [Text.Encoding]::UTF8.GetString($ms.ToArray())
                if ($type -eq 'L') {
                    $nextName = $text.TrimEnd([char]0)
                } else {
                    foreach ($record in ($text -split "`n")) {
                        if ($record -match '^\d+ path=(.*)$') { $nextName = $Matches[1] }
                    }
                }
                continue
            }
            if ($nextName) { $name = $nextName; $nextName = $null }
            $parts = @($name -split '[\\/]' | Where-Object { $_ -and $_ -ne '.' })
            $bad = @($parts | Where-Object {
                $_ -eq '..' -or $_ -match '[:*?"<>|]' -or $_ -match '[. ]$' -or
                $_ -match '^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\..*)?$'
            })
            if ($bad.Count -gt 0 -or $name -match '^[\\/]' -or $name -match '^[A-Za-z]:') {
                throw "Refusing unsafe path in archive: $name"
            }
            $parts = @($parts | Select-Object -Skip $StripComponents)
            if ($parts.Count -eq 0 -or ($type -ne '0' -and $type -ne [char]0 -and $type -ne '7' -and $type -ne '5')) {
                if ($parts.Count -gt 0 -and ($type -eq '1' -or $type -eq '2')) {
                    Write-Warning "Skipping link in archive: $name"
                }
                Read-TarData $gz $size $null
                continue
            }
            $target = $root
            foreach ($part in $parts) { $target = Join-Path $target $part }
            $full = [IO.Path]::GetFullPath($target)
            $rootPrefix = $root.TrimEnd('\', '/') + [IO.Path]::DirectorySeparatorChar
            if (-not $full.StartsWith($rootPrefix, [StringComparison]::OrdinalIgnoreCase)) {
                throw "Refusing unsafe path in archive: $name"
            }
            if ($type -eq '5') {
                New-Dir $target
                Read-TarData $gz $size $null
                continue
            }
            New-Dir ([IO.Path]::GetDirectoryName($target))
            $out = [IO.File]::Create($target)
            try { Read-TarData $gz $size $out } finally { $out.Dispose() }
        }
    } finally {
        if ($gz) { $gz.Dispose() }
        $file.Dispose()
    }
}

# --- Main ---

$SkillDir = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$SrcDir = Join-Path (Join-Path $SkillDir 'resources') 'sources'
$CacheDir = if ($env:IGPUB_SKILL_CACHE) { $env:IGPUB_SKILL_CACHE } else { Join-Path (Join-Path $HOME '.cache') 'ig-publisher-skill' }

function Test-TextFile([string]$RelPath) {
    $leaf = ($RelPath -split '/')[-1]
    if ($leaf -ceq '.index.json' -or $leaf -ceq '.index.db') { return $false }
    foreach ($p in $TextPatterns) { if ($RelPath -clike $p) { return $true } }
    return $false
}

# A relative path written with forward slashes, under Root, as a native path.
function Join-RelPath([string]$Root, [string]$RelPath) {
    $path = $Root
    foreach ($part in ($RelPath -split '/')) { $path = Join-Path $path $part }
    return $path
}

# Copy every text file under Source to the same relative path under Dest.
function Copy-TextTree([string]$Source, [string]$Dest) {
    $root = (Get-Item -LiteralPath $Source -Force).FullName.TrimEnd('\', '/')
    Get-ChildItem -LiteralPath $root -Recurse -File -Force |
        Where-Object { -not ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) } |
        ForEach-Object {
            $rel = $_.FullName.Substring($root.Length + 1) -replace '\\', '/'
            if (Test-TextFile $rel) {
                $target = Join-RelPath $Dest $rel
                New-Dir ([IO.Path]::GetDirectoryName($target))
                Copy-FileTo $_.FullName $target
            }
        }
}

try {
    Assert-Command 'git' 'Install Git for Windows from https://git-scm.com/download/win (Git Bash is not needed).'
    $Work = New-WorkDir
    try {
        New-Dir $SrcDir
        $downloads = Join-Path $Work 'downloads'
        New-Dir $downloads

        foreach ($entry in $Pkgs) {
            $id, $pkg, $ver, $folder = $entry -split '\|'
            Write-Step "Fetching $pkg#$ver ($id)"
            $archive = Join-Path $downloads "$folder.tgz"
            $extracted = Join-Path $Work $folder
            Save-Url "$PackagesUrl/$pkg/$ver" $archive
            Expand-Tgz -Archive $archive -Destination $extracted
            $out = Join-Path $SrcDir $folder
            Remove-Tree $out
            New-Dir $out
            if ($pkg -ceq 'hl7.fhir.uv.tools') {
                # The package's JSON resources and manifest; the xml/ duplicates and other/ are skipped.
                Get-ChildItem -LiteralPath (Join-Path $extracted 'package') -File -Force |
                    Where-Object { $_.Name -clike '*.json' -and $_.Name -cne '.index.json' } |
                    ForEach-Object { Copy-FileTo $_.FullName (Join-Path $out $_.Name) }
            } else {
                # A template package: the files sit at the tarball root, beside package/.
                Copy-TextTree $extracted $out
            }
            Write-LfFile (Join-Path $out 'REF') @("$pkg#$ver")
        }

        Write-Step "Fetching HL7/fhir-ig-publisher docs at $IgpubRef (IGPUB-DOCS-$IgpubRef)"
        $out = Join-Path $SrcDir "igpub-docs-$IgpubRef"
        Remove-Tree $out
        New-Dir $out
        foreach ($f in $IgpubDocs) {
            Save-Url "https://raw.githubusercontent.com/HL7/fhir-ig-publisher/$IgpubRef/$f" (Join-Path $out $f)
        }
        Write-LfFile (Join-Path $out 'REF') @("HL7/fhir-ig-publisher@$IgpubRef")

        Write-Step "Fetching FHIR/fhir-tools-ig pages at $($ToolsSrcRef.Substring(0, 10)) (TOOLS-PAGES-1.3.1)"
        $archive = Join-Path $downloads 'tools-ig.tar.gz'
        $extracted = Join-Path $Work 'tools-ig'
        Save-Url "https://codeload.github.com/FHIR/fhir-tools-ig/tar.gz/$ToolsSrcRef" $archive
        Expand-Tgz -Archive $archive -Destination $extracted -StripComponents 1
        $out = Join-Path $SrcDir 'tools-pages-1.3.1'
        Remove-Tree $out
        New-Dir $out
        $pages = Join-RelPath $extracted 'input/pagecontent'
        if (@(Get-ChildItem -LiteralPath $pages -Directory -Force | Where-Object { -not $_.Name.StartsWith('.') }).Count) {
            throw "$pages has subfolders; fetch-sources.sh copies only files from it"
        }
        Get-GlobFiles $pages '*' | ForEach-Object { Copy-FileTo $_.FullName (Join-Path $out $_.Name) }
        Write-LfFile (Join-Path $out 'REF') @("FHIR/fhir-tools-ig@$ToolsSrcRef")

        Write-Step "Fetching FHIR/sample-ig at $($SampleRef.Substring(0, 10)) (SAMPLE-IG)"
        $archive = Join-Path $downloads 'sample-ig.tar.gz'
        $extracted = Join-Path $Work 'sample-ig'
        Save-Url "https://codeload.github.com/FHIR/sample-ig/tar.gz/$SampleRef" $archive
        Expand-Tgz -Archive $archive -Destination $extracted -StripComponents 1
        $out = Join-Path $SrcDir 'sample-ig'
        Remove-Tree $out
        foreach ($f in $SampleFiles) {
            $target = Join-RelPath $out $f
            New-Dir ([IO.Path]::GetDirectoryName($target))
            Copy-FileTo (Join-RelPath $extracted $f) $target
        }
        Write-LfFile (Join-Path $out 'REF') @("FHIR/sample-ig@$SampleRef")
    } finally {
        Remove-Tree $Work
    }

    # Shallow clones at the pinned refs, for line-range checks in the linter.
    New-Dir $CacheDir
    foreach ($entry in $Repos) {
        $id, $repo, $ref, $name = $entry -split '\|'
        $dir = Join-Path $CacheDir "$name.git"
        Write-Step "Caching $repo@$ref ($id) in $dir"
        if (-not (Test-Path -LiteralPath $dir -PathType Container)) {
            Invoke-Native git @('init', '-q', '--bare', $dir)
            Invoke-Native git @('-C', $dir, 'remote', 'add', 'origin', "https://github.com/$repo.git")
        }
        Invoke-Native git @('-C', $dir, 'fetch', '-q', '--depth', '1', 'origin', "refs/tags/${ref}:refs/tags/$ref")
    }

    Write-Step 'Done. Now run: python3 scripts/gen_ig_parameters.py (on Windows: py -3 scripts/gen_ig_parameters.py)'
} catch {
    [Console]::Error.WriteLine("$(Split-Path -Leaf $PSCommandPath): $($_.Exception.Message)")
    exit 1
}
