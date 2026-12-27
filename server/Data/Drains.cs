using System;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// What a weapon, bullet or technic does to the one who uses it, as Sega's server works it out (added 2026-12-27: "always sega way"). Its status number is a place among the ailments no creature can have:
    /// it gives back a share of the health the hit took (Kyumeisei-shiki, Megiverse, Chainsawd) or costs a share of it (Boma Duranga, Regrant; 823A6780), or the hit grows stronger the more health its owner has lost
    /// (Yak Zagenga, Nosmegid). That last one the beta's program leaves out; Sega's PC game of 2010 has it (0067AFC0). The shares stand in itemCommonParam, five levels each.
    /// damage_rules drains_count: 0 none of it, 1 AOTI's levels and shares, 2 the beta's. sheets/drains.json.
    /// </summary>
    public static class Drains
    {
        public enum Kind { Gives, Costs, Stronger }

        /// <summary>One weapon's, bullet's or technic's, at the level its art has now. Share: percent, 0 for nothing.</summary>
        public sealed class Now { public Kind Does; public int Share; }

        const int LevelsATier = 10, Percent = 100, Most = 0x7FFF, Beta = 2, SurelyAll = 100;

        /// <summary>What this one does (code: BagFile.GivingOf), or null.</summary>
        public static Now Of(int rule, uint code, int artLevel)
        {
            DrainRows.Row row;
            if (rule == 0 || code == 0 || !DrainRows.Rows.TryGetValue(code, out row)) return null;
            var levels = rule == Beta ? row.BetaLevels : row.Levels;
            int level = levels[Math.Min((Math.Max(1, artLevel) - 1) / LevelsATier, levels.Length - 1)];
            if (level < 1) return null;
            var shares = (rule == Beta ? DrainRows.BetaShares : DrainRows.Shares)[(int)row.Does];
            return new Now { Does = row.Does, Share = level > shares.Length ? SurelyAll : shares[level - 1] };
        }

        /// <summary>A share of what the hit took from the creature (823A68D4: in single precision, the rest cut off).</summary>
        public static int Amount(Now d, int taken) { return (int)(float)((float)((float)d.Share * (float)taken) * 0.01f); }

        /// <summary>A power once its owner's lost health counts: power x (100 + share x lost / full) / 100, each division cut off (0067B030).</summary>
        public static int Stronger(Now d, int power, int hp, int full)
        {
            if (d == null || d.Does != Kind.Stronger || full <= 0) return power;
            return Math.Max(0, Math.Min(Most, (int)((long)(Percent + d.Share * Math.Max(0, full - hp) / full) * power / Percent)));
        }
    }
}
