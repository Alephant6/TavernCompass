# Put in place what deploy.sh brought (TavernCompass\.next), if all of it is there. What the updater had staged or on
# trial (.update) goes: the launcher would put it back over this copy. Prints "swapped".
$ProgressPreference = 'SilentlyContinue'; $ErrorActionPreference = 'Stop'
Set-Location "$env:USERPROFILE\TavernCompass"
$files = @(Get-ChildItem .next -Recurse -File -Force | Where-Object { $_.Name -ne '.count' })
if ($files.Count -ne [int](Get-Content .next\.count)) { "only $($files.Count) files came"; exit 1 }
# A running simulator locks its file: only that is stopped, and the overlay starts it again when it needs it.
if (Test-Path .next\bgsim.exe) { Get-Process bgsim -ErrorAction SilentlyContinue | Stop-Process -Force; Start-Sleep -Milliseconds 300 }
Remove-Item .next\.count
if (Test-Path .old) { Remove-Item .old -Recurse -Force }
$null = New-Item .old -ItemType Directory
# Renamed, never copied (Move-Item copies piece by piece when it cannot rename): each step happens or does not.
$here = (Get-Location).Path; $went = @(); $came = @()
function Rename($from, $to) { [IO.Directory]::Move("$here\$from", "$here\$to") }
try {
    foreach ($x in @(Get-ChildItem .next -Force -Name)) {
        if (Test-Path $x) { Rename $x ".old\$x"; $went += $x }
        Rename ".next\$x" $x; $came += $x
    }
} catch {
    $why = $_
    foreach ($x in $came) { Rename $x ".next\$x" }
    foreach ($x in $went) { Rename ".old\$x" $x }
    "put back: $why"; exit 1
}
Remove-Item .next, .old -Recurse -Force
if (Test-Path .update) { Remove-Item .update -Recurse -Force }
'swapped'
