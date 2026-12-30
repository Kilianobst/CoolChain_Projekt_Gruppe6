$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$doxygen = Get-Command doxygen -ErrorAction SilentlyContinue
if ($doxygen) { $exe = $doxygen.Source } else { $exe = Join-Path $env:ProgramFiles 'doxygen\bin\doxygen.exe' }
if (-not (Test-Path $exe)) { throw 'Doxygen fehlt. Bitte Doxygen installieren und erneut starten.' }
& $exe Doxyfile
if ($LASTEXITCODE -ne 0) { throw 'Doxygen meldet einen Fehler.' }
if (-not (Test-Path 'Dokumentation\html\index.html')) { throw 'HTML-Dokumentation wurde nicht gefunden.' }
Invoke-Item 'Dokumentation\html\index.html'
