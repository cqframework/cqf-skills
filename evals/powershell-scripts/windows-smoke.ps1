<#
.SYNOPSIS
Windows smoke test for the cqf-skills PowerShell scripts. Writes a results file to paste back for review.

.DESCRIPTION
Runs independent checks and records the commands, exit codes and the output tail of every failure in
one markdown results file, then prints the file's path and a PASS/FAIL/SKIP summary table. Exits 1 if
any check failed, otherwise 0. A missing prerequisite gives SKIP with the reason; a failure never stops
the remaining checks.

Sections:
  1. Environment   OS, git commit and dirty state, Windows PowerShell 5.1, pwsh, Java, Maven, Python,
                   tar.exe, Git Bash, and every python / python3 / java found on PATH.
  2. Unit tests    python -m pytest evals/powershell-scripts (every test runs under pwsh and 5.1).
  3. run.ps1       skills/plan-definition/scripts/apply/run.ps1 and skills/questionnaire/scripts/sdc/run.ps1
                   end to end against the repo's reference fixtures (needs java, javac and mvn; the first
                   run downloads Maven dependencies into scripts/*/lib). Each scenario runs by these routes:
                     a  Windows PowerShell 5.1 in-session   (driver script calls run.ps1)
                     b  pwsh in-session                     (same driver)
                     c  pwsh in-session, $PSNativeCommandArgumentPassing = 'Legacy'
                     d  powershell -File run.ps1 from cmd.exe (documented route; INFORMATIONAL only,
                        the powershell.exe -File hop is outside the script's control)
                     e  Git Bash run.sh (the reference output)
                   PASS needs routes a, b, c (those available) to exit as expected and match each other
                   and run.sh byte for byte (CRLF normalised to LF, and the "authored" timestamp masked).
                   Argument fidelity: no fixture echoes a CQL parameter into its output, and none is
                   created. Instead the scenarios pass a bad "-p" argument; Apply.java rejects it and
                   prints it back verbatim on stderr ("Bad -p argument: ... found: <the argument>"),
                   so a mangled quote, trailing backslash or dropped empty argument shows in the message.
  4. build-kb      (only with -IncludeBuildKb; it downloads) skills/cpg/scripts/build-kb.ps1 under 5.1,
                   pwsh, and 5.1 with CQF_SKILLS_NO_TAR=1. It rebuilds the git-ignored
                   skills/cpg/resources/profiles/ folders from scratch.

Temp drivers, argument files and each route's raw output are left in a folder named in the results file.
Runs in Windows PowerShell 5.1 and PowerShell 7+. On macOS or Linux the Windows-only routes SKIP.

.PARAMETER OutFile
Where to write the results file. Default: $env:TEMP\cqf-skills-smoke-<yyyyMMdd-HHmmss>.md

.PARAMETER IncludeBuildKb
Also run the build-kb checks (downloads the CPG and extensions packages).

.PARAMETER SkipUnitTests
Don't run the pytest suite (section 2), for callers that already ran it, such as CI. Adds no summary row.

.PARAMETER TimeoutMinutes
Per-command time limit (default 30; the first run.ps1 call downloads dependencies).

.EXAMPLE
powershell -ExecutionPolicy Bypass -File evals\powershell-scripts\windows-smoke.ps1

.EXAMPLE
pwsh -File evals\powershell-scripts\windows-smoke.ps1 -OutFile C:\temp\smoke.md -IncludeBuildKb
#>
param(
    [string]$OutFile,
    [switch]$IncludeBuildKb,
    [switch]$SkipUnitTests,
    [int]$TimeoutMinutes = 30
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Continue'

$script:OnWindows = [IO.Path]::DirectorySeparatorChar -eq '\'
$Root = (Resolve-Path -LiteralPath (Join-Path (Join-Path $PSScriptRoot '..') '..')).ProviderPath
$Stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$TempBase = if ($script:OnWindows -and $env:TEMP) { $env:TEMP } else { [IO.Path]::GetTempPath().TrimEnd('/', '\') }
if (-not $OutFile) { $OutFile = Join-Path $TempBase "cqf-skills-smoke-$Stamp.md" }
$OutFile = [IO.Path]::GetFullPath($OutFile)
$Work = Join-Path $TempBase "cqf-skills-smoke-$Stamp"
[void][IO.Directory]::CreateDirectory($Work)
[void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($OutFile))
$TimeoutMs = $TimeoutMinutes * 60 * 1000
$Utf8 = New-Object System.Text.UTF8Encoding $false
$script:Results = New-Object System.Collections.ArrayList

# Join a repo-relative path written with backslashes, using this platform's separator.
function Get-RepoPath([string]$Relative) {
    return (Join-Path $Root ($Relative -replace '\\', [string][IO.Path]::DirectorySeparatorChar))
}

function Get-ChildPath([string]$Base, [string]$Relative) {
    return (Join-Path $Base ($Relative -replace '\\', [string][IO.Path]::DirectorySeparatorChar))
}

# ---------------------------------------------------------------- output helpers

function Add-Out([string]$Text) {
    [IO.File]::AppendAllText($OutFile, $Text + "`n", $Utf8)
}

function Add-Block([string]$Text) {
    Add-Out '```text'
    Add-Out ($Text.TrimEnd())
    Add-Out '```'
}

function Get-Tail([string]$Text, [int]$Lines = 40) {
    if (-not $Text) { return '' }
    $all = $Text -split "\r?\n"
    if ($all.Count -gt $Lines) { $all = $all[($all.Count - $Lines)..($all.Count - 1)] }
    return ($all -join "`n").TrimEnd()
}

function Add-Result([string]$Section, [string]$Name, [string]$Status, [string]$Detail) {
    [void]$script:Results.Add([pscustomobject]@{ Section = $Section; Name = $Name; Status = $Status; Detail = $Detail })
    Write-Host ("[{0}] {1}: {2}" -f $Status, $Name, $Detail)
}

function Add-Heading([string]$Text) {
    Add-Out ''
    Add-Out "## $Text"
    Add-Out ''
    Write-Host ''
    Write-Host "== $Text"
}

# ---------------------------------------------------------------- process helpers

# Quote one argument for a Windows command line (MSVCRT rules).
function ConvertTo-WindowsArgument([string]$Arg) {
    if ($Arg.Length -eq 0) { return '""' }
    if ($Arg -notmatch '[ \t"]') { return $Arg }
    $sb = New-Object System.Text.StringBuilder
    [void]$sb.Append('"')
    $slashes = 0
    foreach ($c in $Arg.ToCharArray()) {
        if ($c -ceq [char]'\') {
            $slashes++
        } elseif ($c -ceq [char]'"') {
            [void]$sb.Append('\', $slashes * 2 + 1)
            [void]$sb.Append('"')
            $slashes = 0
        } else {
            if ($slashes -gt 0) { [void]$sb.Append('\', $slashes) }
            [void]$sb.Append($c)
            $slashes = 0
        }
    }
    if ($slashes -gt 0) { [void]$sb.Append('\', $slashes * 2) }
    [void]$sb.Append('"')
    return $sb.ToString()
}

function Join-WindowsArguments([string[]]$ArgList) {
    $q = @()
    if ($ArgList) { foreach ($a in $ArgList) { $q += (ConvertTo-WindowsArgument $a) } }
    return ($q -join ' ')
}

# Start File with an exact command line, capture stdout and stderr separately, enforce a time limit.
function Invoke-Captured {
    param(
        [string]$File,
        [string]$CommandLine,
        [string]$WorkDir = $Root,
        [hashtable]$EnvVars,
        [int]$Timeout = $TimeoutMs
    )
    $r = [pscustomobject]@{ File = $File; CommandLine = $CommandLine; ExitCode = -1; Stdout = ''; Stderr = ''
        Seconds = 0.0; TimedOut = $false; Error = '' }
    $sw = [Diagnostics.Stopwatch]::StartNew()
    try {
        $psi = New-Object System.Diagnostics.ProcessStartInfo
        $psi.FileName = $File
        $psi.Arguments = $CommandLine
        $psi.WorkingDirectory = $WorkDir
        $psi.UseShellExecute = $false
        $psi.RedirectStandardOutput = $true
        $psi.RedirectStandardError = $true
        $psi.CreateNoWindow = $true
        $psi.StandardOutputEncoding = $Utf8
        $psi.StandardErrorEncoding = $Utf8
        if ($EnvVars) { foreach ($k in $EnvVars.Keys) { $psi.EnvironmentVariables[$k] = [string]$EnvVars[$k] } }
        $p = New-Object System.Diagnostics.Process
        $p.StartInfo = $psi
        [void]$p.Start()
        $outTask = $p.StandardOutput.ReadToEndAsync()
        $errTask = $p.StandardError.ReadToEndAsync()
        if (-not $p.WaitForExit($Timeout)) {
            $r.TimedOut = $true
            try { $p.Kill() } catch { }
            [void]$p.WaitForExit(10000)
        } else {
            $p.WaitForExit()
        }
        $r.Stdout = $outTask.Result
        $r.Stderr = $errTask.Result
        if (-not $r.TimedOut) { $r.ExitCode = $p.ExitCode }
        $p.Dispose()
    } catch {
        $r.Error = $_.Exception.Message
    }
    $sw.Stop()
    $r.Seconds = [math]::Round($sw.Elapsed.TotalSeconds, 1)
    return $r
}

# Record a command, its exit code and (when asked or on failure) the output tail.
function Add-CommandRecord($R, [bool]$ShowTail) {
    Add-Out ('- command: `{0} {1}`' -f $R.File, $R.CommandLine)
    Add-Out ('- exit code: {0}{1}; {2} s' -f $R.ExitCode, $(if ($R.TimedOut) { ' (TIMED OUT)' } else { '' }), $R.Seconds)
    if ($R.Error) { Add-Out ("- could not start: " + $R.Error) }
    if ($ShowTail) {
        Add-Out '- stdout (last 40 lines):'
        Add-Block (Get-Tail $R.Stdout)
        Add-Out '- stderr (last 40 lines):'
        Add-Block (Get-Tail $R.Stderr)
    }
}

# Run a small tool and return its text output (stdout and stderr merged) and exit code, never throwing.
function Invoke-Quick([string]$File, [string[]]$ArgList) {
    $text = ''; $code = -1
    try {
        $prev = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        $lines = & $File @ArgList 2>&1 | ForEach-Object { "$_" }
        $code = $LASTEXITCODE
        $ErrorActionPreference = $prev
        $text = ($lines -join "`n")
    } catch {
        $text = $_.Exception.Message
    }
    return [pscustomobject]@{ Text = $text; ExitCode = $code }
}

function Find-Exe([string]$Name) {
    $c = Get-Command -Name $Name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($c) { return $c.Source }
    return $null
}

function Get-FirstLine([string]$Text) {
    if (-not $Text) { return '' }
    return (($Text -split "\r?\n")[0]).Trim()
}

# ---------------------------------------------------------------- environment discovery

function Find-Ps51 {
    if (-not $script:OnWindows) { return $null }
    $p = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    if (Test-Path -LiteralPath $p -PathType Leaf) { return $p }
    return $null
}

function Find-Pwsh {
    $p = Find-Exe 'pwsh'
    if ($p) { return $p }
    if ($script:OnWindows) {
        foreach ($base in @($env:ProgramFiles, $env:ProgramW6432)) {
            if ($base) {
                $c = Join-Path $base 'PowerShell\7\pwsh.exe'
                if (Test-Path -LiteralPath $c -PathType Leaf) { return $c }
            }
        }
    }
    if ($PSVersionTable.PSVersion.Major -ge 6) {
        $c = Join-Path $PSHOME $(if ($script:OnWindows) { 'pwsh.exe' } else { 'pwsh' })
        if (Test-Path -LiteralPath $c -PathType Leaf) { return $c }
    }
    return $null
}

function Find-GitBash {
    if (-not $script:OnWindows) { return (Find-Exe 'bash') }
    $cands = @()
    foreach ($base in @($env:ProgramFiles, $env:ProgramW6432, ${env:ProgramFiles(x86)}, "$env:LOCALAPPDATA\Programs")) {
        if ($base) {
            $cands += (Join-Path $base 'Git\bin\bash.exe')
            $cands += (Join-Path $base 'Git\usr\bin\bash.exe')
        }
    }
    foreach ($c in $cands) { if (Test-Path -LiteralPath $c -PathType Leaf) { return $c } }
    # A bash on PATH counts only if it is not the WSL launcher in System32.
    $all = @(Get-Command -Name 'bash.exe' -All -CommandType Application -ErrorAction SilentlyContinue)
    foreach ($c in $all) { if ($c.Source -notlike '*\System32\*' -and $c.Source -notlike '*\WindowsApps\*') { return $c.Source } }
    return $null
}

# A working Python 3: PYTHON, py -3, python, python3. Returns @{ Exe; Prefix; Version; How } or $null.
function Find-Python {
    $cands = @()
    if ($env:PYTHON) { $cands += , @{ How = '$env:PYTHON'; Exe = $env:PYTHON; Prefix = @() } }
    $py = Find-Exe 'py'
    if ($py) { $cands += , @{ How = 'py -3'; Exe = $py; Prefix = @('-3') } }
    foreach ($n in @('python', 'python3')) {
        # Every match, in PATH order: the Microsoft Store placeholder (WindowsApps) may come first and exit 9009.
        foreach ($c in @(Get-Command -Name $n -All -CommandType Application -ErrorAction SilentlyContinue)) {
            if ($c.Source) { $cands += , @{ How = $n; Exe = $c.Source; Prefix = @() } }
        }
    }
    foreach ($c in $cands) {
        $q = Invoke-Quick $c.Exe ($c.Prefix + @('--version'))
        if ($q.ExitCode -eq 0 -and $q.Text -match 'Python 3\.') {
            return @{ Exe = $c.Exe; Prefix = $c.Prefix; Version = (Get-FirstLine $q.Text); How = $c.How }
        }
    }
    return $null
}

function Get-ShellVersion([string]$Exe) {
    if (-not $Exe) { return '' }
    $q = Invoke-Quick $Exe @('-NoProfile', '-Command', '$PSVersionTable.PSVersion.ToString()')
    return (Get-FirstLine $q.Text)
}

# ---------------------------------------------------------------- 1. environment

[IO.File]::WriteAllText($OutFile, '', $Utf8)
Add-Out '# cqf-skills Windows smoke test'
Add-Out ''
Add-Out ('- started: ' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz'))
Add-Out ('- repo root: ' + $Root)
Add-Out ('- results file: ' + $OutFile)
Add-Out ('- temp folder (drivers, argument files, raw route output): ' + $Work)
Add-Out ('- run by: PowerShell ' + $PSVersionTable.PSVersion + ' (' + $(if ($PSVersionTable.ContainsKey('PSEdition')) { $PSVersionTable.PSEdition } else { 'Desktop' }) + ')')
Add-Out ('- IncludeBuildKb: ' + [bool]$IncludeBuildKb)
Add-Out ('- SkipUnitTests: ' + [bool]$SkipUnitTests)

Add-Heading '1. Environment'

if ($script:OnWindows) {
    $os = ''
    try {
        $o = Get-CimInstance -ClassName Win32_OperatingSystem -ErrorAction Stop
        $os = '{0}, version {1}, build {2}' -f $o.Caption, $o.Version, $o.BuildNumber
    } catch { $os = [Environment]::OSVersion.VersionString }
    Add-Out ('- OS: ' + $os)
} else {
    $u = Invoke-Quick 'uname' @('-a')
    Add-Out ('- OS (not Windows; Windows-only routes will SKIP): ' + (Get-FirstLine $u.Text))
}

$git = Find-Exe 'git'
if ($git) {
    $head = Invoke-Quick $git @('-C', $Root, 'rev-parse', 'HEAD')
    $br = Invoke-Quick $git @('-C', $Root, 'rev-parse', '--abbrev-ref', 'HEAD')
    $st = Invoke-Quick $git @('-C', $Root, 'status', '--porcelain')
    $dirty = if ($st.Text.Trim()) { 'DIRTY (' + @($st.Text -split "\r?\n").Count + ' changed paths)' } else { 'clean' }
    Add-Out ('- git: ' + (Get-FirstLine $head.Text) + ' on ' + (Get-FirstLine $br.Text) + ', working tree ' + $dirty)
    if ($st.Text.Trim()) { Add-Block (Get-Tail $st.Text 40) }
} else {
    Add-Out '- git: not found on PATH'
}

$Ps51 = Find-Ps51
$Pwsh = Find-Pwsh
if ($Ps51) { Add-Out ('- Windows PowerShell 5.1: ' + $Ps51 + ' (version ' + (Get-ShellVersion $Ps51) + ')') }
else { Add-Out '- Windows PowerShell 5.1: not available (not Windows)' }
if ($Pwsh) { Add-Out ('- pwsh: ' + $Pwsh + ' (version ' + (Get-ShellVersion $Pwsh) + ')') }
else { Add-Out '- pwsh: not found (PATH, Program Files\PowerShell\7)' }

$Java = Find-Exe 'java'; $Javac = Find-Exe 'javac'; $Mvn = Find-Exe 'mvn'
if ($Java) { Add-Out ('- java: ' + $Java + ' -> ' + (Get-FirstLine (Invoke-Quick $Java @('-version')).Text)) } else { Add-Out '- java: not found' }
if ($Javac) { Add-Out ('- javac: ' + $Javac + ' -> ' + (Get-FirstLine (Invoke-Quick $Javac @('-version')).Text)) } else { Add-Out '- javac: not found' }
if ($Mvn) { Add-Out ('- mvn: ' + $Mvn + ' -> ' + (Get-FirstLine (Invoke-Quick $Mvn @('-v')).Text)) } else { Add-Out '- mvn: not found' }

$Python = Find-Python
if ($Python) { Add-Out ('- python (used for pytest): ' + $Python.How + ' = ' + $Python.Exe + ' -> ' + $Python.Version) }
else { Add-Out '- python: no working Python 3 found via $env:PYTHON, py -3, python, python3' }
Add-Out ('- $env:PYTHON: ' + $(if ($env:PYTHON) { $env:PYTHON } else { '(not set)' }))
$py3 = Find-Exe 'py'
if ($py3) { Add-Out ('- py launcher: ' + $py3 + ' -> ' + (Get-FirstLine (Invoke-Quick $py3 @('-3', '--version')).Text)) }

if ($script:OnWindows) {
    $tar = Join-Path $env:SystemRoot 'System32\tar.exe'
    Add-Out ('- tar.exe (System32): ' + $(if (Test-Path -LiteralPath $tar -PathType Leaf) { 'present at ' + $tar } else { 'MISSING' }))
} else {
    Add-Out ('- tar: ' + $(if (Find-Exe 'tar') { Find-Exe 'tar' } else { 'MISSING' }))
}
$Bash = Find-GitBash
Add-Out ('- ' + $(if ($script:OnWindows) { 'Git Bash bash.exe' } else { 'bash' }) + ': ' + $(if ($Bash) { $Bash } else { 'not found' }))

Add-Out ''
Add-Out 'PATH matches (Get-Command -All; order matters, a WindowsApps entry is the Microsoft Store placeholder):'
foreach ($n in @('python', 'python3', 'java')) {
    $found = @(Get-Command -Name $n -All -CommandType Application -ErrorAction SilentlyContinue)
    Add-Out ('- ' + $n + ': ' + $(if ($found.Count -eq 0) { '(none)' } else { '' }))
    foreach ($f in $found) {
        $len = ''
        try { $len = ' [' + (Get-Item -LiteralPath $f.Source -ErrorAction Stop).Length + ' bytes]' } catch { }
        Add-Out ('    - ' + $f.Source + $len)
    }
}

# ---------------------------------------------------------------- 2. unit tests

Add-Heading '2. Unit tests (pytest, evals/powershell-scripts)'
if ($SkipUnitTests) {
    Add-Out 'Not run: -SkipUnitTests was given (the caller runs the suite itself).'
} elseif (-not $Python) {
    Add-Result 'unit' 'pytest evals/powershell-scripts' 'SKIP' 'no Python 3 found (set $env:PYTHON or install Python 3)'
    Add-Out 'SKIP: no Python 3 found.'
} else {
    $chk = Invoke-Quick $Python.Exe ($Python.Prefix + @('-c', 'import pytest; print(pytest.__version__)'))
    if ($chk.ExitCode -ne 0) {
        Add-Result 'unit' 'pytest evals/powershell-scripts' 'SKIP' 'pytest is not installed; run: py -3 -m pip install pytest'
        Add-Out 'SKIP: pytest is not installed. Install it with: py -3 -m pip install pytest'
    } else {
        $pargs = Join-WindowsArguments ($Python.Prefix + @('-m', 'pytest', '-q', '-p', 'no:cacheprovider', 'evals/powershell-scripts'))
        $r = Invoke-Captured -File $Python.Exe -CommandLine $pargs
        $lines = @($r.Stdout -split "\r?\n" | Where-Object { $_.Trim() })
        $summary = if ($lines.Count -gt 0) { $lines[$lines.Count - 1] } else { '(no output)' }
        $ok = ($r.ExitCode -eq 0 -and -not $r.TimedOut)
        Add-CommandRecord $r (-not $ok)
        Add-Out ('- pytest ' + $chk.Text.Trim() + '; summary line: `' + $summary + '`')
        if ($ok) {
            Add-Out '- stdout tail (last 15 lines, for the per-test line of any skip):'
            Add-Block (Get-Tail $r.Stdout 15)
            Add-Result 'unit' 'pytest evals/powershell-scripts' 'PASS' $summary
        } else {
            Add-Result 'unit' 'pytest evals/powershell-scripts' 'FAIL' ('exit ' + $r.ExitCode + ': ' + $summary)
        }
    }
}

# ---------------------------------------------------------------- 3. run.ps1 end to end

Add-Heading '3. run.ps1 end to end'

$HaveJava = ($Java -and $Javac -and $Mvn)
$missing = @()
if (-not $Java) { $missing += 'java' }
if (-not $Javac) { $missing += 'javac' }
if (-not $Mvn) { $missing += 'mvn' }

$DriverPath = Join-Path $Work 'driver.ps1'
$driverText = @'
param([string]$Run, [string]$ArgsJson, [string]$Mode, [string]$Location)
$ErrorActionPreference = 'Stop'
if ($Location) { Set-Location -LiteralPath $Location }
if ($Mode -eq 'legacy') { $PSNativeCommandArgumentPassing = 'Legacy' }
$j = [IO.File]::ReadAllText($ArgsJson) | ConvertFrom-Json
if ($null -eq $j) { $argList = [string[]]@() } else { $argList = [string[]]@($j) }
& $Run @argList
exit $LASTEXITCODE
'@
[IO.File]::WriteAllText($DriverPath, $driverText, $Utf8)

$script:RefOut = @{}
$script:RouteNames = @{
    a = 'a: Windows PowerShell 5.1 in-session'
    b = 'b: pwsh in-session'
    c = 'c: pwsh in-session, PSNativeCommandArgumentPassing=Legacy'
    d = 'd: powershell -File from cmd.exe (INFORMATIONAL)'
    e = 'e: Git Bash run.sh (reference)'
}

# Returns the capture for one route, or $null when the route is unavailable.
# Location, when given, makes the argument list relative: the process starts in the temp work folder, the driver
# Set-Locations to Location before calling run.ps1 (so only $PWD points at it), and run.sh starts there directly.
# Route d is skipped for that case.
function Invoke-Route([string]$Route, [string]$RunPs1, [string]$RunSh, [string[]]$ArgList, [string]$Tag, [string]$Location = '') {
    $argsJson = Join-Path $Work ($Tag + '.args.json')
    [IO.File]::WriteAllText($argsJson, (ConvertTo-Json -InputObject ([string[]]$ArgList) -Compress), $Utf8)
    $locArgs = @(); $workDir = $Root
    if ($Location) { $locArgs = @('-Location', $Location); $workDir = $Work }
    switch ($Route) {
        'a' {
            if (-not $Ps51) { return $null }
            $cl = Join-WindowsArguments (@('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $DriverPath, '-Run', $RunPs1, '-ArgsJson', $argsJson, '-Mode', 'standard') + $locArgs)
            return Invoke-Captured -File $Ps51 -CommandLine $cl -WorkDir $workDir
        }
        'b' {
            if (-not $Pwsh) { return $null }
            $cl = Join-WindowsArguments (@('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $DriverPath, '-Run', $RunPs1, '-ArgsJson', $argsJson, '-Mode', 'standard') + $locArgs)
            return Invoke-Captured -File $Pwsh -CommandLine $cl -WorkDir $workDir
        }
        'c' {
            if (-not $Pwsh) { return $null }
            $cl = Join-WindowsArguments (@('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $DriverPath, '-Run', $RunPs1, '-ArgsJson', $argsJson, '-Mode', 'legacy') + $locArgs)
            return Invoke-Captured -File $Pwsh -CommandLine $cl -WorkDir $workDir
        }
        'd' {
            if (-not $script:OnWindows -or -not $Ps51 -or $Location) { return $null }
            $inner = Join-WindowsArguments (@($Ps51, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $RunPs1) + $ArgList)
            $cmdExe = Join-Path $env:SystemRoot 'System32\cmd.exe'
            # /s strips the outer quotes and uses the rest as typed
            return Invoke-Captured -File $cmdExe -CommandLine ('/d /s /c "' + $inner + '"')
        }
        'e' {
            if (-not $Bash) { return $null }
            $shArgs = @()
            foreach ($a in $ArgList) { $shArgs += $a }
            $cl = Join-WindowsArguments (@(($RunSh -replace '\\', '/')) + $shArgs)
            return Invoke-Captured -File $Bash -CommandLine $cl -WorkDir $Root
        }
    }
    return $null
}

# CRLF to LF, and the clock-dependent "authored" timestamp of a populated QuestionnaireResponse masked
# (the only volatile value in the fixtures' output).
function ConvertTo-Normalized([string]$Text) {
    $t = $Text -replace "`r`n", "`n"
    return ($t -replace '(?m)^(\s*"authored": )"[^"]*"', '$1"<time>"')
}

function Get-DiffText([string]$Expected, [string]$Actual) {
    $x = $Expected -split "`n"
    $y = $Actual -split "`n"
    $n = [math]::Max($x.Count, $y.Count)
    for ($i = 0; $i -lt $n; $i++) {
        $xl = if ($i -lt $x.Count) { $x[$i] } else { '<end of output>' }
        $yl = if ($i -lt $y.Count) { $y[$i] } else { '<end of output>' }
        if ($xl -cne $yl) {
            $sb = New-Object System.Text.StringBuilder
            [void]$sb.AppendLine(('first difference at line {0} (reference has {1} lines, this has {2})' -f ($i + 1), $x.Count, $y.Count))
            for ($k = [math]::Max(0, $i - 2); $k -lt $i; $k++) { [void]$sb.AppendLine('  ' + $x[$k]) }
            for ($k = $i; $k -lt [math]::Min($n, $i + 3); $k++) {
                if ($k -lt $x.Count) { [void]$sb.AppendLine('- ' + $x[$k]) }
                if ($k -lt $y.Count) { [void]$sb.AppendLine('+ ' + $y[$k]) }
            }
            return $sb.ToString().TrimEnd()
        }
    }
    return '(no difference)'
}

# Scenario: Name, Args after the project path, ExpectLine ($null for a normal run).
function Invoke-Scenario {
    param($Skill, $Scenario)
    $project = $Skill.Project
    $relProp = $Scenario.PSObject.Properties['RelProject']
    $location = ''
    if ($relProp) { $project = $relProp.Value; $location = $Root }
    $argList = @($project) + $Scenario.Args
    $title = $Skill.Name + ' / ' + $Scenario.Name
    $tag = $Skill.Name + '-' + $Scenario.Name
    Add-Out ''
    Add-Out ('### ' + $title)
    Add-Out ''
    Add-Out ('Arguments (JSON): `' + (ConvertTo-Json -InputObject ([string[]]$argList) -Compress) + '`')
    if ($Scenario.ExpectLine -ne $null) {
        Add-Out ('Expected: every route exits non-zero and its stderr holds this line exactly: `' + $Scenario.ExpectLine + '`')
    } else {
        Add-Out 'Expected: exit 0 and identical stdout on every in-session route (and run.sh).'
    }
    if ($location) {
        Add-Out ('Relative project path: each process starts in the temp work folder and the driver Set-Locations to the repo root first; run.sh starts in the repo root. Route d is skipped. Counted (not informational).')
    }
    Add-Out ''

    $caps = @{}
    foreach ($route in @('a', 'b', 'c', 'd', 'e')) {
        $cap = Invoke-Route $route $Skill.RunPs1 $Skill.RunSh $argList ($tag + '-' + $route) $location
        if ($null -eq $cap) {
            Add-Out ('#### Route ' + $script:RouteNames[$route] + ': SKIP (not available here)')
            Add-Out ''
            continue
        }
        $caps[$route] = $cap
        $base = Join-Path $Work ($tag + '-' + $route)
        [IO.File]::WriteAllText($base + '.stdout.txt', $cap.Stdout, $Utf8)
        [IO.File]::WriteAllText($base + '.stderr.txt', $cap.Stderr, $Utf8)
        Write-Host ('   route {0}: exit {1} in {2} s' -f $route, $cap.ExitCode, $cap.Seconds)
    }

    $inSession = @('a', 'b', 'c', 'e' | Where-Object { $caps.ContainsKey($_) })
    $refRoute = if ($inSession.Count -gt 0) { $inSession[0] } else { $null }
    $problems = @()
    $routeLines = @()
    $refText = $null
    if ($refRoute) { $refText = (ConvertTo-Normalized $caps[$refRoute].Stdout) }

    if ($refRoute -and $Scenario.ExpectLine -eq $null) {
        $key = $Skill.Name + '|' + $(if ($relProp) { 'relative' } else { 'absolute' })
        if ($relProp) {
            # Must equal the absolute-path scenario's output (when that scenario ran in this session).
            $absKey = $Skill.Name + '|absolute'
            if ($script:RefOut.ContainsKey($absKey) -and $refText -cne $script:RefOut[$absKey]) {
                $problems += 'output differs from the absolute-path scenario'
                $routeLines += '| (comparison) | - | - | FAIL | relative-path output differs from the absolute-path scenario: ' + ((Get-DiffText $script:RefOut[$absKey] $refText) -replace "[\r\n]+", ' / ') + ' |'
            }
        } elseif (-not $script:RefOut.ContainsKey($key)) {
            $script:RefOut[$key] = $refText
        }
    }

    foreach ($route in $inSession) {
        $cap = $caps[$route]
        $stderrLines = @($cap.Stderr -split "`n" | ForEach-Object { $_.TrimEnd("`r") })
        $detail = ''
        $okRoute = $true
        if ($cap.TimedOut -or $cap.Error) {
            $okRoute = $false; $detail = 'did not finish: ' + $cap.Error + $(if ($cap.TimedOut) { ' timed out' } else { '' })
        } elseif ($Scenario.ExpectLine -ne $null) {
            if ($cap.ExitCode -eq 0) { $okRoute = $false; $detail = 'exit 0, expected non-zero' }
            elseif ($stderrLines -cnotcontains $Scenario.ExpectLine) { $okRoute = $false; $detail = 'stderr lacks the exact expected line' }
            else { $detail = 'exit ' + $cap.ExitCode + ', exact line echoed' }
        } else {
            if ($cap.ExitCode -ne 0) { $okRoute = $false; $detail = 'exit ' + $cap.ExitCode }
            else {
                $norm = (ConvertTo-Normalized $cap.Stdout)
                if ($norm -cne $refText) { $okRoute = $false; $detail = 'stdout differs from route ' + $refRoute }
                elseif (-not $norm.Trim()) { $okRoute = $false; $detail = 'empty stdout' }
                elseif ($norm -match '(?m)^THROWS ') { $okRoute = $false; $detail = 'output is a THROWS line' }
                else { $detail = 'exit 0, ' + $norm.Length + ' chars' + $(if ($route -eq $refRoute) { ' (reference)' } else { ', identical to ' + $refRoute }) }
            }
        }
        $routeLines += ('| ' + $script:RouteNames[$route] + ' | ' + $cap.ExitCode + ' | ' + $cap.Seconds + ' | ' + $(if ($okRoute) { 'ok' } else { 'FAIL' }) + ' | ' + $detail + ' |')
        if (-not $okRoute) {
            $problems += ('route ' + $route + ': ' + $detail)
        }
    }

    Add-Out '| Route | Exit | Seconds | Result | Detail |'
    Add-Out '|---|---|---|---|---|'
    foreach ($l in $routeLines) { Add-Out $l }

    # Detail for failures
    foreach ($route in $inSession) {
        $cap = $caps[$route]
        $isFail = $false
        foreach ($p in $problems) { if ($p -like ('route ' + $route + ':*')) { $isFail = $true } }
        if (-not $isFail) { continue }
        Add-Out ''
        Add-Out ('#### FAILED route ' + $script:RouteNames[$route])
        Add-CommandRecord $cap $true
        if ($Scenario.ExpectLine -eq $null -and $route -ne $refRoute -and $cap.ExitCode -eq 0) {
            Add-Out ('- diff against route ' + $refRoute + ' (stdout, CRLF normalised):')
            Add-Block (Get-DiffText $refText ((ConvertTo-Normalized $cap.Stdout)))
        }
    }

    # Informational route d
    if ($caps.ContainsKey('d')) {
        $cap = $caps['d']
        Add-Out ''
        Add-Out ('#### INFORMATIONAL: ' + $script:RouteNames['d'])
        Add-Out '(Not counted: powershell.exe -File parses the command line before run.ps1 starts.)'
        Add-Out ('- exit ' + $cap.ExitCode + '; ' + $cap.Seconds + ' s')
        $stderrLines = @($cap.Stderr -split "`n" | ForEach-Object { $_.TrimEnd("`r") })
        if ($Scenario.ExpectLine -ne $null) {
            $match = ($cap.ExitCode -ne 0) -and ($stderrLines -ccontains $Scenario.ExpectLine)
            Add-Out ('- exact argument echoed: ' + $(if ($match) { 'YES' } else { 'NO (arguments were altered by the powershell.exe -File hop)' }))
            if (-not $match) { Add-Out '- stderr tail:'; Add-Block (Get-Tail $cap.Stderr) }
        } else {
            $same = ($cap.ExitCode -eq 0) -and ((((ConvertTo-Normalized $cap.Stdout)) -ceq $refText))
            Add-Out ('- output matches the reference: ' + $(if ($same) { 'YES' } else { 'NO' }))
            if (-not $same) { Add-Out '- stdout tail:'; Add-Block (Get-Tail $cap.Stdout 15); Add-Out '- stderr tail:'; Add-Block (Get-Tail $cap.Stderr 15) }
        }
        Add-Result 'run' ($title + ' [route d, informational]') 'INFO' $(if ($Scenario.ExpectLine -ne $null) { 'exit ' + $cap.ExitCode } else { 'exit ' + $cap.ExitCode })
    }

    $routesRun = ($inSession -join ',')
    if ($inSession.Count -eq 0) {
        Add-Result 'run' $title 'SKIP' 'no route available (needs pwsh, Windows PowerShell 5.1 or bash)'
    } elseif ($problems.Count -gt 0) {
        Add-Result 'run' $title 'FAIL' ('routes ' + $routesRun + ': ' + ($problems -join '; '))
    } else {
        Add-Result 'run' $title 'PASS' ('routes ' + $routesRun + ' agree')
    }
}

# ----- fixtures

$planProject = Get-RepoPath 'evals\plan-definition\reference\tk-01'
$qProject = Get-RepoPath 'evals\questionnaire\reference\tk-01'
$planOk = Test-Path -LiteralPath (Get-ChildPath $planProject 'input\resources\PlanDefinition-hba1c-follow-up.json')
$qOk = (Test-Path -LiteralPath (Get-ChildPath $qProject 'input\resources\Questionnaire-intake.json')) -and
       (Test-Path -LiteralPath (Get-ChildPath $qProject 'input\tests\Patient-intake-1.json'))

$badP = 'Expected NAME=TYPE:VALUE, found: '
$skills = @()
$skills += [pscustomobject]@{
    Name = 'plan-definition'
    Project = $planProject
    RunPs1 = Get-RepoPath 'skills\plan-definition\scripts\apply\run.ps1'
    RunSh = Get-RepoPath 'skills\plan-definition\scripts\apply\run.sh'
    Present = $planOk
    Why = 'fixture evals/plan-definition/reference/tk-01 is missing'
    Scenarios = @(
        [pscustomobject]@{ Name = 'plan-hba1c-follow-up'; Args = @('plan', 'hba1c-follow-up', 'Patient/due'); ExpectLine = $null }
        [pscustomobject]@{ Name = 'plan-hba1c-follow-up-relative-project'; Args = @('plan', 'hba1c-follow-up', 'Patient/due'); ExpectLine = $null
            RelProject = 'evals/plan-definition/reference/tk-01' }
        [pscustomobject]@{ Name = 'bad-p-quotes-trailing-backslash'; Args = @('plan', 'hba1c-follow-up', 'Patient/due', '-p', 'say "hi" C:\x\')
            ExpectLine = 'Bad -p argument: ' + $badP + 'say "hi" C:\x\' }
        [pscustomobject]@{ Name = 'bad-p-spaces'; Args = @('plan', 'hba1c-follow-up', 'Patient/due', '-p', 'two  spaces and tab	here')
            ExpectLine = 'Bad -p argument: ' + $badP + 'two  spaces and tab	here' }
        [pscustomobject]@{ Name = 'bad-p-empty-argument'; Args = @('plan', 'hba1c-follow-up', 'Patient/due', '-p', '')
            ExpectLine = 'Bad -p argument: ' + $badP }
    )
}
$skills += [pscustomobject]@{
    Name = 'questionnaire'
    Project = $qProject
    RunPs1 = Get-RepoPath 'skills\questionnaire\scripts\sdc\run.ps1'
    RunSh = Get-RepoPath 'skills\questionnaire\scripts\sdc\run.sh'
    Present = $qOk
    Why = 'fixture evals/questionnaire/reference/tk-01 (Questionnaire intake, Patient intake-1) is missing'
    Scenarios = @(
        [pscustomobject]@{ Name = 'populate-intake'; Args = @('populate', 'intake', 'Patient/intake-1'); ExpectLine = $null }
    )
}

Add-Out 'Fixtures (read only; nothing is created or modified in the repo):'
Add-Out '- plan-definition: evals/plan-definition/reference/tk-01, `plan hba1c-follow-up Patient/due`'
Add-Out '- questionnaire: evals/questionnaire/reference/tk-01, `populate intake Patient/intake-1` (Questionnaire/intake, Patient/intake-1)'
Add-Out '- Parameter-echo fixture: NONE exists. No PlanDefinition dynamicValue or other fixture copies a CQL parameter into its output'
Add-Out '  (the 2026-11-24 "inputs" probe only lists action inputs), and none is created. Argument fidelity is therefore checked'
Add-Out '  with the bad-p scenarios: Apply.java rejects a malformed -p value and prints it back verbatim on stderr. The questionnaire'
Add-Out '  script echoes no argument, so it gets only the populate scenario. The pytest Invoke-NativeExact tests (real process,'
Add-Out '  MSVCRT parsing) remain the main fidelity evidence.'
Add-Out ''
Add-Out ('Routes available: a=' + [bool]$Ps51 + ', b=' + [bool]$Pwsh + ', c=' + [bool]$Pwsh + ', d=' + [bool]($script:OnWindows -and $Ps51) + ', e=' + [bool]$Bash)
Add-Out 'The first run.ps1 call of each skill downloads Maven dependencies, so route elapsed times of the first scenario include that.'

foreach ($skill in $skills) {
    if (-not $HaveJava) {
        foreach ($sc in $skill.Scenarios) {
            Add-Result 'run' ($skill.Name + ' / ' + $sc.Name) 'SKIP' ('missing prerequisite: ' + ($missing -join ', '))
        }
        continue
    }
    if (-not $skill.Present) {
        foreach ($sc in $skill.Scenarios) { Add-Result 'run' ($skill.Name + ' / ' + $sc.Name) 'SKIP' $skill.Why }
        continue
    }
    foreach ($sc in $skill.Scenarios) {
        try {
            Invoke-Scenario -Skill $skill -Scenario $sc
        } catch {
            Add-Out ('Check crashed: ' + $_.Exception.Message)
            Add-Out ($_.ScriptStackTrace)
            Add-Result 'run' ($skill.Name + ' / ' + $sc.Name) 'FAIL' ('smoke script error: ' + $_.Exception.Message)
        }
    }
}
if (-not $HaveJava) { Add-Out ('SKIP: run.ps1 checks need java, javac and mvn; missing: ' + ($missing -join ', ')) }

# ---------------------------------------------------------------- 4. build-kb

Add-Heading '4. build-kb (skills/cpg/scripts/build-kb.ps1)'
if (-not $IncludeBuildKb) {
    Add-Out 'SKIP: pass -IncludeBuildKb to run these (they download packages and rebuild the git-ignored skills/cpg/resources/profiles/).'
    foreach ($n in @('build-kb under 5.1', 'build-kb under pwsh', 'build-kb under 5.1, CQF_SKILLS_NO_TAR=1')) {
        Add-Result 'build-kb' $n 'SKIP' 'not requested (-IncludeBuildKb)'
    }
} else {
    $kb = Get-RepoPath 'skills\cpg\scripts\build-kb.ps1'
    $kbCases = @(
        @{ Name = 'build-kb under 5.1'; Exe = $Ps51; Why = 'Windows PowerShell 5.1 not available'; Env = $null }
        @{ Name = 'build-kb under pwsh'; Exe = $Pwsh; Why = 'pwsh not found'; Env = $null }
        @{ Name = 'build-kb under 5.1, CQF_SKILLS_NO_TAR=1'; Exe = $Ps51; Why = 'Windows PowerShell 5.1 not available'; Env = @{ CQF_SKILLS_NO_TAR = '1' } }
    )
    foreach ($case in $kbCases) {
        if (-not $case.Exe) { Add-Result 'build-kb' $case.Name 'SKIP' $case.Why; continue }
        if (-not $Python) { Add-Result 'build-kb' $case.Name 'SKIP' 'no Python 3 found'; continue }
        Add-Out ''
        Add-Out ('### ' + $case.Name)
        $cl = Join-WindowsArguments @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $kb)
        $r = Invoke-Captured -File $case.Exe -CommandLine $cl -EnvVars $case.Env
        $ok = ($r.ExitCode -eq 0 -and -not $r.TimedOut)
        Add-CommandRecord $r (-not $ok)
        $countLines = @($r.Stdout -split "\r?\n" | Where-Object { $_ -match 'resources|files in' })
        Add-Out '- count lines printed:'
        Add-Block ($countLines -join "`n")
        if ($ok) {
            Add-Out '- stdout tail (last 15 lines):'
            Add-Block (Get-Tail $r.Stdout 15)
            Add-Result 'build-kb' $case.Name 'PASS' (($countLines | ForEach-Object { $_.Trim() }) -join '; ')
        } else {
            Add-Result 'build-kb' $case.Name 'FAIL' ('exit ' + $r.ExitCode)
        }
    }
}

# ---------------------------------------------------------------- summary

$pass = @($script:Results | Where-Object { $_.Status -eq 'PASS' }).Count
$fail = @($script:Results | Where-Object { $_.Status -eq 'FAIL' }).Count
$skip = @($script:Results | Where-Object { $_.Status -eq 'SKIP' }).Count
$info = @($script:Results | Where-Object { $_.Status -eq 'INFO' }).Count

Add-Heading 'Summary'
Add-Out '| Status | Check | Detail |'
Add-Out '|---|---|---|'
foreach ($r in $script:Results) {
    Add-Out ('| ' + $r.Status + ' | ' + $r.Name + ' | ' + ($r.Detail -replace '\|', '/' -replace "[\r\n]+", ' ') + ' |')
}
Add-Out ''
Add-Out ("PASS: $pass, FAIL: $fail, SKIP: $skip, INFO (not counted): $info")
Add-Out ('finished: ' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz'))
Add-Out ('temp folder: ' + $Work)

Write-Host ''
$script:Results | Format-Table -AutoSize Status, Name, Detail | Out-String -Width 200 | Write-Host
Write-Host "PASS: $pass, FAIL: $fail, SKIP: $skip, INFO: $info"
Write-Host "Results file: $OutFile"
Write-Host "Temp folder:  $Work"
if ($fail -gt 0) { exit 1 }
exit 0
