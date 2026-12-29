"""Regression tests for the three pieces of logic the PowerShell scripts repeat inline.

Each script is self-contained (no shared module), so the same function is copied into many files. This test
loads the functions out of each copy with the PowerShell AST (it never runs the script body) and checks every
copy the same way, which also catches the copies drifting apart:

* Expand-TgzDotNet (the fallback extractor used when tar.exe is missing) refuses unsafe archive entries
  and writes nothing outside the destination.
* Find-Python / Test-Python accept a working Python even when its path contains "WindowsApps", reject
  one that fails --version (the Microsoft Store placeholder exits 9009), and keep looking past a failing
  match to a working one later on PATH.
* ConvertTo-WindowsArgument / Invoke-NativeExact (the final java call of the two run.ps1 scripts) hand
  every argument to the program exactly as given, even where PowerShell would mangle it: embedded quotes
  and empty strings under Windows PowerShell 5.1 or $PSNativeCommandArgumentPassing = 'Legacy'.

Runs every test under `pwsh` (PowerShell 7+) and, on Windows, also under Windows PowerShell 5.1 (`powershell.exe`).
Skipped only when no PowerShell is found. Runs on macOS, Linux and Windows.
"""
from __future__ import annotations

import gzip
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def find_shells() -> tuple[list[tuple[str, str]], str]:
    """Returns ([(id, exe)], description of where it looked)."""
    shells, looked = [], ["PATH"]
    pwsh = shutil.which("pwsh")
    if os.name == "nt":
        for var in ("ProgramFiles", "ProgramW6432"):
            base = os.environ.get(var)
            if base:
                looked.append(str(Path(base) / "PowerShell" / "7" / "pwsh.exe"))
                if not pwsh and (Path(base) / "PowerShell" / "7" / "pwsh.exe").is_file():
                    pwsh = str(Path(base) / "PowerShell" / "7" / "pwsh.exe")
    if pwsh:
        shells.append(("pwsh", pwsh))
    if os.name == "nt":
        ps51 = shutil.which("powershell.exe")
        fallback = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
        looked.append(str(fallback))
        if not ps51 and fallback.is_file():
            ps51 = str(fallback)
        if ps51:
            shells.append(("ps51", ps51))
    return shells, ", ".join(looked)


SHELLS, SHELLS_LOOKED = find_shells()
SHELL = None  # (id, exe) of the shell the current test runs under, set by the autouse fixture


@pytest.fixture(params=SHELLS or [("none", None)], ids=lambda s: s[0], autouse=True)
def shell(request):
    global SHELL
    if request.param[1] is None:
        pytest.skip(f"no PowerShell found (looked for pwsh and, on Windows, powershell.exe in: {SHELLS_LOOKED})")
    SHELL = request.param
    return SHELL

TAR_SCRIPTS = sorted(
    [p for p in ROOT.glob("skills/*/scripts/build-kb.ps1")]
    + [ROOT / "skills/cql/scripts/fetch-spec.ps1", ROOT / "skills/ig-publisher/scripts/fetch-sources.ps1"]
)
PYTHON_SCRIPTS = [p for p in TAR_SCRIPTS if "ig-publisher" not in p.parts]
RUN_SCRIPTS = [ROOT / "skills/plan-definition/scripts/apply/run.ps1", ROOT / "skills/questionnaire/scripts/sdc/run.ps1"]

# Dot-sources every function definition in the script (not its main body), then runs the case.
DRIVER = r"""
param([string]$Script, [string]$Case, [string]$Arg1, [string]$Arg2)
$ErrorActionPreference = 'Stop'
$errs = $null; $tokens = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($Script, [ref]$tokens, [ref]$errs)
if ($errs -and $errs.Count) { throw "Parse errors: $($errs[0].Message)" }
$fns = $ast.FindAll({ param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] }, $true)
foreach ($f in $fns) { . ([scriptblock]::Create($f.Extent.Text)) }
try {
    if ($Case -eq 'extract') {
        Expand-TgzDotNet -Archive $Arg1 -Destination $Arg2 -StripComponents 1
    } elseif ($Case -eq 'quote' -or $Case -eq 'exact') {
        # Arg1 is a JSON file: {"items": [...], "exe": "...", "legacy": true|false, "cwd": "..."}. A file, because empty and
        # quoted arguments cannot survive this driver's own command line under Windows PowerShell 5.1.
        $cfg = Get-Content -Raw -LiteralPath $Arg1 -Encoding UTF8 | ConvertFrom-Json
        $items = [string[]]@($cfg.items)
        if ($Case -eq 'quote') {
            $out = @(foreach ($i in $items) { ConvertTo-WindowsArgument $i })
            Write-Output ('JSON ' + (ConvertTo-Json -Compress -InputObject $out))
        } else {
            if ($cfg.legacy) { $PSNativeCommandArgumentPassing = 'Legacy' }
            if ($cfg.cwd) { Set-Location -LiteralPath $cfg.cwd }
            Invoke-NativeExact $cfg.exe $items
        }
    } else {
        $r = Find-Python
        Write-Output "FOUND $($r.Exe)"
    }
    exit 0
} catch {
    Write-Output "THREW $($_.Exception.Message)"
    exit 3
}
"""


