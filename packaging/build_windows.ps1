# Builds a folder that runs with Python's own signed pythonw.exe, so there is no unknown .exe in it.
$ErrorActionPreference = "Stop"
$version = "3.12.10"
$out = "dist\FillerWordTracker"
New-Item -ItemType Directory -Force "$out\python" | Out-Null
Invoke-WebRequest "https://www.python.org/ftp/python/$version/python-$version-embed-amd64.zip" -OutFile python-embed.zip
Expand-Archive python-embed.zip "$out\python" -Force
foreach ($exe in "python.exe", "pythonw.exe") {
    $sig = Get-AuthenticodeSignature "$out\python\$exe"
    Write-Host "$exe signature: $($sig.Status), $($sig.SignerCertificate.Subject)"
    if ($sig.Status -ne "Valid") { throw "$exe is not validly signed" }
}
Set-Content "$out\python\python312._pth" "python312.zip`n.`n..\libraries`n..`n"
pip install --quiet --target "$out\libraries" -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "pip failed" }
# Developer tools and leftovers the app never uses, including every other .exe.
Get-ChildItem "$out\libraries" -Recurse -Filter *.exe | Remove-Item -Force
foreach ($d in "bin", "PySide6\qml", "PySide6\translations", "PySide6\include", "PySide6\typesystems", "PySide6\metatypes", "numpy\_core\tests") {
    Remove-Item "$out\libraries\$d" -Recurse -Force -ErrorAction SilentlyContinue
}
Copy-Item filler_tracker, model "$out\" -Recurse
Get-ChildItem $out -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force
Copy-Item LICENSE, MODEL-CREDITS.txt, "packaging\Start Filler Word Tracker.bat" $out
Write-Host "exe files:"; Get-ChildItem $out -Recurse -Filter *.exe | ForEach-Object { Write-Host "  $($_.FullName)" }
