<#
.SYNOPSIS
Run PlanDefinition or ActivityDefinition $apply with clinical-reasoning (Windows equivalent of run.sh).

.DESCRIPTION
Runs PlanDefinition or ActivityDefinition $apply with clinical-reasoning (the version in pom.xml) on a
folder in IG layout (input/resources, input/tests, input/vocabulary), and prints the result as JSON.

Usage:
  scripts/apply/run.ps1 PROJECT plan|r5|activity ID SUBJECT [-p NAME=TYPE:VALUE]...
    plan      PlanDefinition $apply (returns a CarePlan)
    r5        PlanDefinition $r5.apply (returns Parameters with a Bundle per subject)
    activity  ActivityDefinition $apply (returns the generated resource)
    -p        a CQL parameter, passed in the operation's parameters; TYPE is a FHIR primitive type,
              for example -p "As Of=dateTime:2026-12-01" or -p "Lookback Years=integer:2"
Value set retrieves are filtered in memory, which the file repository needs (see Apply.java).

Needs Java 17+ (java and javac) and Maven (mvn). The first run downloads the dependencies into
scripts/apply/lib/, and downloads them again when pom.xml names another clinical-reasoning
version. Arguments are passed to Apply unchanged, as run.sh does.

.EXAMPLE
powershell -ExecutionPolicy Bypass -File scripts/apply/run.ps1 . plan my-plan Patient/example
#>
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Here = $PSScriptRoot
$Lib = Join-Path $Here 'lib'
$Out = Join-Path $Here 'out'
$Source = Join-Path $Here 'Apply.java'
$Class = Join-Path $Out 'Apply.class'

# Run a native command; fail if it exits non-zero. The local 'Continue' stops Windows PowerShell
# 5.1 from treating stderr output (Maven and Java warnings) as a terminating error.
function Invoke-Native([string]$FilePath, [string[]]$ArgumentList) {
    $ErrorActionPreference = 'Continue'
    & $FilePath @ArgumentList
    if ($LASTEXITCODE -ne 0) { throw "$FilePath failed with exit code $LASTEXITCODE" }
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
    Invoke-Native 'java' (@('-Dorg.slf4j.simpleLogger.defaultLogLevel=warn', '-cp', $classpath, 'Apply') + @($args))
} catch {
    [Console]::Error.WriteLine("$(Split-Path -Leaf $PSCommandPath): $($_.Exception.Message)")
    exit 1
}
