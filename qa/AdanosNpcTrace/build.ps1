param([string]$Sdk="$PSScriptRoot\..\..\..\Adanos-Core\sdk",[switch]$Capture)
$ErrorActionPreference='Stop'
& "$Sdk\build.ps1" -Root $PSScriptRoot -Name VobLocator
Push-Location "$PSScriptRoot\build"
$previous=$env:BELIAR_NPC_TRACE
try {
    $flags='/nologo','/std:c++20','/EHsc','/utf-8','/W4','/WX','/MD','/DUNICODE','/D_UNICODE','/DNOMINMAX',"/I$Sdk"
    $libs='user32.lib','gdi32.lib','gdiplus.lib','ole32.lib','windowscodecs.lib','crypt32.lib','dwmapi.lib'
    if ($Capture) {
        & cl @flags /O2 /LD /DBELIAR_CAPTURE "/I$Sdk\.." ..\Plugin.cpp /Fo:Capture.obj /Fe:BeliarNpcCapture.addon64 @libs
        if ($LASTEXITCODE) {throw 'Capture add-on build failed'}
    }
    & cl @flags /DBELIAR_TRACE_TEST ..\Plugin.cpp /Fo:TraceTest.obj /Fe:TraceTest.exe @libs
    if ($LASTEXITCODE) {throw 'Recorder test build failed'}
    $env:BELIAR_NPC_TRACE=Join-Path $PWD ("test-"+[guid]::NewGuid()+".tsv")
    & .\TraceTest.exe
    if ($LASTEXITCODE) {throw 'Recorder test failed'}
    $rows=Get-Content -LiteralPath $env:BELIAR_NPC_TRACE -Encoding UTF8
    if ($rows.Count -ne 4 -or $rows[2] -ne "1`t0`t7`t88000`t5400`t-11300" -or $rows[3] -ne "2`t65`t7`t88026`t5400`t-11300") {
        throw 'Unexpected feet coordinates or frame sequence'
    }
    Write-Output "OK $env:BELIAR_NPC_TRACE"
} finally {
    $env:BELIAR_NPC_TRACE=$previous
    Pop-Location
}
