using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// Where the line shield units come from that nobody could get (sheets/unit_sources.json, added 2026-12-26): creatures, bosses and the boxes after a mission give them on top of whatever they give, each row
    /// rolled by itself, so no other drop changes. With the sheet's on at 0 nobody drops or sells them; what a player has stays theirs.
    /// </summary>
    public static class UnitSources
    {
        const string Boss = "boss:";      // as every mission's boss has an id of its own, a row names what it is (bosses.json moves)
        static readonly ILookup<string, UnitSourceRows.Drop> By = UnitSourceRows.Drops.Where(d => d.Mission == null).ToLookup(d => d.From);
        static readonly UnitSourceRows.Drop[] Boxes = UnitSourceRows.Drops.Where(d => d.Mission != null).ToArray();
        static readonly Dictionary<string, Zones.Boss> Bosses = Zones.Bosses.GroupBy(b => b.Id).ToDictionary(g => g.Key, g => g.First());

        /// <summary>What a defeated creature or boss leaves of them. quest: where a boss, whose fighter has no level of its own, gets one.</summary>
        public static List<Zones.Drop> Roll(string enemy, int level, int quest, Random dice)
        {
            if (!UnitSourceRows.On || string.IsNullOrEmpty(enemy)) return new List<Zones.Drop>();
            if (Bosses.TryGetValue(enemy, out var boss)) { enemy = Boss + boss.Moves; level = ZoneFiles.EnemyLevelOf(quest); }
            return Won(By[enemy], level, dice);
        }

        /// <summary>What a broken box of a mission leaves of them: its drop list and number say whether it is the one after the mission.</summary>
        public static List<Zones.Drop> RollBox(int table, int type, int quest, Random dice)
        {
            if (!UnitSourceRows.On || !Boxes.Any(d => d.Table == table && d.Type == type)) return new List<Zones.Drop>();
            string mission = Counters.Missions.FirstOrDefault(m => m.Quest == quest)?.Group ?? "";
            return Won(Boxes.Where(d => d.Table == table && d.Type == type && mission.StartsWith(d.Mission, StringComparison.Ordinal)), ZoneFiles.EnemyLevelOf(quest), dice);
        }

        static List<Zones.Drop> Won(IEnumerable<UnitSourceRows.Drop> rows, int level, Random dice)
        {
            return rows.Where(d => level >= d.Level && level <= d.To && dice.NextDouble() * 100 < d.Percent * Boost)
                .Select(d => new Zones.Drop { Group = d.From, Code = d.Code, Name = d.Name, Percent = (float)d.Percent, Amount = 1, Tier = "Rare" }).ToList();
        }

        /// <summary>A counter doesn't show them while they are off (the rows in a host's own shop lists stay where they are).</summary>
        public static bool OffSale(uint code) { return !UnitSourceRows.On && UnitSourceRows.Sold.Contains(code); }

        /// <summary>Test servers only, as UnusedWeapons.</summary>
        static readonly double Boost = double.TryParse(Environment.GetEnvironmentVariable("PSU_TEST_UNUSED_DROPS"), out var b) && b > 0 ? b : 1;
    }
}
