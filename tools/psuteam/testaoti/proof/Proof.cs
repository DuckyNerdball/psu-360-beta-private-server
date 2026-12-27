// What the server's weapon rules answer, printed line by line, so two builds can be compared byte for byte (added 2026-12-26). proof.sh compiles it against a server and runs it beside another.
// No network and no saves: made up characters. usage: Proof.exe <account json holding a character> <file to write>
using System; using System.Collections.Generic; using System.IO; using System.Linq; using System.Web.Script.Serialization; using PsuServer.Data; using PsuServer.Generated;
static class Proof
{
    static BagItem It(long id, uint code, int worn, List<int> technics) { return new BagItem { Id = id, Code = code, Count = 1, Type = 1, Equipped = worn, Name = "x", Grind = (int)(id % 11), PpUsed = 3, Element = 1 + (int)(code >> 8 & 3), ElementPercent = 12, Technics = technics }; }
    static string Hex(byte[] b) { return BitConverter.ToString(b).Replace("-", ""); }
    static string S(Combat.Stats s) { return string.Join(" ", new[] { s.Atp, s.Ata, s.Dfp, s.Evp, s.Luck, s.Element, s.ElementPercent, s.Tp, s.Mst, s.Sta }); }
    static void Main(string[] a)
    {
        var acc = new JavaScriptSerializer { MaxJsonLength = int.MaxValue }.Deserialize<Account>(File.ReadAllText(a[0])); var c = acc.Characters[0]; c.Level = 100; c.Items.Clear(); c.Arts.Clear();
        var codes = Zones.ItemDetails.Select(d => d.Code).Where(x => x >> 24 == 1 && ((x >> 16 & 0xFF) < 0x1A || Environment.GetEnvironmentVariable("PROOF_MAGS") == "1" && (x >> 16 & 0xFF) < 0x1C)).Distinct().OrderBy(x => x).ToList();
        foreach (var p in Zones.PhotonArts) c.Arts.Add(new KnownArt { Code = p.Code, Name = p.Name, Level = 11 });
        var hand = typeof(BagFile).GetMethod("Hand", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Static); Func<uint, int> Hand = x => (int)hand.Invoke(null, new object[] { x });
        var heal = Zones.PhotonArts.Where(p => p.Technic && (p.Name == "Resta" || p.Name == "Giresta" || p.Name == "Foie")).ToList(); var block = Convert.FromBase64String(c.Block);
        using (var w = new StreamWriter(a[1]) { NewLine = "\n" })
        {
            foreach (var code in codes)      // each weapon by itself, in the hands of every class
            {
                uint fam = code >> 16 & 0xFF; bool rod = fam == 24 || fam == 25; var bullets = Zones.PhotonArts.Where(p => p.Family == fam && p.Bullet).Take(2).Select(p => (int)(p.Code)).ToList();
                foreach (var set in rod ? heal.Select(h => new List<int> { (int)h.Code, (int)heal[0].Code, (int)heal[1].Code, (int)heal[2].Code }) : new[] { new List<int>() }.Concat(bullets.Select(b => new List<int> { b })))
                {
                    var it = It(0x1000 + (code & 0xFF), code, 1, set); c.Items.Clear(); c.Items.Add(it);
                    w.WriteLine("{0:x8} {1} held {2} wield {3} grind {4} pp {5} {6}", code, string.Join(",", set), Hex(BagFile.HeldBlock(c, it)), string.Join("", Enumerable.Range(0, 16).Select(j => BagFile.CanWield(code, j) ? "1" : "0")), BagFile.MaxGrind(code), BagFile.PpFull(it), BagFile.PpLeft(it));
                    foreach (var id in new uint[] { (uint)it.Id, (uint)it.Id | 0x20000000, 0, uint.MaxValue }) w.WriteLine("  hit {0:x} {1}", id, S(BagFile.StatsOf(c, id)));
                    foreach (var cast in new Zones.PhotonArt[] { null }.Concat(heal)) for (int beta = 0; beta < 2; beta++) { int lv; var ail = BagFile.AilmentOf(c, (uint)it.Id, cast, 3, out lv); w.WriteLine("  does {0:x} {1} {2}", BagFile.ReactionOf(c, (uint)it.Id, 0x1400, cast, 3, beta == 1), ail == null ? "-" : "some", lv); }
                }
            }
            var rods = codes.Where(x => (x >> 16 & 0xFF) >= 24 && Zones.ItemDetails.Any(d => d.Code == x)).ToList(); var rights = new uint[] { 0 }.Concat(rods).Concat(codes.Where((x, i) => i % 9 == 0 && Hand(x) != 2)).Distinct().ToList(); var lefts = new uint[] { 0 }.Concat(codes.Where(x => Hand(x) == 2)).ToList();
            foreach (var r in rights) foreach (var l in lefts) foreach (var first in heal)      // two hands: which weapon pays, which technic goes off, what it heals
            {
                bool rod = (r >> 16 & 0xFF) >= 24; if (!rod && first != heal[0]) continue; c.Items.Clear();
                if (r != 0) c.Items.Add(It(0x1001, r, 1, rod ? new List<int> { (int)first.Code, (int)heal[1].Code, (int)heal[0].Code, (int)heal[2].Code } : new List<int>())); if (l != 0) c.Items.Add(It(0x1002, l, 1, new List<int>()));
                var line = new System.Text.StringBuilder(); line.AppendFormat("{0:x8}+{1:x8}", r, l);
                foreach (int kind in new[] { 1, 2, 3, 8, 9 }) foreach (bool drawn in new[] { false, true }) { var t = BagFile.Casting(c, kind, drawn); line.Append(" | ").Append(t == null ? "-" : t.Name); foreach (int step in new[] { 0, 0x21, 0x31, 0x41 }) { int cost; var pays = BagFile.PpSpender(c, kind, step, drawn, out cost); line.Append(" ").Append(pays == null ? 0 : pays.Id).Append(":").Append(cost); } }
                w.WriteLine(line);
            }
            foreach (var r in rods) for (int job = 0; job < 16; job++) foreach (var h in heal)      // what a technic gives back, by class, own level and a partner's
            {
                c.Items.Clear(); c.Items.Add(It(0x1001, r, 1, new List<int> { (int)h.Code })); var got = new List<int>();
                foreach (int own in new[] { 1, 11, 21, 50 }) { foreach (var k in c.Arts) k.Level = own; got.Add(BagFile.TechnicHeal(c, h)); } for (int lv = 1; lv <= 30; lv++) got.Add(BagFile.TechnicHeal(c, h, lv));
                w.WriteLine("{0:x8} {1} job {2}: {3}", r, h.Name, BagFile.ClassOf(c), string.Join(" ", got)); var bytes = (byte[])block.Clone(); bytes[JobAt] = (byte)((job + 1) % 16); c.Block = Convert.ToBase64String(bytes);
            }
        }
    }
    const int JobAt = 0x42;      // the class in the character's block (BagFile.ClassOf)
}
