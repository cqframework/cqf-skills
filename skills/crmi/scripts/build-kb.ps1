<#
.SYNOPSIS
Build the local profile knowledge base from pinned FHIR packages (Windows equivalent of build-kb.sh).

.DESCRIPTION
Downloads each package below from packages.fhir.org, copies its JSON resources (including
examples) into resources/profiles/full-source/ as <package>_<file>.json, and renders them with
convert-resource-to-markdown.py into resources/profiles/concise/. Both folders are generated and
not committed. Re-running rebuilds them from scratch. The output is the same as build-kb.sh's.

Needs: Windows PowerShell 5.1 or PowerShell 7+, Python 3 (py -3, python or python3; or set
PYTHON), and network access to packages.fhir.org. Uses the tar.exe built into Windows 10 1803+
and 11, or .NET if tar is missing. Paths come from this script's location, so run it from anywhere.
To change a version, edit $Packages below and in build-kb.sh, re-run, and update SKILL.md.

Environment:
  PYTHON             Python 3 command to use (default: py -3, then python, then python3)
  HTTPS_PROXY        Proxy for downloads. pwsh 7 also reads HTTP_PROXY, ALL_PROXY and NO_PROXY;
                     both use the Windows system proxy when none is set.
  CQF_SKILLS_NO_TAR  Set to 1 to extract with .NET instead of tar (for testing the fallback).

.EXAMPLE
powershell -ExecutionPolicy Bypass -File scripts/build-kb.ps1

.EXAMPLE
$env:PYTHON = 'C:\Python312\python.exe'; pwsh -File scripts/build-kb.ps1
#>
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# package name | version
$Packages = @(
    'hl7.fhir.uv.crmi|2.0.0'
    'hl7.fhir.uv.extensions.r4|5.4.0'
)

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

# Entries in a folder whose names end with Suffix, ignoring dot-files: what `ls DIR | grep -c '\.ext$'` counts.
function Get-NameCount([string]$Path, [string]$Suffix) {
    return @(Get-ChildItem -LiteralPath $Path -Force |
        Where-Object { $_.Name.EndsWith($Suffix, [StringComparison]::Ordinal) -and -not $_.Name.StartsWith('.') }).Count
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

# Find a working Python 3: $env:PYTHON if set, else py -3, python, python3. Commands that fail --version are rejected,
# which also skips the Microsoft Store placeholder (it exits 9009 and prints "Python was not found").
# Returns an object with Exe (full path) and Args (arguments that go before the script).
function Find-Python {
    $candidates = @()
    if ($env:PYTHON) {
        $raw = $env:PYTHON.Trim().Trim('"', "'")   # PYTHON="C:\Program Files\...\python.exe" with quotes
        $parts = @($raw -split '\s+')
        if ((Get-Command -Name $raw -ErrorAction SilentlyContinue) -or $parts.Count -eq 1) {
            $candidates += , @($raw)
        } else {
            $candidates += , $parts   # e.g. PYTHON="py -3"
        }
    } else {
        $candidates = @(@('py', '-3'), @('python'), @('python3'))
    }
    foreach ($candidate in $candidates) {
        $found = Test-Python $candidate[0] @($candidate | Select-Object -Skip 1)
        if ($found) { return $found }
    }
    if ($env:PYTHON) {
        throw "PYTHON is set to '$($env:PYTHON)', which wasn't found or didn't run as Python 3 (--version failed)."
    }
    throw ('Python 3 was not found. Install it from https://www.python.org/downloads/ (on Windows ' +
        'this includes the py launcher), or set PYTHON to its path. The Microsoft Store "python" ' +
        'placeholder is skipped because it does not run.')
}

# Tries every match on PATH, not just the first, so a Store placeholder ahead of a real Python doesn't hide it.
function Test-Python([string]$Name, [string[]]$PrefixArgs) {
    $ErrorActionPreference = 'Continue'
    foreach ($cmd in @(Get-Command -Name $Name -CommandType Application -All -ErrorAction SilentlyContinue)) {
        $path = $cmd.Path
        try {
            $version = (& $path @PrefixArgs --version 2>&1 | Out-String)
            if ($LASTEXITCODE -eq 0 -and $version -match 'Python 3\.') {
                return [pscustomobject]@{ Exe = $path; Args = @($PrefixArgs) }
            }
        } catch { }
    }
    return $null
}

# Run a Python script with PYTHONUTF8=1. With StdoutFile, stdout goes to that file (like > FILE).
function Invoke-Python {
    param($Python, [string[]]$ArgumentList, [string]$StdoutFile)
    $saved = $env:PYTHONUTF8
    $env:PYTHONUTF8 = '1'
    $ErrorActionPreference = 'Continue'
    try {
        $allArgs = @($Python.Args) + $ArgumentList
        if ($StdoutFile) {
            & $Python.Exe @allArgs > $StdoutFile
        } else {
            & $Python.Exe @allArgs
        }
        if ($LASTEXITCODE -ne 0) {
            $code = $LASTEXITCODE
            if ($StdoutFile -and (Test-Path -LiteralPath $StdoutFile)) {
                # Its stdout was going to a log in the work folder, which is about to be deleted.
                Get-Content -LiteralPath $StdoutFile -Tail 20 | ForEach-Object { [Console]::Error.WriteLine($_) }
            }
            throw ('{0} failed with exit code {1}' -f (Split-Path -Leaf $ArgumentList[0]), $code)
        }
    } finally {
        $env:PYTHONUTF8 = $saved
    }
}

# --- Main ---

$SkillDir = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$ProfilesDir = Join-Path (Join-Path $SkillDir 'resources') 'profiles'
$FullSource = Join-Path $ProfilesDir 'full-source'
$Concise = Join-Path $ProfilesDir 'concise'

try {
    $Python = Find-Python
    $Work = New-WorkDir
    try {
        Remove-Tree $FullSource
        Remove-Tree $Concise
        New-Dir $FullSource
        $versions = @()
        foreach ($entry in $Packages) {
            $name, $version = $entry -split '\|'
            Write-Step "Fetching $name $version"
            $archive = Join-Path $Work "$name.tgz"
            $pkgDir = Join-Path $Work $name
            Save-Url "https://packages.fhir.org/$name/$version" $archive
            Expand-Tgz -Archive $archive -Destination $pkgDir
            $package = Join-Path $pkgDir 'package'
            foreach ($dir in @($package, (Join-Path $package 'example'))) {
                foreach ($f in (Get-GlobFiles $dir '*.json')) {
                    if ($f.Name -ceq 'package.json') { continue }
                    Copy-FileTo $f.FullName (Join-Path $FullSource "${name}_$($f.Name)")
                }
            }
            $versions += "$name $version"
        }
        Write-LfFile (Join-Path $FullSource 'VERSIONS') $versions
        Write-Step "  $(Get-NameCount $FullSource '.json') resources"

        Write-Step 'Rendering concise markdown'
        Invoke-Python $Python -StdoutFile (Join-Path $Work 'convert.log') -ArgumentList @(
            (Join-Path (Join-Path $SkillDir 'scripts') 'convert-resource-to-markdown.py'),
            '--input', $FullSource, '--output', $Concise)
        Copy-FileTo (Join-Path $FullSource 'VERSIONS') (Join-Path $Concise 'VERSIONS')
        Write-Step "  $(Get-NameCount $Concise '.md') files in $Concise"
        Write-Step 'Done.'
    } finally {
        Remove-Tree $Work
    }
} catch {
    [Console]::Error.WriteLine("$(Split-Path -Leaf $PSCommandPath): $($_.Exception.Message)")
    exit 1
}