def run_driver(tmp_path: Path, script: Path, case: str, arg1: str = "", arg2: str = "", env=None):
    driver = tmp_path / "driver.ps1"
    driver.write_text(DRIVER, encoding="utf-8")
    full_env = dict(os.environ)
    full_env.update(env or {})
    policy = ["-ExecutionPolicy", "Bypass"] if SHELL[0] == "ps51" else []
    return subprocess.run(
        [SHELL[1], "-NoProfile", "-NonInteractive", *policy, "-File", str(driver), str(script), case, arg1, arg2],
        capture_output=True, text=True, env=full_env, timeout=120,
    )


def run_json_driver(tmp_path: Path, script: Path, case: str, cfg: dict):
    cfg_file = tmp_path / "cfg.json"
    cfg_file.write_text(json.dumps(cfg), encoding="utf-8")
    return run_driver(tmp_path, script, case, str(cfg_file), "x")


def make_tgz(path: Path, names: list[str]) -> None:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.USTAR_FORMAT) as tf:
        for name in names:
            data = b"data"
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
    path.write_bytes(gzip.compress(buf.getvalue()))


def files_under(d: Path) -> set[Path]:
    return {p for p in d.rglob("*") if p.is_file()}


def script_id(p: Path) -> str:
    return p.parts[-3]


UNSAFE = [
    "package/..\\..\\..\\evil.txt",
    "package/a:stream",
    "package/sub/../../evil.txt",
    "package/sub\\..\\..\\evil.txt",
    "package/con.txt",
    "package/NUL",
    "package/trailingdot.",
    "package/trailingspace ",
    "/abs/evil.txt",
    "\\abs\\evil.txt",
    "C:\\evil.txt",
]


@pytest.mark.parametrize("script", TAR_SCRIPTS, ids=script_id)
def test_benign_archive_extracts(tmp_path, script):
    archive = tmp_path / "ok.tgz"
    make_tgz(archive, ["package/ok.txt", "package/sub/inner.txt"])
    dest = tmp_path / "out"
    dest.mkdir()
    r = run_driver(tmp_path, script, "extract", str(archive), str(dest))
    assert r.returncode == 0, r.stdout + r.stderr
    assert (dest / "ok.txt").read_bytes() == b"data"
    assert (dest / "sub" / "inner.txt").read_bytes() == b"data"


@pytest.mark.parametrize("entry", UNSAFE, ids=lambda e: e.replace("/", "_").replace("\\", "_").replace(":", "_"))
@pytest.mark.parametrize("script", TAR_SCRIPTS, ids=script_id)
def test_unsafe_entry_refused(tmp_path, script, entry):
    # Three levels deep, so ..\..\.. stays inside the sandbox and any escape is visible.
    dest = tmp_path / "sandbox" / "a" / "b" / "out"
    dest.mkdir(parents=True)
    archive = tmp_path / "evil.tgz"
    make_tgz(archive, [entry])
    r = run_driver(tmp_path, script, "extract", str(archive), str(dest))
    assert r.returncode != 0 and "Refusing unsafe path" in r.stdout, r.stdout + r.stderr
    outside = {p for p in files_under(tmp_path / "sandbox") if dest not in p.parents}
    assert not outside, f"wrote outside the destination: {outside}"
    assert not files_under(dest), f"wrote inside the destination: {files_under(dest)}"


