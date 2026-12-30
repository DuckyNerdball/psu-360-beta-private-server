// The dice and the sums of server/Data/ElementDrops.cs, out of the exe itself (added 2026-12-29). usage: Odds.exe   (PSU_TEST_ELEMENTS="100 1000" raises the guns' chances)
using System; using System.Collections.Generic; using System.Linq; using System.Reflection; using PsuServer.Data; using PsuServer.Generated;
class Odds
{
    static int bad;
    static void Say(string what, long n, double chance, long got)
    {
        double want = n * chance, off = Math.Sqrt(Math.Max(1, want * (1 - chance)));
        bool ok = Math.Abs(got - want) < 4.5 * off + 1; if (!ok) bad++;
        Console.WriteLine((ok ? "  ok  " : "  BAD ") + what + ": expected " + want.ToString("0.0") + ", got " + got);
    }
    static Dictionary<int, double> Falling(int from, int to, int half) { double s = Enumerable.Range(from, to - from + 1).Sum(p => Math.Pow(.5, (p - from) / (double)half)); return Enumerable.Range(from, to - from + 1).ToDictionary(p => p, p => Math.Pow(.5, (p - from) / (double)half) / s); }
    static double Phi(double z) { double t = 1 / (1 + 0.2316419 * Math.Abs(z)), d = 0.3989422804014327 * Math.Exp(-z * z / 2), q = d * t * (0.319381530 + t * (-0.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429)))); return z >= 0 ? 1 - q : q; }
    static void Main()
    {
        var env = (Environment.GetEnvironmentVariable("PSU_TEST_ELEMENTS") ?? "").Split(' '); double chance = env[0] == "" ? ElementDropRows.GunChance : double.Parse(env[0]); long one = env.Length > 1 ? long.Parse(env[1]) : ElementDropRows.RarestOneIn;
        ulong edge = (ulong)(18446744073709551616m / ElementDropRows.RarestOneIn);
        Console.WriteLine("the rarest: " + edge + " of 2^64 numbers = " + (edge / 18446744073709551616.0 * 100).ToString("0.00000000000000000") + " % (asked: 0.0000000001 %)");
        const int N = 8000000; var guns = new long[128]; var el = new long[7];
        for (int i = 0; i < N; i++) { var g = ElementDrops.Gun(); guns[g.Item2]++; el[g.Item1]++; }
        Console.WriteLine(N + " guns, chance of an element " + chance + " %, a 50 one in " + one); double q = 1.0 / one, with = (1 - q) * chance / 100; var f = Falling(5, 49, 5);
        Say("without", N, 1 - q - with, guns[0]); Say("50 %", N, q, guns[50]); Say("5 to 9", N, with * f.Where(x => x.Key < 10).Sum(x => x.Value), guns.Skip(5).Take(5).Sum()); Say("30 or more, 50 not counted", N, with * f.Where(x => x.Key >= 30).Sum(x => x.Value), guns.Skip(30).Take(20).Sum());
        Say("40 or more, 50 not counted", N, with * f.Where(x => x.Key >= 40).Sum(x => x.Value), guns.Skip(40).Take(10).Sum()); Say("49", N, with * f[49], guns[49]); Say("anything else", N, 0, guns[1] + guns[2] + guns[3] + guns[4] + guns.Skip(51).Sum());
        for (int e = 1; e <= 6; e++) Say("element " + e, N, (q + with) / 6, el[e]);
        foreach (uint code in new uint[] { 0x02010900, 0x02010901, 0x02010902, 0x02010100 })
        {
            int least; int own = BagFile.OwnElementOf(code, out least); const int M = 3000000; var a = new long[128]; Array.Clear(el, 0, 7);
            for (int i = 0; i < M; i++) { var g = ElementDrops.Shield(code); a[g.Item2]++; el[g.Item1]++; }
            Console.WriteLine(M + " shields " + code.ToString("x8") + (own > 0 ? ", which has element " + own + " at " + least + " %" : "")); if (own > 0) { Say("its own element", M, 1, el[own]); Say("less than its own", M, 0, a.Take(least).Sum()); continue; }
            var row = ElementDropRows.ByMaker[code & 3]; for (int e = 0; e <= 6; e++) Say(e == 0 ? "without" : "element " + e, M, row[e] / 100, el[e]);
            // Infinity's bell cut to whole numbers: v = trunc(12.82 z + 25.5); 1 to 60 as thrown, the rest again as 10 to 59
            double sd = 50 / 3.9, w = 1 - row[0] / 100, inside = Phi((61 - 25.5) / sd) - Phi((1 - 25.5) / sd); Func<int, int, double> bell = (x, y) => Phi((y + 1 - 25.5) / sd) - Phi((x - 25.5) / sd) + (1 - inside) * Math.Max(0, Math.Min(y, 59) - Math.Max(x, 10) + 1) / 50.0;
            double past = ElementDropRows.ArmorPast ? ElementDropRows.PastChance / 100 : 0; var t = Falling(61, 100, 6);
            Say("1 to 19", M, w * (1 - past) * bell(1, 19), a.Skip(1).Take(19).Sum()); Say("50 to 60", M, w * (1 - past) * bell(50, 60), a.Skip(50).Take(11).Sum()); Say("61 to 100", M, w * past, a.Skip(61).Sum()); Say("90 or more", M, w * past * t.Where(x => x.Key >= 90).Sum(x => x.Value), a.Skip(90).Sum()); Say("100", M, w * past * t[100], a[100]);
        }
        Table(); Console.WriteLine(bad == 0 ? "PASS" : bad + " wrong"); Environment.Exit(bad == 0 ? 0 : 1);
    }
    static readonly byte Fire = 1, Ice = 9, Light = 4;
    /// <summary>One shot as the server counts it, without miss or critical: attack x percent x elements - defence, a fifth of it.</summary>
    static int Shot(int atp, int pct, int bulletElement, int bulletPercent, int gunNumber, int gunPercent, int creature, int creaturePercent, int dfp)
    {
        var a = new Combat.Stats { Element = bulletElement, ElementPercent = bulletPercent }; ElementDrops.Mark(a, new BagItem { Code = 0x010e0903, Type = 1, Element = gunNumber, ElementPercent = gunPercent });
        return Math.Max(0, (int)((atp * pct / 100 * Combat.ElementFactor(a, new Combat.Stats { Element = creature, ElementPercent = creaturePercent }) - dfp) * 0.2));
    }
    static void Table()
    {
        foreach (var gun in new[] { new { Name = "Holy Ray +10, Burning Shot 30", Atp = 2257, Pct = 160, El = 39 }, new { Name = "Love Inferno +10, Burning Prism 30", Atp = 3000, Pct = 149, El = 39 }, new { Name = "Varista +10, Burning Hit 30", Atp = 1728, Pct = 165, El = 45 } })
        {
            Console.WriteLine(gun.Name + " (gun without an element | 18 % | 49 % | 50 %)");
            Action<string, int, int, int, int> line = (what, pct, bullet, own, foe) => Console.WriteLine("  " + what.PadRight(66) + string.Join(" | ", new[] { 0, 18, 49, 50 }.Select(p => Shot(gun.Atp, pct, bullet, bullet == 0 ? 0 : gun.El, p == 0 ? 0 : own, p, foe, 0, 372).ToString().PadLeft(5))));
            line("plain shot, creature without an element", 100, 0, 1, 0); line("plain shot, gun right (fire at ice)", 100, 0, 1, Ice); line("plain shot, gun wrong (fire at fire)", 100, 0, 1, Fire);
            line("fire bullet, creature without an element", gun.Pct, Fire, 1, 0); line("same: fire gun, fire bullet, at ice", gun.Pct, Fire, 1, Ice); line("same: fire gun, fire bullet, at fire", gun.Pct, Fire, 1, Fire);
            line("split: dark gun, fire bullet, at ice (only the bullet right)", gun.Pct, Fire, 6, Ice); line("split: dark gun, fire bullet, at light (only the gun right)", gun.Pct, Fire, 6, Light); line("split: dark gun, fire bullet, at fire (only the bullet wrong)", gun.Pct, Fire, 6, Fire);
            line("split: ice gun, fire bullet, at ice (bullet right, gun wrong)", gun.Pct, Fire, 2, Ice); line("split: ice gun, fire bullet, at fire (gun right, bullet wrong)", gun.Pct, Fire, 2, Fire);
        }
        // a gun without one of its own: the very factor of before, for every pair and percent
        int n = 0; foreach (var x in Zones.ElementBytes.Values.Concat(new[] { 0 })) foreach (var y in Zones.ElementBytes.Values.Concat(new[] { 0 })) for (int p = 0; p <= 127; p += 7) for (int r = 0; r <= 100; r += 5)
        {
            var a = new Combat.Stats { Element = x, ElementPercent = p }; ElementDrops.Mark(a, new BagItem { Code = 0x010e0903, Type = 1 }); double was = (x & y & 7) == 0 ? 1 : ((x ^ y) & 8) != 0 ? 1 + (Math.Min(100, p) + r) / 100.0 : 1 - (Math.Min(100, p) + r) / 100.0;
            n++; if (a.Both != null || Combat.ElementFactor(a, new Combat.Stats { Element = y, ElementPercent = r }) != was) bad++;
        }
        Console.WriteLine("guns without an element: " + n + " pairs as before");
    }
}
