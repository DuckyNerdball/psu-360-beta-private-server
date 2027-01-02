# What the running game has made in the place the player stands in, counted by kind, by the Memory Profiler's own reader (added 2026-12-30). Reading only: the emulator is opened without the right to write.
# usage: powershell -NoProfile -ExecutionPolicy Bypass -File tools/profile_place.ps1 <Memory Profiler.exe> [part of a kind's name: these are listed one by one]
param([string]$exe, [string]$show)
$ErrorActionPreference = 'Stop'; $a = [Reflection.Assembly]::LoadFile([IO.Path]::GetFullPath($exe)); $f = [Reflection.BindingFlags]'Static,Instance,Public,NonPublic'
$gm = $a.GetType('MemoryProfiler.GameMemory'); $p = Get-Process xenia_canary_netplay -ErrorAction SilentlyContinue | select -First 1
if (!$p) { 'the emulator is not running'; exit 1 }
$h = $gm.GetMethod('OpenProcess', $f).Invoke($null, @(0x410, $false, $p.Id))      # VmRead | QueryInfo
$m = $gm.GetConstructors($f)[0].Invoke([object[]]@($p.PSObject.BaseObject, $h, $false)); $w = $a.GetType('MemoryProfiler.Walker'); $l = $w.GetMethod('Walk', $f).Invoke([Activator]::CreateInstance($w, $true), [object[]]@($m.PSObject.BaseObject))
$t = $a.GetType('MemoryProfiler.TaskInfo'); $c = $t.GetField('Class', $f); $rows = foreach ($x in $l) { $c.GetValue($x) }
"$(@($l).Count) objects"; $rows | group | sort Count -desc | % { "  $($_.Count) $($_.Name)" }
if ($show) { foreach ($x in $l) { if ($c.GetValue($x) -like "*$show*") { "$($c.GetValue($x)) $('{0:X8}' -f $t.GetField('Addr',$f).GetValue($x)) $($t.GetField('Name',$f).GetValue($x)) at $($t.GetField('X',$f).GetValue($x)), $($t.GetField('Y',$f).GetValue($x)), $($t.GetField('Z',$f).GetValue($x))" } } }
$m.Dispose()