def fake_python(directory: Path, version_output: str, exit_code: int) -> Path:
    directory.mkdir(parents=True)
    if os.name == "nt":
        exe = directory / "python.cmd"
        exe.write_text(f"@echo off\r\necho {version_output}\r\nexit /b {exit_code}\r\n", encoding="ascii")
    else:
        exe = directory / "python"
        exe.write_text(f"#!/bin/sh\necho '{version_output}'\nexit {exit_code}\n", encoding="ascii")
        exe.chmod(exe.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return exe


@pytest.mark.parametrize("script", PYTHON_SCRIPTS, ids=script_id)
def test_python_under_windowsapps_is_accepted(tmp_path, script):
    exe = fake_python(tmp_path / "Local" / "Microsoft" / "WindowsApps" / "PythonX", "Python 3.12.0", 0)
    r = run_driver(tmp_path, script, "python", env={"PYTHON": str(exe)})
    assert r.returncode == 0 and r.stdout.startswith("FOUND"), r.stdout + r.stderr
    assert "WindowsApps" in r.stdout


@pytest.mark.skipif(os.name == "nt", reason="PATH lookup of the fake needs a .cmd and System32 on PATH")
@pytest.mark.parametrize("script", PYTHON_SCRIPTS, ids=script_id)
def test_python_under_windowsapps_is_accepted_from_path(tmp_path, script):
    fake_python(tmp_path / "WindowsApps", "Python 3.12.0", 0)
    # python3 and py are not on this PATH, so only the fake can match.
    r = run_driver(tmp_path, script, "python", env={"PYTHON": "", "PATH": str(tmp_path / "WindowsApps")})
    assert r.returncode == 0 and r.stdout.startswith("FOUND"), r.stdout + r.stderr


@pytest.mark.skipif(os.name == "nt", reason="PATH lookup of the fake needs a .cmd and System32 on PATH")
@pytest.mark.parametrize("script", PYTHON_SCRIPTS, ids=script_id)
def test_working_python_after_placeholder_on_path_is_found(tmp_path, script):
    # The Store placeholder comes first on PATH; a real Python 3 with the same name comes after it.
    fake_python(tmp_path / "WindowsApps", "Python was not found; run without arguments", 9009)
    real = fake_python(tmp_path / "Python" / "bin", "Python 3.14.7", 0)
    path = os.pathsep.join([str(tmp_path / "WindowsApps"), str(tmp_path / "Python" / "bin")])
    r = run_driver(tmp_path, script, "python", env={"PYTHON": "", "PATH": path})
    assert r.returncode == 0 and r.stdout.strip() == f"FOUND {real}", r.stdout + r.stderr


@pytest.mark.parametrize("script", PYTHON_SCRIPTS, ids=script_id)
def test_failing_python_is_rejected(tmp_path, script):
    # What the Store placeholder does: prints "Python was not found", exits 9009 (truncated to 49 by sh).
    exe = fake_python(tmp_path / "WindowsApps" / "PythonX", "Python was not found; run without arguments", 9009)
    r = run_driver(tmp_path, script, "python", env={"PYTHON": str(exe)})
    assert r.returncode != 0 and "THREW" in r.stdout, r.stdout + r.stderr
    assert "is not used" not in r.stdout


@pytest.mark.parametrize("script", PYTHON_SCRIPTS, ids=script_id)
def test_python_2_is_rejected(tmp_path, script):
    exe = fake_python(tmp_path / "py2", "Python 2.7.18", 0)
    r = run_driver(tmp_path, script, "python", env={"PYTHON": str(exe)})
    assert r.returncode != 0 and "THREW" in r.stdout, r.stdout + r.stderr


# Arguments that must reach the program exactly as given (also the cross-platform path table).
#
# | Input                      | Quoted form                  | Why                                          |
# |----------------------------|------------------------------|----------------------------------------------|
# | As Of=dateTime:2026-12-01  | "As Of=dateTime:2026-12-01"  | spaces (a real -p value)                     |
# | a"b                        | "a\"b"                       | embedded quote without spaces                |
# | say "hi"                   | "say \"hi\""                 | embedded quotes with spaces                  |
# | (empty string)             | ""                           | 5.1 drops empty arguments                    |
# | trail\                     | trail\ (unchanged)           | trailing backslash, no quoting needed        |
# | has space\                 | "has space\\"                | trailing backslash is doubled before the "   |
# | x\"y                       | "x\\\"y"                     | backslash before a quote                     |
# | /path/to/file              | unchanged                    | macOS/Linux path                             |
# | C:\path\to\file            | unchanged                    | Windows backslash path                       |
# | C:\Program Files\x         | "C:\Program Files\x"         | Windows backslash path with a space          |
# | C:/path/to/file            | unchanged                    | Windows forward-slash path                   |
QUOTE_CASES = [
    ("As Of=dateTime:2026-12-01", r'"As Of=dateTime:2026-12-01"'),
    ('a"b', r'"a\"b"'),
    ('say "hi"', r'"say \"hi\""'),
    ("", '""'),
    ("trail\\", "trail\\"),
    ("has space\\", '"has space\\\\"'),
    ('x\\"y', r'"x\\\"y"'),
    ("/path/to/file", "/path/to/file"),
    (r"C:\path\to\file", r"C:\path\to\file"),
    (r"C:\Program Files\x", r'"C:\Program Files\x"'),
    ("C:/path/to/file", "C:/path/to/file"),
]
INPUTS = [c[0] for c in QUOTE_CASES]


def parse_windows_cmdline(cmdline: str) -> list[str]:
    """Splits an argument string the way the MSVCRT / CommandLineToArgvW rules do (no program name)."""
    args, cur, in_arg, in_quotes, i, n = [], [], False, False, 0, len(cmdline)
    while i < n:
        c = cmdline[i]
        if c == "\\":
            j = i
            while j < n and cmdline[j] == "\\":
                j += 1
            slashes = j - i
            in_arg = True
            if j < n and cmdline[j] == '"':
                cur.append("\\" * (slashes // 2))
                if slashes % 2:
                    cur.append('"')
                    i = j + 1
                else:
                    i = j  # the quote is handled as a delimiter on the next turn
            else:
                cur.append("\\" * slashes)
                i = j
            continue
        if c == '"':
            in_quotes = not in_quotes
            in_arg = True
        elif c in " \t" and not in_quotes:
            if in_arg:
                args.append("".join(cur))
                cur, in_arg = [], False
        else:
            cur.append(c)
            in_arg = True
        i += 1
    if in_arg:
        args.append("".join(cur))
    return args


def test_reference_parser():
    assert parse_windows_cmdline(r'a "b c" "" "d\"e" "f\\"') == ["a", "b c", "", 'd"e', "f\\"]


def json_line(stdout: str, prefix: str = ""):
    lines = [ln for ln in stdout.splitlines() if ln.strip()]
    assert lines, "no output"
    return json.loads(lines[-1][len(prefix):])


@pytest.mark.parametrize("script", RUN_SCRIPTS, ids=script_id)
def test_convert_to_windows_argument(tmp_path, script):
    r = run_json_driver(tmp_path, script, "quote", {"items": INPUTS})
    assert r.returncode == 0, r.stdout + r.stderr
    got = json_line(r.stdout, "JSON ")
    assert got == [expected for _, expected in QUOTE_CASES]
    assert parse_windows_cmdline(" ".join(got)) == INPUTS
    if os.name == "nt":
        for arg, quoted in zip(INPUTS, got):
            if '"' not in arg:  # list2cmdline leaves a quote-only argument unquoted; ours always quotes it
                assert quoted == subprocess.list2cmdline([arg]), arg


@pytest.mark.parametrize("legacy", [False, True], ids=["default", "legacy"])
@pytest.mark.parametrize("script", RUN_SCRIPTS, ids=script_id)
def test_invoke_native_exact_passes_arguments_unchanged(tmp_path, script, legacy):
    # legacy sets $PSNativeCommandArgumentPassing = 'Legacy' so the quoting path also runs under pwsh 7.3+.
    code = "import json,sys;print(json.dumps(sys.argv[1:]))"
    r = run_json_driver(tmp_path, script, "exact", {"items": ["-c", code, *INPUTS], "exe": sys.executable, "legacy": legacy})
    assert r.returncode == 0, r.stdout + r.stderr
    assert json_line(r.stdout) == INPUTS


@pytest.mark.parametrize("legacy", [False, True], ids=["default", "legacy"])
@pytest.mark.parametrize("script", RUN_SCRIPTS, ids=script_id)
def test_invoke_native_exact_uses_powershell_location(tmp_path, script, legacy):
    # Set-Location changes $PWD but not the process directory; the child must still start in $PWD.
    target = tmp_path / "elsewhere"
    target.mkdir()
    code = "import os;print(os.getcwd())"
    cfg = {"items": ["-c", code], "exe": sys.executable, "legacy": legacy, "cwd": str(target)}
    r = run_json_driver(tmp_path, script, "exact", cfg)
    assert r.returncode == 0, r.stdout + r.stderr
    lines = [ln for ln in r.stdout.splitlines() if ln.strip()]
    assert os.path.samefile(lines[-1], target), r.stdout


@pytest.mark.parametrize("script", RUN_SCRIPTS, ids=script_id)
def test_invoke_native_exact_fails_on_nonzero_exit(tmp_path, script):
    # The child exits 7; the driver reports a throw with its own exit code 3, so the two cannot be confused.
    r = run_json_driver(tmp_path, script, "exact", {"items": ["-c", "import sys;sys.exit(7)"], "exe": sys.executable, "legacy": True})
    assert r.returncode == 3, r.stdout + r.stderr
    assert "THREW" in r.stdout and "failed with exit code 7" in r.stdout, r.stdout + r.stderr
