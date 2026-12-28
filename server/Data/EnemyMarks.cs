using System.Collections.Generic;
using System.Linq;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// A creature that leads its group, or has a weapon or a shield its fellows don't have (sheets/enemy_marks.json, made by tools/enemy_marks.py; added 2026-12-27, "yes all questions about segas way do it and build it").
    /// Sega's enemy file switches it on for the entry (+4 to +8): the game puts the part on the creature, and Sega's server multiplies its numbers (823AC328: a row of the Param file for each switch that is on, one after
    /// the other; its two callers, 823AD088 for a blow of the creature's and 823AD920 for one it takes, read them all but the stamina's). Our groups have Sega's switches where they are Sega's own, row by row; a group changed since then loses them. damage_rules creature_marks 0: none of it.
    /// </summary>
    public static class EnemyMarks
    {
        public const int Atp = 0, Dfp = 1, Ata = 2, Evp = 3, Sta = 4, Luck = 5, Tp = 6, Mst = 7, Count = 8, Switches = 5, Leader = 1;
        public static volatile int Rule = 1;

        /// <summary>Sega's switches onto a group's rows, if it still is what they were read for.</summary>
        public static void Put(Zones.Spawn group)
        {
            if (!EnemyMarkRows.Fights.TryGetValue(group.Id, out var f)) return;
            var rows = group.Waves.SelectMany(w => w.Enemies).ToList();
            if (string.Join(" ", rows.Select(r => r.Enemy + "*" + r.Count)) != f.Who) return;
            for (int i = 0; i < rows.Count; i++) rows[i].Marks = (f.On[i] & Leader) != 0 && f.On[i] >= 0 && rows[i].Count != 1 ? f.On[i] & ~Leader : f.On[i];      // a leader's entry is one creature, whatever its count says (82348E10)
        }

        /// <summary>What a kind's numbers are multiplied by with these switches; null: nothing changes.</summary>
        public static float[] TimesOf(int kind, int marks)
        {
            if (marks <= 0) return null;
            float[] all = null;
            for (int i = 0; i < Switches; i++)
                if ((marks & 1 << i) != 0 && EnemyMarkRows.Times.TryGetValue(kind << 3 | i, out var row))
                {
                    if (all == null) all = Enumerable.Repeat(1f, Count).ToArray();
                    for (int k = 0; k < Count; k++) all[k] = row[k] * all[k];
                }
            return all;
        }
    }
}
