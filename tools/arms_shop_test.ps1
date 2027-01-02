# Where the parts of Gawik's shop come from, by the server's own code (added 2026-12-30): every row of arms_shop.json's drops thrown 200,000 times in a mission it belongs to, one below its level and in another mission; what an S
# gives; the elements and percents of a trade.   usage: powershell -NoProfile -ExecutionPolicy Bypass -File tools/arms_shop_test.ps1 <PSUPrivateServer.exe, full path>      no server is started
param([string]$exe)
$ErrorActionPreference = 'Stop'; $exe = [IO.Path]::GetFullPath($exe)
$code = @'
using System; using System.Collections.Generic; using System.Linq; using PsuServer.Data; using PsuServer.Generated;
public static class ArmsTest
{
    static int bad;
    static void Say(bool ok, string what) { if (!ok) bad++; Console.WriteLine((ok ? "PASS " : "FAIL ") + what); }
    static void In(string mission, int level) { Counters.Missions = new[] { new Counters.Mission { Quest = 77, Group = mission, Rank = "A", EnemyLevel = level, Title = mission } }; }
    public static int Run()
    {
        var dice = new Random(5); const int many = 200000;
        foreach (var d in ArmsShopRows.Drops)
        {
            string home = (d.Mission ?? "Anywhere") + " (Free)", enemy = null; Zones.Box box = null;
            if (d.Table >= 0) box = new Zones.Box { Id = "box", Table = d.Table, Type = d.Type };
            else if (d.Boss) enemy = Zones.Bosses.First(z => d.From == "*" ? z.Moves == "de-ragan" : z.Moves == d.From).Id;
            else enemy = d.From == "*" ? "rappy" : d.From;
            Func<string, int, int[]> thrown = (mission, level) =>
            {
                In(mission, level); int won = 0, least = 999, most = 0;
                for (int i = 0; i < many; i++) foreach (var x in ArmsShop.Drops(enemy, level, box, 77, dice)) if (x.Code == d.Code) { won++; least = Math.Min(least, x.Amount); most = Math.Max(most, x.Amount); }
                return new[] { won, least, most };
            };
            var at = thrown(home, d.Level); double p = 100.0 * at[0] / many; bool right = Math.Abs(p - d.Percent) < 0.5 && at[1] == d.Count && at[2] == d.CountMax;
            int under = d.Level > 1 ? thrown(home, d.Level - 1)[0] : 0, elsewhere = d.Mission != null ? thrown("Unsafe Passage", d.Level)[0] : 0;
            Say(right && under == 0 && elsewhere == 0, d.Name + " from " + (d.Table >= 0 ? "the box " + d.Table + "." + d.Type : (d.Boss ? "boss " : "") + d.From) + (d.Mission != null ? " in " + d.Mission : "") + ": " + p.ToString("0.00") + " % of " + d.Percent + ", " + at[1] + " to " + at[2] + (d.Level > 1 ? "; none at level " + (d.Level - 1) : ""));
        }
        In("Unsafe Passage", 200); Say(ArmsShop.Drops("pannon", 200, null, 77, dice).Count == 0 && ArmsShop.Drops("", 200, null, 77, dice).Count == 0 && ArmsShop.Drops(null, 0, new Zones.Box { Table = 0, Type = 0 }, 77, dice).Count == 0, "a Pannon, nobody and a plain box: nothing");
        Func<string, int, string, string> clear = (m, level, rank) => string.Join(",", ArmsShop.Clears(new Counters.Mission { Group = m, EnemyLevel = level }, rank).Select(x => x.Name + " x" + x.Count));
        Say(clear("The Dual Sentinel (Free)", 70, "S") == "Edel Harp x1" && clear("SEED Awakened 2", 70, "S") == "Edel Elym x1", "rank S gives Edel Harp in The Dual Sentinel, Edel Elym in SEED Awakened");
        Say(clear("The Dual Sentinel (Free)", 70, "A") == "" && clear("The Dual Sentinel 2", 45, "S") == "" && clear("White Beast 2", 110, "S") == "", "not for an A, not at level 45, not elsewhere");
        var chainsawd = ArmsShopRows.Trades.First(t => t.Id == "chainsawd"); var falclaw = ArmsShopRows.Trades.First(t => t.Id == "falclaw"); var neiclaw = ArmsShopRows.Trades.First(t => t.Id == "neiclaw");
        var old = new BagItem { Code = 0x01010D03, Count = 1, Type = 1, Element = 3, ElementPercent = 45 };
        var a = Enumerable.Range(0, many).Select(i => ArmsShop.Roll(chainsawd, old)).ToArray(); var b = Enumerable.Range(0, many).Select(i => ArmsShop.Roll(falclaw, old)).ToArray();
        Say(a.All(r => r.Item2 >= 55 && r.Item2 <= 80) && a.Select(r => r.Item1).Distinct().OrderBy(x => x).SequenceEqual(new[] { 1, 2, 3, 4, 5, 6 }), "a Chainsawd of 45 % becomes 55 to 80 %, any of six elements");
        Say(ArmsShopRows.Percents.All(p => Math.Abs(100.0 * b.Count(r => r.Item2 == p.Key) / many - p.Value) < 0.6), "Falclaw: " + string.Join(", ", ArmsShopRows.Percents.Select(p => p.Key + " % " + (100.0 * b.Count(r => r.Item2 == p.Key) / many).ToString("0.0") + " of 100")));
        Say(Enumerable.Range(1, 6).All(e => Math.Abs(100.0 * b.Count(r => r.Item1 == e) / many - 100.0 / 6) < 0.6), "each element as often"); Say(Enumerable.Range(0, 1000).All(i => ArmsShop.Roll(neiclaw, old).Item1 == 1), "Neiclaw is always fire");
        Say(ArmsShop.Roll(ArmsShopRows.Trades.First(t => t.Id == "edel-fucil"), null).Item1 == 0, "a gun gets no element");
        Console.WriteLine(bad == 0 ? "ALL PASS" : bad + " FAILED"); return bad;
    }
}
'@
[Reflection.Assembly]::LoadFrom($exe) | Out-Null
$to = New-Object CodeDom.Compiler.CompilerParameters; $to.GenerateInMemory = $true; 'System.dll', 'System.Core.dll', $exe | % { [void]$to.ReferencedAssemblies.Add($_) }
$made = (New-Object Microsoft.CSharp.CSharpCodeProvider).CompileAssemblyFromSource($to, $code)
if ($made.Errors.HasErrors) { $made.Errors | select -First 8 | % { "$($_.Line): $($_.ErrorText)" }; exit 1 }
exit $made.CompiledAssembly.GetType('ArmsTest').GetMethod('Run').Invoke($null, $null)
