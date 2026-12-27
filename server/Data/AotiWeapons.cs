using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// The weapons, mags and boards of AOTI nobody could get (sheets/aoti_weapons.json, added 2026-12-26): creatures and bosses drop them on top of their own drops, and with the sheet's on at 0
    /// nobody drops or sells them. What each one is stands with every other item; what a player has stays theirs either way.
    /// </summary>
    public static class AotiWeapons
    {
        const string Boss = "boss:";      // a sheet row for a boss names what it is (bosses.json moves), as every mission's boss has an id of its own
        static readonly ILookup<string, AotiWeaponRows.Drop> By = AotiWeaponRows.Drops.ToLookup(d => d.From);
        static readonly Dictionary<string, Zones.Boss> Bosses = Zones.Bosses.GroupBy(b => b.Id).ToDictionary(g => g.Key, g => g.First());

        /// <summary>What a defeated creature or boss leaves of them: each row rolled by itself, from its level on. quest: where a boss, whose fighter has no level of its own, gets one.</summary>
        public static List<Zones.Drop> Roll(string enemy, int level, int quest, Random dice)
        {
            var won = new List<Zones.Drop>();
            if (!AotiWeaponRows.On || string.IsNullOrEmpty(enemy)) return won;
            if (Bosses.TryGetValue(enemy, out var boss)) { enemy = Boss + boss.Moves; level = ZoneFiles.EnemyLevelOf(quest); }
            foreach (var d in By[enemy])
                if (level >= d.Level && dice.NextDouble() * 100 < d.Percent * Boost) won.Add(new Zones.Drop { Group = enemy, Code = d.Code, Name = d.Name, Percent = (float)d.Percent, Amount = 1, Tier = "Rare" });
            return won;
        }

        /// <summary>A counter doesn't show them while they are off (the rows in a host's own shop lists stay where they are).</summary>
        public static bool OffSale(uint code) { return !AotiWeaponRows.On && AotiWeaponRows.Codes.Contains(code); }

        /// <summary>Test servers only, as UnusedWeapons.</summary>
        static readonly double Boost = double.TryParse(Environment.GetEnvironmentVariable("PSU_TEST_UNUSED_DROPS"), out var b) && b > 0 ? b : 1;
    }
}
