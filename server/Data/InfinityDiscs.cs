using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// Portable 2 Infinity's Mission Discs (sheets/infinity_discs.json, added 2026-12-25): the Code counter's place in Clad 6, what a disc in a bag holds (DiscCode), and the lines its random dungeon has in the Mission
    /// Counter's Infinity Missions, one for each rank (Dungeons, added 2026-12-30: until then a disc opened a fixed mission with its boss). Who may play what is worked out anew each time a list is asked for
    /// (Servers/CodeCounter.cs), so nothing has to follow a party's changes.
    /// </summary>
    public static class InfinityDiscs
    {
        public sealed class Boss { public int Number; public string Name, Title, Mission; }      // Title: what the PSP calls a dungeon with it ("Great Beast")
        /// <summary>What a rank asks and gives, when the description of a dungeon doesn't say (sheet: ranks).</summary>
        public sealed class RankRow { public string Rank; public int Required, Level, Hp, Damage, Exp, Reward; }

        public static readonly Counters.Row Counter = new Counters.Row { Id = "code-counter", City = "Clyez City", Name = "Clad 6\nCode Counter", Text = "Hand in Mission Discs\nand see the missions\nthey have opened.",
            List = "codes", Number = InfinityDiscRows.Counter, MissionsFrom = InfinityDiscRows.Counter, Background = 0, CursorX = 640, CursorY = 425 };

        static readonly Dictionary<int, Boss> Bosses = InfinityDiscRows.Bosses.ToDictionary(b => b.Number);

        /// <summary>The counter and its door join the tables, only while the sheet has them on.</summary>
        public static void Start()
        {
            if (!InfinityDiscRows.On || Counters.Rows.Any(r => r.Number == Counter.Number)) return;
            Counters.Rows = Counters.Rows.Concat(new[] { Counter }).ToArray();
            Zones.Doors = Zones.Doors.Concat(new[] { InfinityDiscRows.Door }).ToArray();
            Log.Info("mission discs: the Code counter is open in " + InfinityDiscRows.Door.Place + ", " + DungeonMaker.Discs().Count + " of " + InfinityDiscRows.Discs.Length + " discs can be found");
        }

        /// <summary>The codes everyone has: the three a save of the PSP starts with (fa_qe_vr_code), as far as we have their bosses. This is how a player comes to the first dungeon, and there to the first disc.</summary>
        public static readonly List<DiscCode> First = InfinityDiscRows.First.Select(DiscCode.Read).Where(c => c != null && !InfinityDiscRows.Without.Contains(c.Boss)).ToList();

        public static Boss BossNumbered(int number) => Bosses.TryGetValue(number, out var b) ? b : null;

        /// <summary>The code in a bag's disc, drawn the first time it is looked at when it has none (a disc from before, or one given by hand); null: it is something else.</summary>
        public static DiscCode CodeIn(BagItem item)
        {
            if (!InfinityDiscRows.On || (uint)item.Code != InfinityDiscRows.Item) return null;
            var code = DiscCode.Read(item.DiscCode);
            if (code != null) return code;
            int number = item.Disc > 0 ? item.Disc - 1 : -1;
            code = DungeonMaker.Draw(ref number);
            if (code != null) { item.DiscCode = code.ToString(); item.Disc = number + 1; }
            return code;
        }

        /// <summary>A disc that a box leaves, its code drawn now; number: which one (Zones.Drop.Disc - 1), -1: any. Null: the thing is no disc.</summary>
        public static BagItem Dropped(uint item, int number = -1)
        {
            if (!InfinityDiscRows.On || item != InfinityDiscRows.Item || !(DungeonMaker.Draw(ref number) is DiscCode code)) return null;
            return new BagItem { Code = item, Type = (int)(item >> 24), Count = 1, Name = InfinityDiscRows.ItemName, Disc = number + 1, DiscCode = code.ToString() };
        }

        /// <summary>Does the end of an (Infinity) mission rated S bring a disc? The chances are the sheet's. The PSP has them only in the dungeons' own boxes: a first one has to come from somewhere.</summary>
        public static bool Won(Counters.Mission m, string rating, Random dice)
        {
            int rank = m == null ? -1 : Array.IndexOf(ImportedMissions.Ranks, m.Rank);
            return InfinityDiscRows.On && rating == "S" && rank >= 0 && !Dungeons.IsRun(m.Quest) && InfinityRanks.Of(m) != null && dice.NextDouble() * 100 < InfinityDiscRows.Chance[rank];
        }

        static readonly string[] Ends = InfinityDiscRows.Title.Split(new[] { "{0}" }, StringSplitOptions.None);
        public static string TitleOf(DiscCode code) => string.Format(InfinityDiscRows.Title, code.Title);
        public static bool IsOpened(string group) => InfinityDiscRows.On && group != null && group.Length > Ends[0].Length + Ends[1].Length && group.StartsWith(Ends[0], StringComparison.Ordinal) && group.EndsWith(Ends[1], StringComparison.Ordinal);

        /// <summary>The menu of a counter that a mission opened by a disc stands in (0: it is another mission).</summary>
        public static int MenuOf(Counters.Row counter, string group) => counter.Number == InfinityDiscRows.AtCounter && IsOpened(group) ? InfinityDiscRows.Menu : 0;

        /// <summary>A name for each code: the PSP's, with a number from the second one of a name on.</summary>
        public static List<(DiscCode Code, string Title)> Named(IEnumerable<DiscCode> codes)
        {
            var list = new List<(DiscCode, string)>();
            var seen = new HashSet<string>();
            var many = new Dictionary<string, int>();
            foreach (var c in codes.OrderBy(c => c.Boss).ThenBy(c => c.Area))
            {
                if (!seen.Add(c.ToString())) continue;
                int n = many[c.Title] = many.TryGetValue(c.Title, out int had) ? had + 1 : 1;
                list.Add((c, string.Format(InfinityDiscRows.Title, c.Title + (n > 1 ? " " + n : ""))));
            }
            return list;
        }

        /// <summary>The lines these codes have in the Mission Counter, one for each rank. A line's number leads back to its code and rank (Dungeons.Asked).</summary>
        public static List<Counters.Mission> Opened(IEnumerable<DiscCode> codes)
        {
            var list = new List<Counters.Mission>();
            foreach (var (code, title) in Named(codes))
                foreach (var r in InfinityDiscRows.Ranks)
                {
                    int at = Array.IndexOf(ImportedMissions.Ranks, r.Rank);
                    list.Add(new Counters.Mission { Id = "code-" + code + "-" + r.Rank.ToLowerInvariant(), City = Counter.City, Group = title, Rank = r.Rank, Title = title + " " + LetterOf(r.Rank), Location = code.BossName,
                        Orders = code.Lines, ClearText = "", Counter = InfinityDiscRows.AtCounter, Order = at, Quest = Dungeons.LineFor(code, at), RequiredLevel = r.Required, EnemyLevel = Dungeons.LevelOf(r.Level + code.Boost), Difficulty = at,
                        PartyMin = 1, PartyMax = 6, Reward = r.Reward, HpPercent = r.Hp, DamagePercent = r.Damage, ExpPercent = r.Exp });
                }
            return list;
        }

        public static string LetterOf(string rank) => rank == "S2" ? InfinityRankRows.Letter : rank;
    }
}
