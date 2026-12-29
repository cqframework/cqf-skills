<#
.SYNOPSIS
Run Questionnaire $populate, QuestionnaireResponse $extract or Questionnaire generation with
clinical-reasoning (Windows equivalent of run.sh).

.DESCRIPTION
Runs Questionnaire $populate, QuestionnaireResponse $extract or Questionnaire generation with
clinical-reasoning (the version in pom.xml) on a folder in IG layout (input/resources, input/tests,
input/vocabulary), and prints the result as JSON.

Usage:
  scripts/sdc/run.ps1 PROJECT populate QUESTIONNAIRE-ID SUBJECT [NAME=Type/id ...]
  scripts/sdc/run.ps1 PROJECT extract QUESTIONNAIRERESPONSE-ID
  scripts/sdc/run.ps1 PROJECT generate STRUCTUREDEFINITION-ID
    populate  Questionnaire $populate; each NAME=Type/id is a `context` parameter (a launch context)
    extract   QuestionnaireResponse $extract (returns a transaction Bundle)
    generate  Questionnaire $questionnaire from a profile

Needs Java 17+ (java and javac) and Maven (mvn). The first run downloads the dependencies into
scripts/sdc/lib/, and downloads them again when pom.xml names another clinical-reasoning
version. Arguments are passed to Sdc unchanged (including in Windows PowerShell 5.1), as run.sh
does.

.EXAMPLE
powershell -ExecutionPolicy Bypass -File scripts/sdc/run.ps1 . populate my-form Patient/example
#>
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Here = $PSScriptRoot
$Lib = Join-Path $Here 'lib'
$Out = Join-Path $Here 'out'
$Source = Join-Path $Here 'Sdc.java'
$Class = Join-Path $Out 'Sdc.class'

# Run a native command; fail if it exits non-zero. The local 'Continue' stops Windows PowerShell
# 5.1 from treating stderr output (Maven and Java warnings) as a terminating error.
function Invoke-Native([string]$FilePath, [string[]]$ArgumentList) {
    $ErrorActionPreference = 'Continue'
    & $FilePath @ArgumentList
    if ($LASTEXITCODE -ne 0) { throw "$FilePath failed with exit code $LASTEXITCODE" }
}

# Quote one argument for a Windows command line (MSVCRT / CommandLineToArgvW rules, which Java uses):
# empty becomes "", an argument without space, tab or " is unchanged, and any other is wrapped in quotes
# with each " escaped as \" and the backslashes before a " (or the closing quote) doubled.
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

# Like Invoke-Native, but the arguments reach the program exactly as given. Windows PowerShell 5.1 (and
# PowerShell 7 before 7.3, or with $PSNativeCommandArgumentPassing = 'Legacy') does not escape a " inside
# an argument and drops an empty one, so there the process is started with an explicitly quoted command line.
function Invoke-NativeExact([string]$FilePath, [string[]]$ArgumentList) {
    $v = $PSVersionTable.PSVersion
    $modern = ($v.Major -gt 7) -or ($v.Major -eq 7 -and $v.Minor -ge 3)
    $mode = Get-Variable -Name PSNativeCommandArgumentPassing -ErrorAction SilentlyContinue
    if ($modern -and -not ($mode -and [string]$mode.Value -eq 'Legacy')) {
        Invoke-Native $FilePath $ArgumentList
        return
    }
    $cmd = Get-Command -Name $FilePath -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $cmd) { throw "$FilePath was not found on PATH" }
    $quoted = @()
    if ($null -ne $ArgumentList) { foreach ($a in $ArgumentList) { $quoted += ConvertTo-WindowsArgument $a } }
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $cmd.Path
    $psi.Arguments = $quoted -join ' '
    $psi.UseShellExecute = $false
    # Set-Location changes $PWD, not the process directory; start the child where the shell is, as & does.
    $psi.WorkingDirectory = (Get-Location -PSProvider FileSystem).ProviderPath
    $proc = [System.Diagnostics.Process]::Start($psi)
    $proc.WaitForExit()
    $code = $proc.ExitCode
    $proc.Dispose()
    if ($code -ne 0) { throw "$FilePath failed with exit code $code" }
}

try {
    foreach ($tool in @('java', 'javac')) {
        if (-not (Get-Command -Name $tool -CommandType Application -ErrorAction SilentlyContinue)) {
            throw "$tool was not found on PATH. Install a JDK 17+ (for example https://adoptium.net/) and add its bin folder to PATH."
        }
    }
    # Download the dependencies again when pom.xml names another clinical-reasoning version.
    $pom = [IO.File]::ReadAllText((Join-Path $Here 'pom.xml'))
    $m = [regex]::Match($pom, '<artifactId>cqf-fhir-cr</artifactId><version>([^<]*)</version>')
    $ver = if ($m.Success) { $m.Groups[1].Value } else { '' }
    if (-not (Test-Path -LiteralPath (Join-Path $Lib "cqf-fhir-cr-$ver.jar") -PathType Leaf)) {
        foreach ($d in @($Lib, $Out)) { if (Test-Path -LiteralPath $d) { Remove-Item -LiteralPath $d -Recurse -Force } }
        if (-not (Get-Command -Name 'mvn' -ErrorAction SilentlyContinue)) {
            throw 'mvn was not found on PATH. Install Maven from https://maven.apache.org/download.cgi; it is needed once, to download the dependencies.'
        }
        Push-Location -LiteralPath $Here
        try {
            # Quoted so PowerShell passes each -D argument whole.
            Invoke-Native 'mvn' @('-q', 'dependency:copy-dependencies', '-DoutputDirectory=lib')
        } finally {
            Pop-Location
        }
    }
    $jars = @(Get-ChildItem -LiteralPath $Lib -File -Filter '*.jar' | Where-Object { $_.Name -clike '*.jar' } |
        Sort-Object -Property Name | ForEach-Object { $_.FullName })
    $classpath = (@($Out) + $jars) -join [IO.Path]::PathSeparator
    if (-not (Test-Path -LiteralPath $Class -PathType Leaf) -or
        (Get-Item -LiteralPath $Source).LastWriteTimeUtc -gt (Get-Item -LiteralPath $Class).LastWriteTimeUtc) {
        [void][IO.Directory]::CreateDirectory($Out)
        Invoke-Native 'javac' @('-d', $Out, '-cp', $classpath, $Source)
    }
    Invoke-NativeExact 'java' (@('-Dorg.slf4j.simpleLogger.defaultLogLevel=warn', '-cp', $classpath, 'Sdc') + @($args))
} catch {
    [Console]::Error.WriteLine("$(Split-Path -Leaf $PSCommandPath): $($_.Exception.Message)")
    exit 1
}
