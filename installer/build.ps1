param(
    [string]$Python = "python",
    [string]$InnoCompiler = (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe")
)

$ErrorActionPreference = "Stop"
$buildDir = Join-Path $PSScriptRoot "build"
$buildOptions = @(
    "--noconfirm", "--distpath", $buildDir, "--workpath", (Join-Path $buildDir "work"),
    (Join-Path $PSScriptRoot "BimOn-VWorld.spec")
)
& $Python -m PyInstaller @buildOptions
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed ($LASTEXITCODE)" }

& $InnoCompiler (Join-Path $PSScriptRoot "BimOn-VWorld.iss")
if ($LASTEXITCODE -ne 0) { throw "Inno Setup compilation failed ($LASTEXITCODE)" }
