using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Data
{
    /// <summary>
    /// The photon arts of the PSP games (sheets/pspi_arts.json, added 2026-12-26). What each one is stands with every other art and item (Zones.PhotonArts, Zones.ItemDetails, Shops); here is only
    /// that Infinity's own creatures, who live in Clad 6's missions, now and then drop a disk on top of their own drops.
    /// </summary>
    public static class PspiArts
    {
        static readonly ILookup<string, PspiArtRows.Drop> ByCreature = PspiArtRows.Drops.ToLookup(d => d.From);

        public static List<Zones.Drop> Roll(string creature, int level, Random dice)
        {
            var won = new List<Zones.Drop>();
            if (level < PspiArtRows.Level) return won;
            foreach (var d in ByCreature[creature ?? ""])
                if (dice.NextDouble() * 100 < PspiArtRows.Percent * Boost) won.Add(new Zones.Drop { Group = creature, Code = d.Code, Name = d.Name, Percent = (float)PspiArtRows.Percent, Amount = 1, Tier = "Rare" });
            return won;
        }

        /// <summary>Test servers only: PSU_TEST_PSPI_ARTS=1000 makes the chance a thousand times as big.</summary>
        static readonly double Boost = double.TryParse(Environment.GetEnvironmentVariable("PSU_TEST_PSPI_ARTS"), out var b) && b > 0 ? b : 1;
    }
}
