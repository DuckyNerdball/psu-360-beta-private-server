// The stats the inventory window shows against the ones the server fights with, over thousands of made-up characters (added 2026-12-29): StatsCheck.exe, compiled against PSUPrivateServer.exe. PASS or FAIL and what differs.
using System; using System.Collections.Generic; using System.Linq; using System.Reflection; using PsuServer.Data; using PsuServer.Generated;
static class StatsCheck
{
    static object Call(Type t, string name, params object[] a) { return t.GetMethods(BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic).First(m => m.Name == name && m.GetParameters().Length == a.Length).Invoke(null, a); }
    static int Main()
    {
        var dice = new Random(7); int bad = 0, n = 0, guns = 0, wands = 0, plain = 0, withUnits = 0, heals = 0; var B = typeof(BagFile);
        var weapons = Shops.Catalog.Where(x => x.Code >> 24 == 1 && BagFile.DetailOf(x.Code) != null).ToList(); var lines = Shops.Catalog.Where(x => x.Code >> 24 == 2 && BagFile.DetailOf(x.Code) != null).ToList(); var units = Zones.LineUnits.Keys.ToList();
        Action<bool, string> check = (ok, what) => { if (!ok && bad++ < 12) Console.WriteLine("BAD  " + what); };
        for (n = 0; n < 6000; n++)
        {
            var row = Zones.Classes[dice.Next(Zones.Classes.Length)]; var b = new byte[0x114]; b[0x40] = (byte)row.Race; b[0x41] = (byte)row.Sex; b[0x42] = (byte)row.Job; int level = 1 + dice.Next(Zones.LevelCap);
            var c = new Character { Name = "T", Block = Convert.ToBase64String(b), Level = level, Exp = Zones.Levels[0][level - 1][0] + 5, ClassPoints = Enumerable.Range(0, 16).Select(j => dice.Next(4) == 0 ? 0 : dice.Next(60000)).ToList() };
            var w = weapons[dice.Next(weapons.Count)]; var item = new BagItem { Id = 0x1001, Code = w.Code, Name = w.Name, Type = 1, Count = 1, Equipped = dice.Next(8) == 0 ? 0 : 1, Grind = dice.Next(11) }; c.Items.Add(item);
            if (dice.Next(5) > 0) { var l = lines[dice.Next(lines.Count)]; c.Items.Add(new BagItem { Id = 0x1002, Code = l.Code, Name = l.Name, Type = 2, Count = 1, Equipped = 1 }); for (int k = 0; k < 4; k++) if (dice.Next(2) == 0) c.Items.Add(new BagItem { Id = 0x1010 + k, Code = units[dice.Next(units.Count)], Type = 8, Count = 1, Equipped = 1 }); }
            var s = StatsView.Of(c, DateTime.UtcNow); var rows = ((List<object>)s["stats"]).Cast<Dictionary<string, object>>().ToDictionary(x => (string)x["name"]); Func<string, string, int> at = (x, y) => (int)rows[x][y];
            foreach (var r in rows) check(at(r.Key, "total") == at(r.Key, "base") + at(r.Key, "typeLevel") + at(r.Key, "weapon") + at(r.Key, "line") + at(r.Key, "units"), r.Key + "'s parts don't make its sum, " + w.Name);
            var bare = BagFile.NumbersOf(c); check(at("HP", "total") == bare.Hp, "HP"); var g = BagFile.StatsOf(c, 0); check(g.Dfp == at("DFP", "total") && g.Evp == at("EVP", "total") && g.Mst == at("MST", "total") && g.Sta == at("STA", "total"), "the guard of " + level);
            if (Units.Of(c).Any) withUnits++;
            bool casts = (byte)Call(B, "ShotKind", w.Code) == 3; if (item.Equipped == 0) { check(at("ATP", "weapon") == 0 && at("TP", "weapon") == 0, "bare hands"); continue; }
            var hit = BagFile.StatsOf(c, 0x1001); var shot = MagTypes.Shot(w.Code);
            if (casts) { wands++; check(at("ATP", "weapon") == 0, "a wand's ATP");
                var resta = Zones.PhotonArts.FirstOrDefault(a => a.Name == "Resta"); if (item.Grind == 0 && resta != null && BagFile.TailByte(w.Code, 0xB) != 2) { heals++; int power = BitConverter.ToUInt16((byte[])Call(B, "ArtRow", resta, 1), 0); check(BagFile.TechnicHeal(c, resta) == Math.Max(1, at("TP", "total") * power / 100), "Resta of " + w.Name + ": " + BagFile.TechnicHeal(c, resta) + " by " + at("TP", "total") * power / 100); } }
            else { if (shot != null) guns++; else plain++; check(hit.Atp == at("ATP", "total") * (shot == null ? 100 : shot.AttackPercent) / 100 && hit.Ata == at("ATA", "total") * (shot == null ? 100 : shot.AccuracyPercent) / 100, w.Name + " +" + item.Grind + ": hits with " + hit.Atp + "/" + hit.Ata + ", shown " + at("ATP", "total") + "/" + at("ATA", "total")); }
            check(StatsView.Odd(c).Count == 0, "odd: " + string.Join("; ", StatsView.Odd(c).Select(x => x["name"] + " " + x["odd"])));
        }
        // the edges of every level and what can't be
        for (int l = 1; l <= Zones.LevelCap; l++) foreach (var e in new[] { Zones.Levels[0][l - 1][0], l < Zones.LevelCap ? Zones.Levels[0][l][0] - 1 : 2000000000 }) { var c = new Character { Name = "T", Block = Convert.ToBase64String(new byte[0x114]), Level = l, Exp = e }; check(StatsView.Odd(c).Count == 0, "level " + l + " with " + e + " EXP"); c.Level = l + 1; if (l < Zones.LevelCap) check(StatsView.Odd(c).Count == 1, "level " + (l + 1) + " with " + e + " EXP passes"); }
        // by the server's own way up: every level it gives fits
        var up = new Character { Name = "T", Block = Convert.ToBase64String(new byte[0x114]) }; for (int k = 0; k < 20000 && up.Level < Zones.LevelCap; k++) { BagFile.GiveExp(up, 1 + dice.Next(Math.Max(2, (int)Math.Min(int.MaxValue / 2, up.Exp / 20 + 60)))); check(StatsView.Odd(up).Count == 0, "gained level " + up.Level); }
        Console.WriteLine((bad == 0 ? "PASS" : "FAIL") + ": " + n + " characters (" + plain + " with a striking weapon, " + guns + " a gun, " + wands + " a wand or rod, " + heals + " heals, " + withUnits + " with units that count), every level's edges, and the way up to level " + up.Level); return bad == 0 ? 0 : 1;
    }
}
