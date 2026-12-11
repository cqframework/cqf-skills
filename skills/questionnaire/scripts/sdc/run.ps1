<#
.SYNOPSIS
Run Questionnaire $populate, QuestionnaireResponse $extract or Questionnaire generation with
clinical-reasoning 4.13.0 (Windows equivalent of run.sh).

.DESCRIPTION
Runs Questionnaire $populate, QuestionnaireResponse $extract or Questionnaire generation with
clinical-reasoning 4.13.0 on a folder in IG layout (input/resources, input/tests,
input/vocabulary), and prints the result as JSON.

Usage:
  scripts/sdc/run.ps1 PROJECT populate QUESTIONNAIRE-ID SUBJECT [NAME=Type/id ...]
  scripts/sdc/run.ps1 PROJECT extract QUESTIONNAIRERESPONSE-ID
  scripts/sdc/run.ps1 PROJECT generate STRUCTUREDEFINITION-ID
    populate  Questionnaire $populate; each NAME=Type/id is a `context` parameter (a launch context)
    extract   QuestionnaireResponse $extract (returns a transaction Bundle)
    generate  Questionnaire $questionnaire from a profile

Needs Java 17+ (java and javac) and Maven (mvn). The first run downloads the dependencies into
scripts/sdc/lib/. Arguments are passed to Sdc unchanged, as run.sh does.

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
    Invoke-Native 'java' (@('-Dorg.slf4j.simpleLogger.defaultLogLevel=warn', '-cp', $classpath, 'Sdc') + @($args))
} catch {
    [Console]::Error.WriteLine("$(Split-Path -Leaf $PSCommandPath): $($_.Exception.Message)")
    exit 1
}
