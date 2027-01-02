using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>The things a clear gives for an S, as Sega's quest file of that mission and rank says (sheets/clear_items.json, made by tools/rank_rewards.py; added 2026-12-27). They go into the bag of everybody who got one, Lobby.GiveClearItems.</summary>
    public static class ClearItems
    {
        public sealed class Thing { public uint Code; public string Name; public int Count, From, To; }
        /// <summary>Given: the mission's ranks C, B, A, S, S2.</summary>
        public sealed class Row { public string Mission; public Thing[][] Given; }

        static readonly Dictionary<string, Row> Rows = ClearItemRows.Rows.GroupBy(r => r.Mission).ToDictionary(g => g.Key, g => g.First());

        /// <summary>roll: 0 to 99, one for the whole clear: of two things that share it one comes.</summary>
        public static List<Thing> Of(Counters.Mission m, string result, int roll)
        {
            int rank = m == null ? -1 : Array.IndexOf(ImportedMissions.Ranks, m.Rank);
            return ClearItemRows.On && result == "S" && rank >= 0 && m.Group != null && Rows.TryGetValue(m.Group, out var r) ? r.Given[rank].Where(t => roll >= t.From && roll <= t.To).Concat(ArmsShop.Clears(m, result)).ToList() : ArmsShop.Clears(m, result).ToList();      // Clears: the Edel parts of Gawik's shop (added 2026-12-30)
        }
    }
}
