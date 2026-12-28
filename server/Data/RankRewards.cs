using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// What a clear pays at each result, as Sega's quest file of that mission and rank says (sheets/rank_rewards.json, made by tools/rank_rewards.py; added 2026-12-27): Meseta and class points,
    /// whole for every player of the party at the clear, by that player's own result, as the game's program pays them offline (823E4E58: 823DB5B8 the Meseta, 823D7700 the points). Online the game
    /// only shows what 0C09 says. A mission without a row (one of ours without a file, one of a player's) keeps rank_times' points, Clad 6's have the PSP disc's (InfinityRanks).
    /// </summary>
    public static class RankRewards
    {
        /// <summary>Points, Meseta: the mission's ranks C, B, A, S, S2, each with its results C, B, A, S.</summary>
        public sealed class Row { public string Mission; public int[][] Points, Meseta; }
        public sealed class Pay { public int Points, Meseta; }

        static readonly Dictionary<string, Row> Rows = RankRewardRows.Rows.GroupBy(r => r.Mission).ToDictionary(g => g.Key, g => g.First());
        static readonly string[] Results = { "C", "B", "A", "S" };

        /// <summary>What this mission pays for a result; null: as before. A result under C (the old rule's F) pays as C.</summary>
        public static Pay Of(Counters.Mission m, string result)
        {
            int rank = m == null ? -1 : Array.IndexOf(ImportedMissions.Ranks, m.Rank), at = Math.Max(0, Array.IndexOf(Results, result));
            return RankRewardRows.On && rank >= 0 && m.Group != null && Rows.TryGetValue(m.Group, out var r) && r.Points[rank][at] >= 0 ? new Pay { Points = r.Points[rank][at], Meseta = r.Meseta[rank][at] } : null;
        }
    }
}
