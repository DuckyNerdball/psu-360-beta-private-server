using System;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// The technics that strengthen (added 2026-12-27): Shifta, Deband, Zodial, Retier, Megistar, and the shields Dizas and Rentis. Until now they did nothing at all. As Sega's server has it (823E1340, 823AB818, 823AB0D0): they always take, on the
    /// caster and friends alike, by the technic's own status and level; the caster's TP counts for nothing. A boost runs 120, 180 or 240 seconds and starts anew when cast again (ailments.json); a shield has no time and swallows 1, 2 or 3 blows.
    /// Whom it reaches the caster's game says, as for Resta. sheets/technic_boosts.json; damage_rules technic_boosts 0: as before.
    /// </summary>
    public static class TechnicBoosts
    {
        const uint Boosts = 0x640C, Guards = 0x620C;      // the attack's flags in 0E07 (823E1340)
        const int LevelsATier = 10;

        /// <summary>What a technic does to a friend it lands on, or null: not one of these.</summary>
        public static Combat.Outcome On(Combat.Copy k, Zones.PhotonArt cast, int level)
        {
            if (cast == null || k.Rule("technic_boosts") == 0 || !TechnicBoostRows.Rows.TryGetValue(cast.Code, out var r)) return null;
            int tier = Math.Min((Math.Max(1, level) - 1) / LevelsATier, r.Length - 2);
            var o = new Combat.Outcome { AilLevel = (int)r[tier + 1] - 1, Raises = r[0], Shows = (r[0] & Ailments.Shields) != 0 ? Guards : Boosts };
            return o;
        }
    }
}
