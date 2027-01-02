using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Text;
using System.Web.Script.Serialization;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// How Portable 2 Infinity draws a Mission Code and the dungeon behind it (added 2026-12-30), the way its own program does it; the addresses are the disc's. Written after team RULES' reference generator (gen.py, itself compared with the disc's program);
    /// tools/dungeon_data.py compare sets this one beside it, field by field.
    ///
    /// The code says the maps, their order, the boss, the level and the bonuses. The seed, one for the whole party and a new one each run, says which creatures stand in the blocks: three kinds a block (0880F82C) that fit its families and into the
    /// console's memory, and for each group one of ten ways to mix them (0880D020). What a map has besides, its doors, fences, boxes and the spots of its groups, is always the same and stands ready made in Dungeons.gz (tools/dungeon_data.py pack).
    /// </summary>
    public static class DungeonMaker
    {
        /// <summary>The ordinary Mersenne twister, one word at a time (08807D18, 08807D84).</summary>
        sealed class Twister
        {
            const int Size = 624;
            readonly uint[] m = new uint[Size];
            int i;
            public Twister(uint seed) { m[0] = seed; for (int k = 1; k < Size; k++) m[k] = (uint)((m[k - 1] ^ m[k - 1] >> 30) * 0x6C078965u + k); }
            uint Next()
            {
                int j = (i + 1) % Size;
                uint y = m[i] & 0x80000000 | m[j] & 0x7FFFFFFF, v = m[(i + 397) % Size] ^ y >> 1 ^ ((m[j] & 1) != 0 ? 0x9908B0DF : 0);
                m[i] = v; i = j;
                v ^= v >> 11; v ^= v << 7 & 0x9D2C5680; v ^= v << 15 & 0xEFC60000;
                return v ^ v >> 18;
            }
            public int Below(int n) => (int)((ulong)Next() * (uint)n >> 32);
            public double Part() => (Next() & 0xFFFFFF) / 16777216.0;
            public void Shuffle<T>(List<T> l) { for (int k = 0; k < l.Count; k++) { int j = Below(l.Count); var x = l[k]; l[k] = l[j]; l[j] = x; } }      // 088137A8, 08815FE8
        }

        // ---- the tables

        sealed class Kind { public int Row, Flags; public int[] Memory, Each; }
        sealed class Mix { public int[] Counts; public int Needs, Formation, Weight; }
        sealed class Data
        {
            public Dictionary<int, (int Zone, int[] Maps)> Areas; public Dictionary<int, int[]> Bosses; public Dictionary<string, int> Weight; public Dictionary<string, List<Kind>> Kinds; public int[][][] Sizes; public List<Mix> Mixes; public int[][] Never;
            public int[][][] Levels; public int[] Base; public Dictionary<int, string> Names; public HashSet<int> Missing; public Dictionary<string, int> Class; public int[][] Cut, KindCut; public int[] Rare; public Dictionary<string, int[]> Spawns;
            public Dictionary<string, Dictionary<string, object>> Fields; public Dictionary<int, List<(int From, Dictionary<string, object> Block)>> Finals;
            public Dictionary<string, object[]> Boxes; public Dictionary<int, bool> BoxRate;
        }

        const int GateArea = 23;      // the arenas' own area, bs
        static readonly Lazy<Data> data = new Lazy<Data>(Load);
        static readonly Random dice = new Dice();

        static Data Load()
        {
            string json;
            string test = Environment.GetEnvironmentVariable("PSU_TEST_DUNGEON_DATA");      // the comparison's: a file packed since this exe was built
            using (var raw = string.IsNullOrEmpty(test) ? typeof(DungeonMaker).Assembly.GetManifestResourceStream("Dungeons.gz") : File.OpenRead(test))
            using (var zip = new GZipStream(raw, CompressionMode.Decompress))
            using (var text = new StreamReader(zip, Encoding.UTF8)) json = text.ReadToEnd();
            var d = (Dictionary<string, object>)new JavaScriptSerializer { MaxJsonLength = int.MaxValue }.DeserializeObject(json);
            Dictionary<string, object> Map(object o) => (Dictionary<string, object>)o;
            object[] L(object o) => (object[])o;
            int[] Ints(object o) => L(o).Select(x => unchecked((int)Convert.ToInt64(x))).ToArray();      // a kind's flags fill all 32 bits
            int N(string s) => int.Parse(s, CultureInfo.InvariantCulture);
            var names = Map(d["names"]).ToDictionary(x => N(x.Key), x => (string)x.Value);
            var levels = L(d["levels"]).Select(s => L(s).Select(Ints).ToArray()).ToArray();
            var classes = new Dictionary<string, int>();
            foreach (var kinds in Map(d["kinds"]).OrderBy(x => x.Key, StringComparer.Ordinal))
                foreach (var row in L(kinds.Value).Select(Ints)) { string enemy = names[levels[row[0]][0][0]]; if (!classes.ContainsKey(enemy)) classes[enemy] = N(kinds.Key.Split(':')[1]); }
            return new Data { Class = classes, Missing = new HashSet<int>(Ints(d["missing"])),
                Areas = Map(d["areas"]).ToDictionary(x => N(x.Key), x => (Convert.ToInt32(Map(x.Value)["zone"]), Ints(Map(x.Value)["maps"]))), Bosses = Map(d["bosses"]).ToDictionary(x => N(x.Key), x => Ints(x.Value)),
                Weight = Map(d["weight"]).ToDictionary(x => x.Key, x => Convert.ToInt32(x.Value)),
                Kinds = Map(d["kinds"]).ToDictionary(x => x.Key, x => L(x.Value).Select(Ints).Select(r => new Kind { Row = r[0], Flags = r[1], Memory = r.Skip(2).Take(2).ToArray(), Each = r.Skip(4).Take(2).ToArray() }).ToList()),
                Sizes = L(d["size"]).Select(s => L(s).Select(Ints).ToArray()).ToArray(), Mixes = L(d["groups"]).Select(Ints).Select(r => new Mix { Counts = r.Take(3).ToArray(), Needs = r[3], Formation = r[4], Weight = r[5] }).ToList(),
                Never = L(d["never"]).Select(Ints).ToArray(), Levels = levels, Base = Ints(d["base"]), Names = names,
                Cut = L(d["cut"]).Select(Ints).ToArray(), Rare = Ints(d["rare"]), KindCut = L(d["kind"]).Select(Ints).ToArray(), Spawns = Map(d["spawns"]).ToDictionary(x => x.Key, x => Ints(x.Value)), Fields = Map(d["fields"]).ToDictionary(x => x.Key, x => Map(x.Value)),
                Finals = Map(d["finals"]).ToDictionary(x => N(x.Key), x => L(x.Value).Select(L).Select(p => (Convert.ToInt32(p[0]), Map(p[1]))).ToList()),
                Boxes = Map(d["boxes"]).ToDictionary(x => x.Key, x => L(x.Value)), BoxRate = Map(d["box_rate"]).ToDictionary(x => N(x.Key), x => (bool)x.Value) };
        }

        // ---- a code

        /// <summary>The discs whose dungeons can be played here: every boss that has an arena and whom we have (sheet: without).</summary>
        public static List<int> Discs() => Enumerable.Range(0, InfinityDiscRows.Discs.Length).Where(n => data.Value.Finals.ContainsKey(InfinityDiscRows.Discs[n][1]) && !InfinityDiscRows.Without.Contains(InfinityDiscRows.Discs[n][1])).ToList();

        /// <summary>A new disc's code; disc: its number when that is known already, else -1, and then the one drawn. Null: there is none to be had.</summary>
        public static DiscCode Draw(ref int disc)
        {
            var all = Discs();
            if (all.Count == 0) return null;
            if (!all.Contains(disc))
            {
                int area = disc >= 0 && disc < InfinityDiscRows.Discs.Length ? InfinityDiscRows.Discs[disc][0] : 0;
                var near = all.Where(n => InfinityDiscRows.Discs[n][0] == area).ToList();      // one whose boss we lack: another of its area
                if (near.Count > 0) all = near;
                disc = all[dice.Next(all.Count)];
            }
            return Draw(disc, (uint)dice.Next());
        }

        /// <summary>What the PSP throws into a disc as it drops (08ABCA48). Its number gives the area, the boss and the first family.</summary>
        static DiscCode Draw(int disc, uint seed)
        {
            const int Whole = 50000;
            var d = data.Value; var b = new Twister(seed); var row = InfinityDiscRows.Discs[disc];
            int First(int[] cuts) { int v = b.Below(Whole); return 1 + Array.FindIndex(cuts, c => v < c); }
            var code = new DiscCode { Area = row[0], Boss = row[1], Family = row[2], Blocks = b.Below(Whole) < 35000 ? 2 : 3 };
            int third = b.Below(7) + 3, second = b.Below(7) + 2;
            if (second == third) second = 9;
            int first = b.Below(8);
            if (first == third) first = 9;
            if (first == second) first = third == 8 ? 9 : 8;
            code.Layouts = new[] { first, second, third };
            code.Sizes = d.Cut.Select(First).ToArray();
            int family = b.Below(6);
            code.Family2 = family == code.Family ? 6 : family;
            code.Boost = b.Below(49) + 1;
            code.Rare = First(d.Rare);
            for (int i = 0; i < code.Effects.Length; i++) code.Effects[i].Step = 1;
            if (b.Below(Whole) >= 40000) return code;
            int v2 = b.Below(Whole);
            code.Effects[0].Kind = d.KindCut.First(k => v2 < k[1] * 500)[0];
            if (code.Effects[0].Kind == 1 || code.Effects[0].Kind == 2) code.Effects[0].Sub = b.Below(6) + 1;
            return code;
        }

        // ---- the creatures of a run

        sealed class Pick { public int Row, Memory, Each, Element, Count; public Pick Of(int count) { var p = (Pick)MemberwiseClone(); p.Count = count; return p; } }
        sealed class Group { public int Number, Formation; public List<Pick> Creatures; }

        /// <summary>Which of a creature's four names plays at this level (0880BDA0).</summary>
        static int StepOf(int row, int level) => Math.Max(0, Array.FindIndex(data.Value.Levels[row], s => s[1] <= level && level <= s[2]));

        /// <summary>1, 50, 100, 150, 200 by rank and the code's monster level (0880CA1C, 08810180); the beta's tables end at 200 (Dungeons.LevelOf).</summary>
        static int LevelOf(DiscCode code, int rank) => Math.Max(1, Math.Min(250, data.Value.Base[rank] + code.Boost));

        /// <summary>08815A64: half of them have their own element, the others one their kind can have.</summary>
        static int ElementOf(int flags, Twister b)
        {
            if (b.Part() >= 0.5) return 0;
            var l = Enumerable.Range(1, 5).Where(i => (flags & 1 << i) != 0).ToList();
            b.Shuffle(l);
            return l.Count > 0 ? l.Last() : 0;
        }

        /// <summary>0880F980: a kind of this class that fits, of a lower one if none does. Returns the memory left.</summary>
        static int One(Pick[] picks, int at, int family, int cls, bool rare, int room, int level, Twister b, bool asPsp)
        {
            var d = data.Value;
            for (int c = cls; c > 0; c--)
            {
                var kinds = d.Kinds[family + ":" + c];
                if (kinds.Count == 0) continue;
                var fit = new List<Pick>();
                foreach (var k in kinds)
                {
                    if (!asPsp && d.Missing.Contains(k.Row)) continue;      // no body of ours: the others of its class remain, as when one doesn't fit
                    if ((k.Flags & 1) != 0 != rare || picks.Any(p => p?.Row == k.Row)) continue;
                    if (d.Never.Any(g => Enumerable.Range(0, g.Length).Any(i => g[i] == k.Row && Enumerable.Range(0, g.Length).Any(j => j != i && picks.Any(p => p != null && p.Row == g[j]))))) continue;
                    int step = StepOf(k.Row, level);
                    if (k.Memory[step] > room) continue;
                    fit.Add(new Pick { Row = k.Row, Memory = k.Memory[step], Each = k.Each[step], Element = ElementOf(k.Flags, b) });
                }
                b.Shuffle(fit);
                if (fit.Count > 0) { picks[at] = fit.Last(); return room - fit.Last().Memory; }
            }
            return room;
        }

        /// <summary>The groups of a code's n-th block (0880EC04).</summary>
        static List<Group> Creatures(DiscCode code, int n, int level, Twister b, bool asPsp)
        {
            const int Memory = 0x300000, EachSpot = 0xA000;
            var d = data.Value;
            int map = d.Areas[code.Area].Maps[code.Layouts[n]];
            var spots = d.Spawns[code.Area + ":" + map];
            int room = Memory - d.Weight[d.Areas[code.Area].Zone + ":" + map] * 1024 - spots.Length * EachSpot;
            bool rare = n == code.Blocks - 1 && b.Below(100) < code.Rare;
            var classes = d.Sizes[code.Sizes[n] - 1][b.Below(4)];
            var picks = new Pick[3];
            room = One(picks, 0, code.Family, classes[0], rare, room, level, b, asPsp);
            room = One(picks, 1, code.Family2, classes[1], false, room, level, b, asPsp);
            room = One(picks, 2, code.Family, classes[2], false, room, level, b, asPsp);
            room += spots.Length * EachSpot;
            int have = Enumerable.Range(0, 3).Where(k => picks[k] != null).Sum(k => 1 << k), extra = 0, total = 0;
            var mixes = new List<(Mix Mix, int Weight)>();
            foreach (var m in d.Mixes)
            {
                total += m.Weight; extra += m.Weight;
                if ((m.Needs & have) == m.Needs) { mixes.Add((m, extra)); extra = 0; }
            }
            if (extra > 0 && mixes.Count > 0) mixes[mixes.Count - 1] = (mixes.Last().Mix, mixes.Last().Weight + extra);
            var groups = new List<Group>();
            foreach (int spot in spots)
            {
                double v = (float)((float)total * b.Part()), at = 0;
                var g = new Group { Number = spot };
                foreach (var (m, weight) in mixes)
                {
                    at += weight;
                    if (at < v) continue;
                    g.Formation = m.Formation;
                    g.Creatures = Enumerable.Range(0, 3).Where(k => m.Counts[k] > 0).Select(k => picks[k].Of(m.Counts[k])).ToList();
                    room -= g.Creatures.Sum(c => c.Each * c.Count);
                    break;
                }
                groups.Add(g);
            }
            while (room < 0 && groups.Any(g => g.Creatures?.Any(c => c.Count > 1) ?? false))
                foreach (var g in groups.Where(g => g.Creatures != null))
                    foreach (var c in g.Creatures)
                    {
                        if (room >= 0) break;
                        if (c.Count > 1) { c.Count--; room += c.Each; }
                    }
            return groups;
        }

        // ---- the description

        static readonly string[] Elements = { null, "fire", "ice", "lightning", "ground", "light", "dark" };
        static Dictionary<string, object> D(params (string Key, object Value)[] all) => all.ToDictionary(x => x.Key, x => x.Value);
        static List<object> Rows(object rows, int n) => ((object[])rows).Select(r => (object)Row((Dictionary<string, object>)r, n)).ToList();

        /// <summary>A ready made row, with its block's number in it and in its names.</summary>
        static Dictionary<string, object> Row(Dictionary<string, object> r, int n)
        {
            var d = r.ToDictionary(x => x.Key, x => Named(x.Value, n));
            d["block"] = n;
            return d;
        }
        static object Named(object o, int n) => o is string s ? s.Replace("b#-", "b" + n + "-") : o is object[] a ? a.Select(x => Named(x, n)).ToList() : o is Dictionary<string, object> d ? d.ToDictionary(x => x.Key, x => Named(x.Value, n)) : o;

        /// <summary>What a drawn group is in a saved mission's words (tools/pspi_room.py groups_of): its rows, its waves, at most ten creatures in one.</summary>
        static void Fill(Dictionary<string, object> row, Group g, int level)
        {
            const int MostInAWave = 10;
            var waves = new List<List<Dictionary<string, object>>> { new List<Dictionary<string, object>>() };
            int sum = g.Creatures.Sum(c => c.Count), room = MostInAWave;
            foreach (var c in g.Creatures)
                for (int left = c.Count; left > 0;)
                {
                    if (room == 0) { waves.Add(new List<Dictionary<string, object>>()); room = MostInAWave; }
                    int some = Math.Min(left, room);
                    var x = D(("enemy", data.Value.Names[data.Value.Levels[c.Row][StepOf(c.Row, level)][0]]), ("count", some));
                    if (c.Element > 0) x["element"] = Elements[c.Element];
                    if (waves.Last().Count > 0) x["with"] = true;
                    waves.Last().Add(x); left -= some; room -= some;
                }
            row["waveSequencing"] = waves.Count > 1;
            row["enemies"] = waves.SelectMany(w => w).Cast<object>().ToList();
            row["waves"] = waves.Select(w => (object)D(("enemies", w.Cast<object>().ToList()))).ToList();
            row["sega"] = D(("waves", waves.Select(w => (object)D(("delay", 0), ("formation", g.Formation), ("atOnce", sum))).ToList()),
                ("starts", waves.SelectMany(w => w).Select(_ => (object)D(("at0A", 3), ("at0C", 3), ("at0E", 0), ("at1A", 0), ("at1C", 0), ("at1E", 0))).ToList()));
        }

        /// <summary>The dungeon of a code at a rank, creatures drawn anew; null: it can't be told.</summary>
        public static Dictionary<string, object> Make(DiscCode code, string rank)
        {
            const int Tries = 20;
            for (int i = 0; i < Tries; i++)
                if (Make(code, rank, (uint)dice.Next(), -1) is Dictionary<string, object> made) return made;      // a block without a creature: drawn again
            return null;
        }

        /// <summary>disc: from -1 on for a run of ours; its number for the comparison with the reference, which has every creature the PSP has.</summary>
        static Dictionary<string, object> Make(DiscCode code, string rank, uint seed, int disc)
        {
            var d = data.Value;
            int at = Array.IndexOf(ImportedMissions.Ranks, rank), level = LevelOf(code, at), last = code.Blocks + 1;
            if (!d.Areas.TryGetValue(code.Area, out var area) || !d.Finals.TryGetValue(code.Boss, out var arenas)) return null;
            var b = new Twister(seed);
            List<object> blocks = new List<object>(), doors = new List<object>(), enemies = new List<object>(), boxes = new List<object>(), keys = new List<object>(), fences = new List<object>(), objects = new List<object>();
            string title = code.Title, slug = ImportedMissions.Slug(title + " (Code)");
            void Add(Dictionary<string, object> t, int n)
            {
                var block = Row((Dictionary<string, object>)t["block"], n);
                block["_id"] = "block-" + n; block["title"] = n == last ? "Final Sector" : "Sector " + n;
                blocks.Add(block); doors.AddRange(Rows(t["doors"], n)); keys.AddRange(Rows(t["keys"], n)); fences.AddRange(Rows(t["fences"], n)); objects.AddRange(Rows(t["objects"], n));
                foreach (Dictionary<string, object> x in Rows(t["boxes"], n)) { x["place"] = slug + "-" + n; boxes.Add(x); }
            }
            Dictionary<string, object> before = null;
            bool gated = d.Bosses[code.Boss][0] == GateArea;      // before a boss with a gate its transporter stands where the way on is otherwise (0880FCF8)
            for (int n = 0; n < code.Blocks; n++)
            {
                var t = d.Fields[code.Area + ":" + area.Maps[code.Layouts[n]] + ":" + (n == 0 ? 0 : gated && n == code.Blocks - 1 ? 2 : 1)];
                var groups = Creatures(code, n, level, b, disc >= 0).GroupBy(g => g.Number).ToDictionary(g => g.Key, g => g.First());
                if (groups.Values.Any(g => g.Creatures == null)) return null;
                int from = doors.Count;
                Add(t, n + 1);
                foreach (Dictionary<string, object> door in doors.Skip(from).Where(x => (string)((Dictionary<string, object>)x)["kind"] == "back"))
                {
                    var arrive = before?["entrance"] as Dictionary<string, object>;
                    foreach (var (key, own) in new[] { ("arriveX", "x"), ("arriveY", "y"), ("arriveZ", "z"), ("arriveFacing", "facing") }) door[key] = arrive != null ? arrive[own] : 0.0;
                }
                foreach (Dictionary<string, object> e in Rows(t["enemies"], n + 1)) { var g = groups[Convert.ToInt32(e["group"])]; e.Remove("group"); Fill(e, g, level); enemies.Add(e); }
                before = t;
            }
            var arena = arenas.Last(x => x.From <= level).Block;
            Add(arena, last);
            enemies.AddRange(Rows(arena["enemies"], last));
            bool person = (bool)arena["person"];
            var usual = InfinityDiscRows.Ranks[at];
            var numbers = (object[])arena["numbers"];
            return D(("code", D(("disc", disc < 0 ? null : (object)disc), ("area", code.Area), ("boss", code.Boss), ("family", code.Family), ("family2", code.Family2), ("blocks", code.Blocks), ("sizes", code.Sizes), ("layouts", code.Layouts), ("boost", code.Boost), ("rare", code.Rare),
                    ("bonuses", code.Has().Select(x => { var o = D(("kind", x.Row.Kind), ("percent", x.Percent), ("step", code.Effects.First(e => e.Kind == x.Row.Number).Step)); if (x.Sub > 0) o["element"] = Elements[x.Sub]; return o; }).ToList()), ("words", code.ToString()))),
                ("title", title), ("rank", rank), ("seed", seed),
                ("mission", D(("location", code.AreaName + " (" + code.BossName + ")"), ("orders", "Defeat the boss!"), ("clearText", "Mission cleared!"), ("keys", keys), ("objects", objects), ("fences", fences),
                    ("ranks", new List<object> { D(("rank", rank), ("requiredLevel", usual.Required), ("enemyLevel", Math.Min(level, 200)), ("reward", usual.Reward), ("partyMin", 1), ("partyMax", 6), ("hpPercent", usual.Hp), ("damagePercent", usual.Damage), ("expPercent", usual.Exp)) }))),
                ("blocks", blocks), ("doors", doors), ("enemies", enemies), ("boxes", boxes),
                ("extra", D(("level", level), ("drop_rate", code.DropRate), ("boss", D(("like", arena["like"]), ("person", person))), ("boxes", Enumerable.Range(0, numbers.Length).ToDictionary(i => "b" + last + "-box-" + (i + 1), i => numbers[i])))));
        }

        /// <summary>A creature's class, 1 small to 5 big; 0 for one that is in no family (the bosses).</summary>
        public static int ClassOf(string enemy) => data.Value.Class.TryGetValue(enemy ?? "", out int c) ? c : 0;

        /// <summary>The clear Meseta and type points (08809D64): by the rank, the code's monster level and how many creatures fell; the code's own bonuses not in them.</summary>
        public static (int Meseta, int Points) Pay(int rank, int boost, int defeated)
        {
            int by = Math.Max(0, Math.Min(4, (boost - 1) / 10)), k = Math.Max(0, Math.Min(8, (defeated - 1) / 10));
            double meseta = new[] { 2, 4, 7, 9, 12 }[rank] * new[] { 490, 550, 600, 640, 670 }[by] * new[] { 0.3, 0.5, 0.7, 0.9, 1.1, 1.3, 1.6, 1.9, 2.2 }[k];
            double points = new[] { 0.8, 1.4, 2, 3.4, 4.5 }[rank] * new[] { 12, 14, 16, 18, 20 }[by] * new[] { 0.3, 0.5, 0.7, 0.9, 1.1, 1.3, 1.5, 1.7, 1.9 }[k];
            const double Hair = 1e-6;      // a product that is a whole number in truth
            return defeated < 1 ? (0, 0) : ((int)(meseta + Hair), (int)(points + Hair));
        }

        // ---- the boxes behind the boss

        /// <summary>One thing a box may hold: a chance in percent, taken only when the ones before it missed. Code 0: we have none of it. Disc: which one, + 1.</summary>
        public struct Thing { public uint Code; public double Percent; public int Amount, Disc; }

        /// <summary>What the boxes behind the boss hold, a list for each box in their order (08ABDBD4): up to three things thrown one after the other. rate: the drop rate counts for them. mesetaPercent: how often one of them that missed all holds Meseta.</summary>
        public static List<List<Thing>> Boxes(DiscCode code, int level, out bool rate, out int mesetaPercent)
        {
            var d = data.Value;
            rate = d.BoxRate.TryGetValue(code.Boss, out bool r) && r;
            mesetaPercent = rate ? 100 : 30;
            if (!d.Boxes.TryGetValue(code.Boss + "-" + code.Area + "-" + Math.Min(9, level / 25), out var boxes)) return new List<List<Thing>>();
            return boxes.Select(b => ((object[])b).Cast<object[]>().Select(t => new Thing { Code = t[0] == null ? 0 : uint.Parse((string)t[0], NumberStyles.HexNumber, CultureInfo.InvariantCulture), Percent = Convert.ToDouble(t[1], CultureInfo.InvariantCulture),
                Amount = Convert.ToInt32(t[2]), Disc = t[3] is int n ? n + 1 : 0 }).ToList()).ToList();
        }

        // ---- the comparison with the reference (tools/dungeon_data.py compare): a list of {disc, throw, rank, seed} in a file, the descriptions into another

        public static int Compare(string jobs, string into)
        {
            var json = new JavaScriptSerializer { MaxJsonLength = int.MaxValue, RecursionLimit = 100 };
            var made = new List<object>();
            foreach (Dictionary<string, object> j in (object[])json.DeserializeObject(File.ReadAllText(jobs)))
                made.Add((object)Make(Draw(Convert.ToInt32(j["disc"]), Convert.ToUInt32(j["throw"])), (string)j["rank"], Convert.ToUInt32(j["seed"]), Convert.ToInt32(j["disc"])) ?? "not to be made");
            File.WriteAllText(into, json.Serialize(made));
            return 0;
        }
    }
}
