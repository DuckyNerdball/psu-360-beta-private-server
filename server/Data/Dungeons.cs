using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Web.Script.Serialization;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// Portable 2 Infinity's random dungeons (added 2026-12-30: "Yes, build them"): the mission a disc's code opens (InfinityDiscs, DiscCode), made for one run of one party when its leader starts it and gone after it.
    ///
    /// DungeonMaker turns a code and a rank into a description, rows of the very shape a saved mission has. Here they are built by the reader every saved mission goes through (ImportedMissions.Build) under a quest number,
    /// place names and row names of the run's own, as MissionLayouts does it for a block, and put on the server's tables (ImportedMissions.AddRun: whole new tables, as others read the old ones meanwhile). From then on it is a mission like
    /// any other: everyone in the party has the leader's Mission and Instance, so whoever comes later, falls, goes back to the lobby or walks between the blocks is in the same dungeon. Two parties with one code have two of them.
    /// Once nobody is in the run any more (GameProtocolServer.CloseInstance, DropUnvisited) its rows come off the tables, after a while (sheet: free_after), as a timer of its last block may still ask for them.
    ///
    /// What a code adds counts only in its run: the creatures' numbers as they are made (Harden, the mission's own percents for health and experience), what they and the boxes leave (Loot), the end's Meseta and points. What a
    /// hit does with those numbers is Combat's, unchanged.
    ///
    /// A description, over the rows of a saved mission: title, code; mission: location, orders, clearText, ranks or requiredLevel, enemyLevel (its creatures' level, the code's boost in it), partyMin, partyMax, reward, hpPercent, damagePercent,
    /// expPercent (the rank's own, the code's bonuses not in them), keys, fences, objects as saved missions have them; extra: level (the PSP's, which goes past our 200), boss.like: the place in
    /// sheets/bosses.json whose gate stands in the last block (or a block's own boss: a row's id, or {from, pos, ry}). A boss that is an ordinary creature, a person or a mini boss, is an ordinary group in the last block: with the last
    /// creature of the last block down the mission is cleared, and the group's flag brings out the boxes and the way out. drops: {enemy: [{enemy, roll, item, name, percent, amount, amountMax}], box: [{boxType, table, disc, ...}]}, for tests, in
    /// place of the usual rows of the rolls they name; sets: Sega's own objects (MissionSets).
    /// </summary>
    public static class Dungeons
    {
        // Run numbers: seven digits as every mission's, between the saved missions' own, which are whole ten thousands (and their ranks on top). Lines in a counter's list have numbers of their own.
        const int FirstRun = 1000000, FirstLine = 7000000, Band = 1000000, Step = 10, Saved = 10000;
        const string Prefix = "dungeon-";
        const int GateFlag = 243;      // what our bosses' gates raise as the boss falls

        sealed class Run
        {
            public int Quest, Line;
            public string Slug, Instance;
            public ImportedMissions.Rows Rows;
            public List<Zones.Boss> Bosses = new List<Zones.Boss>();
            public Counters.Mission Mission;
            public DiscCode Code;
            public Loot.Copy Drops;
            public DateTime Made = DateTime.UtcNow;
            public int Points;      // the classes of the creatures that fell (Fell)
            public volatile Tuple<int, Loot.Copy> Now;      // its drops at the rate of so many points
            public List<(Zones.Box Box, List<DungeonMaker.Thing> Things)> BossBoxes = new List<(Zones.Box, List<DungeonMaker.Thing>)>();
            public bool BoxRate; public int BoxMeseta, Level;      // Level: the PSP's, which goes past our tables
            public readonly SharedSet Told = new SharedSet();      // creatures the log has the code's numbers of
            public bool Going;      // nobody is in it any more
        }

        /// <summary>Several threads' own.</summary>
        sealed class SharedSet { readonly HashSet<string> has = new HashSet<string>(); public bool Add(string x) { lock (has) return has.Add(x); } }

        static readonly object gate = new object();
        static volatile Dictionary<int, Run> runs = new Dictionary<int, Run>();      // by quest number; a new table for each change, read without a lock
        static readonly Dictionary<string, Run> byInstance = new Dictionary<string, Run>();
        static readonly Dictionary<string, int> lineOf = new Dictionary<string, int>();      // a code's text -> its line's number
        static readonly Dictionary<int, string> codeOf = new Dictionary<int, string>();
        static int nextLine;
        static int nextRun = (int)(DateTime.UtcNow.Ticks / TimeSpan.TicksPerMinute % (Band / Step));      // not the last start's first numbers again: a game may still hold a file by its number
        static readonly int FreeAfterMs = int.TryParse(Environment.GetEnvironmentVariable("PSU_TEST_DUNGEON_FREE"), out int ms) ? ms : InfinityDiscRows.FreeAfterSeconds * 1000;      // practice servers: sooner

        static readonly string TestFolder = Environment.GetEnvironmentVariable("PSU_TEST_DUNGEONS") ?? "";      // practice servers: each dungeon's description lands there, for tools/dungeonbot.py

        static Run Of(int quest) => runs.TryGetValue(quest, out var r) ? r : null;
        public static bool IsRun(int quest) => Of(quest) != null;
        /// <summary>For the log and the tests: how many runs' rows are on the tables.</summary>
        public static int Count => runs.Count;

        // ---- the lines of the counter's list

        /// <summary>The number of a code's line at a rank (0 C to 4 S2), the same one each time the server is asked.</summary>
        public static int LineFor(DiscCode code, int rank)
        {
            string text = code.ToString();
            lock (gate)
            {
                if (!lineOf.TryGetValue(text, out int at))
                {
                    do at = FirstLine + nextLine++ % (Band / Step) * Step; while (at % Saved < Step);
                    if (codeOf.TryGetValue(at, out var old)) lineOf.Remove(old);      // all the way round
                    lineOf[text] = at; codeOf[at] = text;
                }
                return at + rank;
            }
        }

        /// <summary>The code and rank behind a line's number; null: it is no such line.</summary>
        public static (DiscCode Code, string Rank)? Asked(int line)
        {
            lock (gate) return codeOf.TryGetValue(line - line % Step, out var text) && line % Step < ImportedMissions.Ranks.Length ? (DiscCode.Read(text), ImportedMissions.Ranks[line % Step]) : ((DiscCode, string)?)null;
        }

        // ---- a run

        const int MostLevel = 200;      // the game knows no creature above (823D2FE0); the table goes on for the bosses, whose numbers the server keeps (tools/enemy_levels_more.py)
        static readonly int MostBossLevel = Zones.EnemyLevels.Max(l => l.Level);
        /// <summary>A creature level the game has.</summary>
        public static int LevelOf(int level) => Math.Max(1, Math.Min(MostLevel, level));

        /// <summary>Held in memory, answered as MongoDB would.</summary>
        sealed class Lists : MongoLite
        {
            readonly Dictionary<string, List<Dictionary<string, object>>> lists;
            public Lists(Dictionary<string, List<Dictionary<string, object>>> lists) { this.lists = lists; }
            public override List<Dictionary<string, object>> All(string other, string inDb = null) => lists.TryGetValue(other, out var l) ? l : new List<Dictionary<string, object>>();
        }

        static object Plain(object o) => o is Dictionary<string, object> d ? d.ToDictionary(k => k.Key, k => Plain(k.Value)) : o is object[] a ? a.Select(Plain).ToList() : o;
        /// <summary>A description from its text.</summary>
        public static Dictionary<string, object> Read(string json) => (Dictionary<string, object>)Plain(new JavaScriptSerializer { MaxJsonLength = int.MaxValue, RecursionLimit = 100 }.DeserializeObject(json));

        static Dictionary<string, object> Part(Dictionary<string, object> d, string key) => d.TryGetValue(key, out var v) && v is Dictionary<string, object> p ? p : new Dictionary<string, object>();
        static List<Dictionary<string, object>> Rows(Dictionary<string, object> d, string key) => ImportedMissions.List(d, key).Select(r => new Dictionary<string, object>(r)).ToList();

        /// <summary>
        /// A dungeon for one run: drawn, built, on the tables. Null with a reason when it can't be: a map this game lacks, rows that don't fit. usual: a saved mission's own drops at a rank (Storage), null for one there is none of.
        /// </summary>
        public static Counters.Mission Open(DiscCode code, string rank, int line, Func<string, string, Loot.Copy> usual, out string why)
        {
            why = null;
            Run run = null;
            try
            {
                var made = DungeonMaker.Make(code, rank);
                if (made == null) { why = "nobody can say what it holds"; return null; }
                lock (gate)
                {
                    int at = 0;
                    for (int tries = 0; tries < Band / Step && at == 0; tries++)
                    {
                        int quest = FirstRun + nextRun++ % (Band / Step) * Step;
                        if (quest % Saved >= Step && !runs.Keys.Any(q => q / Step == quest / Step) && !Zones.Maps.Any(m => m.Quest / Step == quest / Step) && !Counters.Missions.Any(m => m.Quest / Step == quest / Step)) at = quest;
                    }
                    if (at == 0) { why = "no number is free"; return null; }
                    run = new Run { Quest = at + Array.IndexOf(ImportedMissions.Ranks, rank), Line = line, Slug = Prefix + at, Code = code };
                    Put(run);      // its number is taken from here on
                }
                Build(run, at: run.Quest - run.Quest % Step, made, rank, usual);
                if (TestFolder.Length > 0) File.WriteAllText(Path.Combine(TestFolder, run.Quest + ".json"), new JavaScriptSerializer { MaxJsonLength = int.MaxValue, RecursionLimit = 100 }.Serialize(made));
                Log.Info("dungeon " + run.Quest + ": " + run.Mission.Title + " (code " + code + "): " + string.Join(", ", run.Rows.Maps.Select(m => m.File)) + "; creatures' level " + run.Mission.EnemyLevel + ", " + run.Rows.Spawns.Count + " groups, " + run.Rows.Boxes.Count + " boxes" + (run.Bosses.Count > 0 ? ", gate " + run.Bosses[0].Id : "") + "; " + runs.Count + " on the tables");
                return run.Mission;
            }
            catch (Exception e)
            {
                why = e.Message;
                Log.Warn("dungeon of code " + code + " " + rank + " can't be made: " + e.Message);
                if (run != null) Free(run);
                return null;
            }
        }

        static void Put(Run run) { lock (gate) runs = new Dictionary<int, Run>(runs) { [run.Quest] = run }; }

        static void Build(Run run, int at, Dictionary<string, object> made, string rank, Func<string, string, Loot.Copy> usual)
        {
            string name = "Dungeon " + at;      // its slug is run.Slug
            var m = new Dictionary<string, object>(Part(made, "mission"));
            var own = ImportedMissions.List(m, "ranks").FirstOrDefault(r => ImportedMissions.Text(r, "rank") == rank) ?? m;
            var usualRank = InfinityDiscRows.Ranks.First(r => r.Rank == rank);
            object Or(string key, object otherwise) => own.TryGetValue(key, out var v) && v != null ? v : m.TryGetValue(key, out v) && v != null ? v : otherwise;
            var played = new Dictionary<string, object> { { "rank", rank }, { "requiredLevel", Or("requiredLevel", usualRank.Required) }, { "enemyLevel", Or("enemyLevel", usualRank.Level + run.Code.Boost) }, { "reward", Or("reward", usualRank.Reward) },
                { "partyMin", Or("partyMin", 1) }, { "partyMax", Or("partyMax", 6) }, { "hpPercent", Or("hpPercent", usualRank.Hp) }, { "damagePercent", Or("damagePercent", usualRank.Damage) }, { "expPercent", Or("expPercent", usualRank.Exp) } };
            m["_id"] = name; m["quest"] = at; m["city"] = InfinityDiscs.Counter.City; m["counter"] = InfinityDiscRows.AtCounter;
            m["finishTo"] = m["cancelTo"] = InfinityDiscRows.Door.Place;
            m["npcs"] = new List<object>(); m.Remove("newCounter");
            m["ranks"] = new List<object> { played }.Concat(rank == "C" ? new object[0] : new object[] { new Dictionary<string, object> { { "rank", "C" } } }).ToList();      // the reader wants a C rank; it goes again below

            if (m.ContainsKey("keys")) m["keys"] = Rows(m, "keys").Select(k => { k["id"] = run.Slug + "-" + ImportedMissions.Text(k, "id"); return (object)k; }).ToList();      // a key's name is the server's, so each run's its own
            var blocks = Rows(made, "blocks");
            var extra = Part(made, "extra");
            string like = ImportedMissions.Text(Part(extra, "boss"), "like");
            if (like.Length > 0 && !blocks.Last().ContainsKey("boss")) blocks.OrderBy(b => ImportedMissions.I(b, "block")).Last()["boss"] = Zones.Bosses.FirstOrDefault(b => b.Place == like)?.Id ?? throw new Exception("there is no boss gate in " + like);
            foreach (var b in blocks.Where(b => b.ContainsKey("boss") && b["boss"] != null)) run.Bosses.Add(GateIn(run, b));
            var boxes = Rows(made, "boxes");
            foreach (var b in boxes)
            {
                int n = ImportedMissions.I(b, "block", 1);
                b["place"] = run.Slug + "-" + n;
                if (ImportedMissions.I(b, "waitsFlag") == GateFlag && !run.Bosses.Any(g => g.Place == run.Slug + "-" + n)) b.Remove("waitsFlag");      // an arena whose boss we lack: they wait for the fight in its place (ImportedMissions.ArenaBoxes)
            }
            if (boxes.GroupBy(b => ImportedMissions.I(b, "block", 1) + "|" + ImportedMissions.Text(b, "_id")).Any(g => g.Count() > 1)) throw new Exception("two boxes of a block have one name");
            var lists = new Lists(new Dictionary<string, List<Dictionary<string, object>>> { { name + " - Blocks", blocks }, { name + " - Doors", Rows(made, "doors") }, { name + " - Enemies", Rows(made, "enemies") }, { name + MissionSets.List, Rows(made, "sets") } });
            ImportedMissions.AddBosses(run.Bosses);
            var rows = run.Rows = ImportedMissions.Build(m, lists, new Lists(new Dictionary<string, List<Dictionary<string, object>>> { { name, boxes } }));

            foreach (var map in rows.Maps)
            {
                var kinds = rows.Spawns.Where(s => s.Place == map.Id).SelectMany(s => s.Waves).SelectMany(w => w.Enemies).Select(e => e.Row).Distinct().Count();
                if (kinds > 4) throw new Exception("block " + (map.Zone + 1) + " has " + kinds + " kinds of creatures, the game loads 4");
                map.Quest = run.Quest;      // the rank that is played is the only one, and the blocks are its own
                ZoneFiles.Forget(run.Quest);
            }
            foreach (var b in rows.Boxes) { b.MongoList = "none"; b.ShowFlag = Boxed(rows, b); }      // read from here, not from the boxes' database by place (Storage.BoxesAt)
            rows.Missions.RemoveAll(x => x.Rank != rank);
            var mission = run.Mission = rows.Missions.Single();
            string title = InfinityDiscs.TitleOf(run.Code);
            mission.Group = title;      // what the players read, at the end too
            mission.Title = title + " " + InfinityDiscs.LetterOf(rank);
            mission.EnemyLevel = LevelOf(mission.EnemyLevel);
            mission.HpPercent = Times(mission.HpPercent, run.Code.Of("hp")); mission.ExpPercent = Times(mission.ExpPercent, run.Code.Of("exp"));
            run.Drops = DropsOf(run, made, rank, usual);
            ImportedMissions.AddRun(rows);
            MissionSets.Load(name, rows.Maps, lists);
        }

        /// <summary>An arena's boxes wait for its fight (ImportedMissions.BoxFlag asks the tables, which don't have this run yet).</summary>
        static int Boxed(ImportedMissions.Rows rows, Zones.Box b) => (b.ShowFlag == 32 || b.ShowFlag == 0xFFFF) && rows.BoxesAfter.TryGetValue(b.Place, out int f) ? f : b.ShowFlag;

        static int Times(int percent, int more, int least = 1) => (int)Math.Max(least, Math.Min(int.MaxValue, (long)percent * (100 + more) / 100));

        /// <summary>The gate a block asks for: a fixed mission's own, in this block. Its id stays: the boss's drops and its fight go by it.</summary>
        static Zones.Boss GateIn(Run run, Dictionary<string, object> block)
        {
            var want = block["boss"] as Dictionary<string, object> ?? new Dictionary<string, object> { { "from", block["boss"] } };
            string from = ImportedMissions.Text(want, "from"), file = ImportedMissions.Text(block, "map");
            var gate = ImportedMissions.Clone(Zones.Bosses.FirstOrDefault(b => b.Id == from) ?? throw new Exception("there is no boss gate " + from));
            gate.Place = run.Slug + "-" + ImportedMissions.I(block, "block", 1);
            gate.Map = file;
            if (want.TryGetValue("pos", out var v) && v is List<object> pos && pos.Count == 3) { gate.X = Convert.ToSingle(pos[0], CultureInfo.InvariantCulture); gate.Y = Convert.ToSingle(pos[1], CultureInfo.InvariantCulture); gate.Z = Convert.ToSingle(pos[2], CultureInfo.InvariantCulture); }
            if (want.ContainsKey("ry")) gate.Ry = Convert.ToSingle(want["ry"], CultureInfo.InvariantCulture);
            return gate;
        }

        // ---- how it ends

        static readonly InfinityRanks.Row End = new InfinityRanks.Row { Mission = "", Lines = new[] { new InfinityRanks.Line { Label = InfinityRankRows.Rows.SelectMany(x => x.Lines).First(l => l.Kind == "defeated").Label, Kind = "defeated" } } };
        /// <summary>The one line a run's end shows (InfinityRanks.Labels); null: this is no run.</summary>
        public static InfinityRanks.Row RatingOf(int quest) => IsRun(quest) ? End : null;

        /// <summary>The end of a dungeon on the PSP (08809D64): always S, nothing but the creatures defeated; no time limit, no knockouts. null: this is no run.</summary>
        public static InfinityRanks.Rated Rate(Counters.Mission m, int defeated, int creatures)
        {
            var run = m == null ? null : Of(m.Quest);
            if (run == null) return null;
            const int Full = 1000;
            var (meseta, points) = DungeonMaker.Pay(Array.IndexOf(ImportedMissions.Ranks, m.Rank), run.Code.Boost, defeated);
            var s = new Loot.Score { Party = Full, Individual = Full, Rank = new Zones.RankTime { Rank = "S", MissionPoints = Times(points, run.Code.Of("points"), 0) } };
            s.Lines.Add(new Loot.ScoreLine { Label = End.Lines[0].Label, Mode = 2, Total = Math.Max(creatures, defeated), Count = defeated, Points = Full });      // a boss with a gate has fallen too, but is in no group
            return new InfinityRanks.Rated { Score = s, Meseta = Times(meseta, run.Code.Of("meseta"), 0) };
        }

        // ---- what the code adds, in its run alone

        /// <summary>A boosted creature's numbers by grade (EnemyBoostParam.unr) and how many of 1,024 have it (08833FE0): 6.25 in a hundred altogether, more with the code's bonus.</summary>
        static readonly (int Chance, double Hp, double Atp, double Exp)[] Boosts = { (51, 2.5, 1.2, 2.5), (12, 2.5, 1.2, 2.8), (1, 3, 1.3, 3) };

        /// <summary>One creature of a run as it is made, or its boss: the code's attack and accuracy, and now and then a boosted one. In every other mission the row as it is.</summary>
        public static Zones.Enemy Harden(int quest, Zones.Enemy e, bool boss = false)
        {
            var run = Of(quest);
            if (run == null) return e;
            double atp = 1 + run.Code.Of("atp") / 100.0, ata = 1 + run.Code.Of("ata") / 100.0, hp = 1, exp = 1;
            int grade = 0;
            if (!boss)
            {
                double at = dice.NextDouble() * 1024;
                for (int g = Boosts.Length; g > 0; g--) { at -= Boosts[g - 1].Chance * (1 + run.Code.Of("boost") / 100.0); if (at < 0) { grade = g; hp = Boosts[g - 1].Hp; atp *= Boosts[g - 1].Atp; exp = Boosts[g - 1].Exp; break; } }
            }
            if (atp == 1 && ata == 1 && grade == 0) return e;
            int Of1(int v, double x) => v <= 0 ? v : Math.Max(1, (int)(v * x + 1e-6));
            var had = e;
            e = ImportedMissions.Clone(e);      // the row is every mission's
            e.Hp = Of1(e.Hp, hp); e.Atp = Of1(e.Atp, atp); e.AtpRate = (float)(e.AtpRate * atp);      // the rate has the technics' strength in it (Combat.EnemyHit)
            e.Ata = Of1(e.Ata, ata); e.Exp = Of1(e.Exp, exp);
            if (run.Told.Add(e.Id + grade)) Log.Info("dungeon " + quest + ": " + e.Id + (grade > 0 ? " boosted, grade " + grade : "") + ": HP " + had.Hp + " -> " + e.Hp + ", attack " + had.Atp + " -> " + e.Atp + ", accuracy " + had.Ata + " -> " + e.Ata + ", experience " + had.Exp + " -> " + e.Exp);
            return e;
        }
        static readonly Random dice = new Dice();

        /// <summary>A boss's level: the dungeon's own, up to the PSP's 250, not our gates' few more; other: what it is in every other mission.</summary>
        public static int BossLevel(int quest, int other) => Of(quest) is Run r ? Math.Max(1, Math.Min(MostBossLevel, r.Level)) : other;

        /// <summary>A creature of a run has fallen: its class counts towards the drop rate and the element of what drops, for the whole party until the run's end (0893D9F4).</summary>
        public static void Fell(int quest, string enemy) { if (Of(quest) is Run r) System.Threading.Interlocked.Add(ref r.Points, DungeonMaker.ClassOf(enemy)); }

        /// <summary>The drop rate now (088184A0): the code's, and up to 1.7 more by what has fallen.</summary>
        static double RateOf(Run r) => r.Code.DropRate + Math.Min(1.7, 1.7 * r.Points / 300);

        /// <summary>
        /// The element of a weapon or shield without one of its own as it drops in a run. usual: whether it and its percent were thrown already as in the (Infinity) missions. With the code's bonus for its kind that element comes so many times in a hundred, and
        /// the other five or none share the rest evenly (08ABCF10); the percent has the code's and the run's points more on it, 60 at most (08ABCFC0), what our own rules throw above that stays.
        /// </summary>
        public static (int Element, int Percent) ElementOf(int quest, bool shield, (int Element, int Percent) usual, Func<int> percent)
        {
            const int Elements = 6, Most = 60;
            var run = Of(quest);
            if (run == null) return usual;
            var bonus = run.Code.Has().Where(b => b.Row.Kind == (shield ? "armour_element" : "weapon_element")).Select(b => (b.Percent, b.Sub)).FirstOrDefault();
            if (bonus.Percent > 0)
            {
                int element = bonus.Sub > 0 ? bonus.Sub : 1 + dice.Next(Elements);
                if (dice.NextDouble() * 100 >= bonus.Percent) { int other = dice.Next(Elements); element = other >= element ? other + 1 : other; }      // 0 (none) to 6 without the named one: six of them
                usual = element == 0 ? (0, 0) : (element, usual.Element > 0 ? usual.Percent : percent());
            }
            if (usual.Element == 0) return usual;
            int more = run.Code.Of("element") + (int)Math.Min(5, 5.0 * run.Points / 200);
            return (usual.Element, Math.Max(usual.Percent, Math.Min(Most, usual.Percent + more)));
        }
        /// <summary>Whether every weapon that drops here may have an element, not the guns alone.</summary>
        public static bool AllWeapons(int quest) => (Of(quest)?.Code.Of("weapon_element") ?? 0) > 0;

        /// <summary>What a run's blocks hold as their own list (the rates of the start); null: this is no run.</summary>
        public static Loot.Copy Loot(string instance) { lock (gate) return byInstance.TryGetValue(instance ?? "", out var r) ? LootNow(r) : null; }
        /// <summary>The same as it is now: the drop rate rises while the party fights. own: what every other mission has.</summary>
        public static Loot.Copy LootNow(int quest, Loot.Copy own) => Of(quest) is Run r ? LootNow(r) : own;

        static Loot.Copy LootNow(Run r)
        {
            const int Step = 5;      // points: a new list every few creatures, not for each
            int at = r.Points / Step;
            var made = r.Now;
            if (made != null && made.Item1 == at) return made.Item2;
            double rate = RateOf(r);
            var now = new Loot.Copy { Rewards = r.Drops.Rewards, Enemy = Better(r.Drops.Enemy, rate), Box = BoxesNow(r, rate).Concat(r.Drops.Box).ToList() };
            r.Now = Tuple.Create(at, now);
            return now;
        }

        const uint MesetaType = 0x12;
        static bool Good(Zones.Drop d) => InfinityDropRows.Good.Contains(d.Code >> 24) || d.Code == InfinityDiscRows.Item;

        /// <summary>
        /// A run's drops, the rate not yet in them (LootNow). Its creatures leave what they leave in Infinity's fixed missions at the same rank (whose lists have the (Infinity) missions' bonus already): the mission with this boss first, then any that has them; a creature
        /// none of them has, its usual rows with that bonus. The drop rate makes good things as many times more (tools/infinity_drops.py better: up to the cap, the rest makes room only past 100). The boxes behind the boss hold what the PSP's do
        /// (DungeonMaker.Boxes): three things one after the other until one hits, else Meseta, 80 to 120 times a fifth of the level; a thing we have none of is Meseta too. drops in the description counts instead, for tests.
        /// </summary>
        static Loot.Copy DropsOf(Run run, Dictionary<string, object> made, string rank, Func<string, string, Loot.Copy> usual)
        {
            var all = Data.Loot.TakeCopy();
            var enemies = new HashSet<string>(run.Rows.Spawns.SelectMany(s => s.Waves).SelectMany(w => w.Enemies).Select(e => e.Enemy).Concat(run.Bosses.Select(b => b.Id)));
            var copy = new Loot.Copy { Rewards = new List<Zones.Reward>(), Enemy = new List<Zones.Drop>(), Box = all.Box };
            var first = InfinityDiscs.BossNumbered(run.Code.Boss)?.Mission;
            foreach (var mission in new[] { first }.Concat(Counters.Missions.Where(x => x.Counter == InfinityDiscRows.AtCounter && x.Group.EndsWith("(Infinity)", StringComparison.Ordinal)).Select(x => x.Group)).Where(x => x != null).Distinct().ToList())
            {
                if (enemies.Count == 0 || usual == null) break;
                var theirs = usual(mission, rank)?.Enemy.Where(d => enemies.Contains(d.Group)).ToList();
                if (theirs == null || theirs.Count == 0) continue;
                copy.Enemy.AddRange(theirs);
                enemies.ExceptWith(theirs.Select(d => d.Group));
            }
            copy.Enemy.AddRange(Better(all.Enemy.Where(d => enemies.Contains(d.Group)).ToList(), InfinityDropRows.On ? 1 + InfinityDropRows.Bonus[Array.IndexOf(ImportedMissions.Ranks, rank)] / 100.0 : 1));

            const int FirstTable = 100;      // each box behind the boss a table of its own, past those the sheets have
            var last = run.Rows.Maps.Last().Id;
            run.Level = ImportedMissions.I(Part(made, "extra"), "level", run.Mission.EnemyLevel);
            var lists = DungeonMaker.Boxes(run.Code, run.Level, out run.BoxRate, out run.BoxMeseta);
            foreach (var box in run.Rows.Boxes.Where(b => b.Place == last).OrderBy(b => b.Slot))
            {
                box.Table = FirstTable + run.BossBoxes.Count;
                run.BossBoxes.Add((box, run.BossBoxes.Count < lists.Count ? lists[run.BossBoxes.Count] : new List<DungeonMaker.Thing>()));
            }

            var drops = Part(made, "drops");
            if (drops.Count == 0) return copy;
            Zones.Drop Row(Dictionary<string, object> d, bool box) => new Zones.Drop { Group = box ? "type-" + ImportedMissions.I(d, "boxType") : ImportedMissions.Text(d, "enemy"), Roll = box ? ImportedMissions.I(d, "table") : ImportedMissions.I(d, "roll", 1),
                Code = MagTypes.Now(uint.Parse(ImportedMissions.Text(d, "item"), NumberStyles.HexNumber, CultureInfo.InvariantCulture)), Name = ImportedMissions.Text(d, "name"), Percent = Convert.ToSingle(d["percent"], CultureInfo.InvariantCulture), Amount = ImportedMissions.I(d, "amount", 1),
                AmountMax = ImportedMissions.I(d, "amountMax"), Disc = ImportedMissions.I(d, "disc"), Tier = "Common" };
            List<Zones.Drop> Over(List<Zones.Drop> said, List<Zones.Drop> plain) { var who = new HashSet<string>(said.Select(d => d.Group + "/" + d.Roll)); return said.Concat(plain.Where(d => !who.Contains(d.Group + "/" + d.Roll))).ToList(); }
            copy.Enemy = Over(ImportedMissions.List(drops, "enemy").Select(d => Row(d, false)).ToList(), copy.Enemy);
            copy.Box = Over(ImportedMissions.List(drops, "box").Select(d => Row(d, true)).ToList(), copy.Box);
            return copy;
        }

        /// <summary>The boxes behind the boss at a drop rate: each one roll whose percents are those of its throws one after the other.</summary>
        static List<Zones.Drop> BoxesNow(Run run, double rate)
        {
            var own = new List<Zones.Drop>();
            foreach (var (box, things) in run.BossBoxes)
            {
                double left = 100;
                void Put(uint code, string name, double percent, int amount, int most, int disc) { if (percent > 0) own.Add(new Zones.Drop { Group = "type-" + box.Type, Roll = box.Table, Code = code, Name = name, Percent = (float)percent, Amount = amount, AmountMax = most, Disc = disc, Tier = disc > 0 ? "Rare" : "Common" }); }
                foreach (var t in things)
                {
                    uint code = MagTypes.Now(t.Code);
                    string name = t.Code == 0 ? null : code == InfinityDiscRows.Item ? InfinityDiscRows.ItemName : Storage.Listed(code)?.Name;
                    if (name == null) continue;      // not one of ours: its share is Meseta's
                    double percent = left * Math.Min(1, t.Percent * (run.BoxRate ? rate : 1) / 100);
                    left -= percent;
                    Put(code, name, percent, t.Amount, 0, t.Disc);
                }
                Put(MesetaType << 24, "Meseta", left * run.BoxMeseta / 100, Math.Max(1, 80 * run.Level / 5), Math.Max(1, 120 * run.Level / 5), 0);
            }
            return own;
        }

        /// <summary>tools/infinity_drops.py better(): a roll's good things times factor, all of them together up to the cap; what is left makes room only past 100.</summary>
        static List<Zones.Drop> Better(List<Zones.Drop> rows, double factor)
        {
            if (factor <= 1) return rows;
            var turned = new Dictionary<Zones.Drop, Zones.Drop>();
            foreach (var roll in rows.GroupBy(d => d.Group + "/" + d.Roll))
            {
                double good = roll.Where(Good).Sum(d => (double)d.Percent), rest = roll.Where(d => !Good(d)).Sum(d => (double)d.Percent);
                if (good <= 0) continue;
                double times = Math.Max(1, Math.Min(factor, InfinityDropRows.Cap / good)), room = 100 - good * times, less = rest > 0 ? Math.Min(1, Math.Max(0, room) / rest) : 1;
                foreach (var d in roll) { var c = ImportedMissions.Clone(d); c.Percent = (float)(d.Percent * (Good(d) ? times : less)); turned[d] = c; }
            }
            return rows.Select(d => turned.TryGetValue(d, out var t) ? t : d).ToList();
        }

        // ---- the run's life

        /// <summary>The run has begun: from here on it lives as long as its instance.</summary>
        public static void Began(string instance, int quest) { lock (gate) if (Of(quest) is Run r) { r.Instance = instance ?? ""; byInstance[r.Instance] = r; } }

        /// <summary>The line of the list this run was started from; 0: it is no run of ours.</summary>
        public static int PickedFor(string instance) { lock (gate) return byInstance.TryGetValue(instance ?? "", out var r) ? r.Line : 0; }

        /// <summary>Nobody is in it any more: its rows go once what its blocks still had running is over.</summary>
        public static void Forget(string instance)
        {
            Run r;
            lock (gate) { if (!byInstance.TryGetValue(instance ?? "", out r) || r.Going) return; r.Going = true; }
            Servers.Guarded.After(Math.Max(1, FreeAfterMs), "dungeon " + r.Quest + " goes", () => Free(r));
        }

        /// <summary>Runs nobody told us the end of: begun and nowhere any more, or made and never begun. Asked before a new one is made.</summary>
        public static void Sweep(Func<string, bool> used)
        {
            List<Run> all;
            lock (gate) all = runs.Values.Where(r => !r.Going && (DateTime.UtcNow - r.Made).TotalMilliseconds > Math.Max(60000, FreeAfterMs)).ToList();
            foreach (var r in all.Where(r => string.IsNullOrEmpty(r.Instance) || !used(r.Instance)))
            {
                Log.Info("dungeon " + r.Quest + " is nobody's any more");
                Free(r);
            }
        }

        static void Free(Run r)
        {
            if (r.Rows != null) { ImportedMissions.TakeRunOut(r.Rows); MissionSets.Forget(r.Rows.Maps.Select(m => m.Id)); }
            ImportedMissions.TakeBossesOut(r.Bosses);
            ImportedMissions.ForgetBoxes(r.Slug + "-");
            foreach (var m in r.Rows?.Maps ?? new List<Zones.Map>()) ZoneFiles.PlayNumbers.TryRemove(m.Id, out _);
            lock (gate)
            {
                if (r.Instance != null) byInstance.Remove(r.Instance);
                var left = new Dictionary<int, Run>(runs); left.Remove(r.Quest); runs = left;
            }
            ZoneFiles.Forget(r.Quest);      // last: whoever asked for its blocks meanwhile had put down that it has none
            Log.Info("dungeon " + r.Quest + " is off the tables, " + runs.Count + " left");
        }
    }
}
