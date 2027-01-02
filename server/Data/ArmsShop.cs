using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// Gawik Vopa's Desert Arms Shop (sheets/arms_shop.json, added 2026-12-30: 'he's supposed to be different for the aoti patch', 'Yes, build it', 'for the missing items fix them from aoti'): what his script asks the
    /// server (CasinoScript.ArmsDealer), what a trade takes out of a bag (Look), and where the parts come from that nobody could get. The trading itself is LobbyArms.cs.
    /// </summary>
    public static class ArmsShop
    {
        /// <summary>The number under which his script asks (0D04): beside Nanoblast's E0, Races' E1 and WeeklyJobs' E2. The value: which x 64 and what is asked.</summary>
        public const uint AskNumber = 0xE3;
        const int PerQuestion = 64;
        public const int AskWho = 1, AskShow = 2, AskHave = 3, AskState = 4, AskTaken = 5, AskGrind = 6, AskElement = 7, AskPercent = 8, AskOthers = 9, AskTrade = 10, AskWhich = 11, AskGroup = 12, AskNewElement = 13, AskNewPercent = 14;
        public static int Question(int what, int which) => which * PerQuestion + what;
        public static void Read(int value, out int what, out int which) { what = value % PerQuestion; which = value / PerQuestion; }

        public const int Man = 1, Woman = 2;
        /// <summary>How a trade stands. Closed: no answer, as from a server without him.</summary>
        public const int Closed = -1, Ready = 1, Missing = 2, Worn = 3, Full = 4, Once = 5, Best = 6, Changed = 7, Done = 8, DoneElement = 9;

        public const int Elements = 6;
        public static string ElementName(int number) => number == 0 ? "No element" : Zones.ElementNames.TryGetValue(number, out var n) ? n : "Element " + number;

        public static bool On => ArmsShopRows.On;
        /// <summary>A person of lobby_objects.json who keeps the shop.</summary>
        public static bool IsDealer(string lobbyObject) => On && Array.IndexOf(ArmsShopRows.Persons, lobbyObject) >= 0;
        public static bool IsAt(string place) => On && Zones.LobbyObjects.Any(o => o.Place == place && IsDealer(o.Id));
        public static ArmsShopRows.Trade ByNumber(int n) => On ? ArmsShopRows.Trades.FirstOrDefault(t => t.Number == n) : null;
        public static int GroupNumber(string group) => 1 + Array.FindIndex(ArmsShopRows.Groups, g => g.Key == group);
        /// <summary>Bound to the account, as online: not dropped and not put into a room shop (no shop takes them either). The common storage is the account's own.</summary>
        public static bool IsBound(uint code) => Array.IndexOf(ArmsShopRows.Bound, code) >= 0;

        /// <summary>What a trade would take out of a bag: nothing is changed here.</summary>
        public sealed class Look
        {
            public ArmsShopRows.Trade Trade;
            public int State = Closed;
            public List<KeyValuePair<BagItem, int>> Takes = new List<KeyValuePair<BagItem, int>>();
            public BagItem Weapon;      // the one he takes, null when he takes none
            public int Others;          // how many more of the same they have
            public int Emptied;         // places in the bag the trade frees
        }

        /// <summary>How many of a needed thing they have, at most as many as it takes ("10 of 10").</summary>
        public static int Have(Character c, ArmsShopRows.Need n) => Math.Min(n.Count, c.Items.Now.Where(i => (uint)i.Code == n.Code).Sum(i => Math.Max(0, i.Count)));

        public static Look LookAt(Account a, Character c, ArmsShopRows.Trade t)
        {
            var look = new Look { Trade = t };
            if (t == null || c == null || WeaponNumbers.TooHigh(t.Code)) return look;
            var bag = c.Items.Now;
            look.State = Ready;
            bool missing = false, worn = false;
            foreach (var n in t.Needs)
            {
                var all = bag.Where(i => (uint)i.Code == n.Code && i.Count > 0).ToArray();
                // the weakest first, one on the palette last: that is the one the player fights with
                var free = all.Where(i => i.Equipped == 0).OrderBy(i => BagFile.PaletteRowsOf(c, (uint)i.Id) != 0 ? 1 : 0).ThenBy(i => BagFile.ElementPercent(i)).ThenBy(i => i.Grind).ThenBy(i => i.Count).ThenBy(i => i.Id).ToArray();
                if (all.Sum(i => i.Count) < n.Count) { missing = true; continue; }
                if (free.Sum(i => i.Count) < n.Count) { worn = true; continue; }
                int left = n.Count;
                foreach (var i in free)
                {
                    if (left == 0) break;
                    int k = Math.Min(left, i.Count);
                    look.Takes.Add(new KeyValuePair<BagItem, int>(i, k));
                    if (k == i.Count) look.Emptied++;
                    left -= k;
                }
                if (n.Code >> 24 != BagFile.WeaponType) continue;
                look.Weapon = look.Takes.Last().Key;
                look.Others = all.Length - 1;
            }
            if (t.Once.Length > 0 && HadOnce(a, t.Once)) look.State = Once;
            else if (missing) look.State = Missing;
            else if (worn) look.State = Worn;
            else if (t.Better && look.Weapon != null && BagFile.ElementPercent(look.Weapon) >= ArmsShopRows.BetterMost) look.State = Best;
            else if (look.Emptied == 0 && !BagFile.Fits(c, t.Code, t.Count)) look.State = Full;
            return look;
        }

        public static bool HadOnce(Account a, string what) { var had = a?.OnceTraded; if (had == null) return false; lock (had) return had.Contains(what); }

        static readonly Random dice = new Dice();
        static readonly int testRoll = int.TryParse(Environment.GetEnvironmentVariable("PSU_TEST_ARMS_ROLL"), out int r) ? r : 0;      // practice servers only: always this percent

        /// <summary>The element a trade gives its weapon: any or the trade's own, the percent by SEGA's chances for a synthesized weapon; "better": always above the one that was brought.</summary>
        public static (int Element, int Percent) Roll(ArmsShopRows.Trade t, BagItem brought)
        {
            if (t.Element == 0) return (0, 0);
            int element = t.Element < 0 ? dice.Next(Elements) + 1 : t.Element, roll = dice.Next(ArmsShopRows.Percents.Sum(p => p.Value)), percent = 0;
            foreach (var p in ArmsShopRows.Percents) { percent = p.Key; roll -= p.Value; if (roll < 0) break; }
            if (testRoll > 0) percent = testRoll;
            if (t.Better && brought != null) percent = Math.Min(ArmsShopRows.BetterMost, Math.Max(percent, BagFile.ElementPercent(brought) + ArmsShopRows.BetterBy));
            return (element, percent);
        }

        // ---- where the parts come from

        static readonly Dictionary<string, Zones.Boss> Bosses = Zones.Bosses.GroupBy(b => b.Id).ToDictionary(g => g.Key, g => g.First());
        static string MissionOf(int quest) => Counters.Missions.FirstOrDefault(m => m.Quest == quest)?.Group ?? "";
        static bool InMission(ArmsShopRows.Drop d, int quest) => d.Mission == null || MissionOf(quest).StartsWith(d.Mission, StringComparison.Ordinal);

        /// <summary>What a defeated creature or boss, or a broken box, leaves of them, on top of its own drops; each row rolled by itself.</summary>
        public static List<Zones.Drop> Drops(string enemy, int level, Zones.Box box, int quest, Random dice)
        {
            var won = new List<Zones.Drop>();
            if (!On) return won;
            IEnumerable<ArmsShopRows.Drop> rows;
            if (box != null) { rows = ArmsShopRows.Drops.Where(d => d.Table >= 0 && d.Table == box.Table && d.Type == box.Type); level = ZoneFiles.EnemyLevelOf(quest); }
            else if (string.IsNullOrEmpty(enemy)) return won;
            else if (Bosses.TryGetValue(enemy, out var boss)) { rows = ArmsShopRows.Drops.Where(d => d.Boss && (d.From == "*" || d.From == boss.Moves)); level = ZoneFiles.EnemyLevelOf(quest); }
            else rows = ArmsShopRows.Drops.Where(d => d.Table < 0 && !d.Boss && (d.From == "*" || d.From == enemy));
            foreach (var d in rows)
                if (level >= d.Level && level <= d.To && InMission(d, quest) && dice.NextDouble() * 100 < d.Percent * Boost)
                    won.Add(new Zones.Drop { Group = d.From, Code = d.Code, Name = d.Name, Percent = (float)d.Percent, Amount = dice.Next(d.Count, d.CountMax + 1), Tier = "Rare" });
            return won;
        }

        /// <summary>What rank S in a mission gives of them (ClearItems.Of).</summary>
        public static IEnumerable<ClearItems.Thing> Clears(Counters.Mission m, string result) => !On || m?.Group == null || result != "S" ? Enumerable.Empty<ClearItems.Thing>()
            : ArmsShopRows.Clears.Where(c => m.EnemyLevel >= c.Level && m.Group.StartsWith(c.Mission, StringComparison.Ordinal)).Select(c => new ClearItems.Thing { Code = c.Code, Name = c.Name, Count = c.Count, From = 0, To = 99 });

        /// <summary>Test servers only, as UnusedWeapons.</summary>
        static readonly double Boost = double.TryParse(Environment.GetEnvironmentVariable("PSU_TEST_UNUSED_DROPS"), out var b) && b > 0 ? b : 1;
    }
}
