<#
.SYNOPSIS
Run PlanDefinition or ActivityDefinition $apply with clinical-reasoning 4.13.0 (Windows equivalent of run.sh).

.DESCRIPTION
Runs PlanDefinition or ActivityDefinition $apply with clinical-reasoning 4.13.0 on a folder in IG
layout (input/resources, input/tests, input/vocabulary), and prints the result as JSON.

Usage:
  scripts/apply/run.ps1 PROJECT plan|r5|activity ID SUBJECT
    plan      PlanDefinition $apply (returns a CarePlan)
    r5        PlanDefinition $r5.apply (returns Parameters with a Bundle per subject)
    activity  ActivityDefinition $apply (returns the generated resource)

Needs Java 17+ (java and javac) and Maven (mvn). The first run downloads the dependencies into
scripts/apply/lib/. Arguments are passed to Apply unchanged, as run.sh does.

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
    if (-not (Test-Path -LiteralPath $Lib -PathType Container)) {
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
