# Prints "playing" while a game is going on: Hearthstone runs, and the last thing its newest log says of a game is that one began.
$ProgressPreference = 'SilentlyContinue'
$hs = Get-Process Hearthstone -ErrorAction SilentlyContinue | Select-Object -First 1
if ($hs) {
    $root = if ($hs.Path) { Split-Path $hs.Path } else { "${env:ProgramFiles(x86)}\Hearthstone" }
    $log = Get-ChildItem "$root\Logs\*\Power.log" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1
    if ($log) {
        $last = Select-String -Path $log.FullName -Pattern 'GameState\.DebugPrintPower\(\) - +(CREATE_GAME|TAG_CHANGE Entity=GameEntity tag=STATE value=COMPLETE)' | Select-Object -Last 1
        if ($last -and $last.Line -match 'CREATE_GAME') { 'playing' }
    }
}
