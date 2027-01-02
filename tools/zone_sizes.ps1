# How big every place's zone file is (added 2026-12-30): the game drops one of more than 102400 bytes without a word (82166D38), and the place is empty: Casino Voloyal from 0.6.440 to 0.6.489.
# usage: powershell -NoProfile -ExecutionPolicy Bypass -File tools/zone_sizes.ps1 <PSUPrivateServer.exe, full path> [folder: the casino's file is written there]      ends with 1 when one is over nine tenths of it
param([string]$exe, [string]$dump)
$ErrorActionPreference = 'Stop'; $most = 102400; $warn = 92160
$a = [Reflection.Assembly]::LoadFile([IO.Path]::GetFullPath($exe)); $f = [Reflection.BindingFlags]'Static,Public,NonPublic,Instance'
$z = $a.GetTypes() | ? { $_.Name -eq 'ZoneFiles' } | select -First 1; $g = $a.GetTypes() | ? { $_.Name -eq 'Zones' } | select -First 1
$me = $z.GetMethods($f) | ? { $_.Name -eq 'ZoneNbl' -and $_.GetParameters()[0].ParameterType.Name -eq 'Map' } | select -First 1
$p = $me.GetParameters(); $k = [array]::IndexOf(@($p | % { $_.Name }), 'music'); $o = @(); $not = @()
foreach ($m in $g.GetField('Maps', $f).GetValue($null)) {
    $r = New-Object object[] $p.Count; $r[0] = $m.PSObject.BaseObject
    for ($i = 1; $i -lt $p.Count; $i++) { $d = $p[$i].DefaultValue; if ($d -ne $null) { $r[$i] = $d.PSObject.BaseObject } }
    $r[$k] = -1
    try { $b = $me.Invoke($null, $r); $o += [pscustomobject]@{ L = $b.Length; I = $m.Id; N = $m.Name }; if ($dump -and $m.Id -eq 'full-cz9300') { [IO.File]::WriteAllBytes((Join-Path $dump 'casino.nbl'), $b) } } catch { $not += $m.Id }
}
$over = @($o | ? { $_.L -gt $warn })
"$($o.Count) places, $($not.Count) not made; the largest:"; $o | sort L -desc | select -First 5 | % { "  $($_.L) $($_.I) $($_.N)" }
if ($over.Count -or $o.Count -eq 0 -or $not.Count) { "FAIL: $($over.Count) places over $warn bytes (the game takes $most), not made: $($not -join ', ')"; exit 1 }
"PASS: every place under $warn bytes (the game takes $most)"; exit 0
