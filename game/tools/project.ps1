param(
    [Parameter(Mandatory=$true)][string]$Godot,
    [ValidateSet('Test','Build','Play')][string]$Action='Test'
)
# Use the console editor binary (Godot 4.7.2). All project paths are relative to this script.
$ErrorActionPreference='Stop'
$project=(Get-Item -LiteralPath (Join-Path $PSScriptRoot '..')).FullName
$engine=(Get-Command $Godot -ErrorAction Stop).Source
function Invoke-Engine([string[]]$Flags) {
    & $engine --path $project @Flags
    if ($LASTEXITCODE -ne 0) {throw "Godot exited with $LASTEXITCODE"}
}
Invoke-Engine @('--headless','--editor','--import')
switch ($Action) {
    'Play' { Invoke-Engine @('--windowed') }
    'Test' {
        foreach ($test in 'free_play','gameplay_regression','route_test') {
            Invoke-Engine @('--headless','--fixed-fps','60','--audio-driver','Dummy','--script',"res://tools/$test.gd",'--','--qa')
        }
    }
    'Build' {
        $dir=New-Item -Force -ItemType Directory -Path (Join-Path $project 'build')
        Invoke-Engine @('--headless','--export-release','Windows Desktop',(Join-Path $dir.FullName 'nafrog.exe'))
    }
}
