using System;
using System.Linq;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// The parts of a skill art (added 2026-12-26). An art gains a second part at level 11 and a third at 21. The player's game names the part in the three bits above the weapon's id (821E2738, 823ABA90): 1, 2 or 3, and 0 for
    /// a plain blow; a shot, a throw and the left hand's gun always say 0. Sega's server takes that part's own attack (823A7FF0, 823E01B0, 823DFBC0) and the art's one accuracy. Until now only the 1 was known here, so
    /// the second and third part hit as a plain blow and taught nothing. damage_rules art_parts_count: 0 as before. sheets/art_parts.json has the numbers.
    /// </summary>
    public static class ArtParts
    {
        /// <summary>damage_rules art_parts_count, as the newest place was made with.</summary>
        public static int Counting = 1;

        const uint Named = 0x1FFFFFFF, First = 0x20000000;
        const int PartShift = 29, Last = 3, LevelsATier = 10, Tenths = 10, Melee = 0;

        /// <summary>Which part of an art a hit's weapon word names, 0 for none.</summary>
        public static int PartOf(uint word)
        {
            if (word == uint.MaxValue) return 0;
            if (Counting == 0) return (word & First) != 0 ? 1 : 0;
            int part = (int)(word >> PartShift);
            return part <= Last ? part : 0;
        }

        /// <summary>The weapon it names, from the bag, or null; also for a word no game sends: a part above 3, or a second or third one of a weapon that has no skill arts.</summary>
        public static BagItem WeaponOf(Character c, uint word)
        {
            if (word == uint.MaxValue) return null;
            uint id = word & ~First, part = word >> PartShift;
            var weapon = c.Items.FirstOrDefault(i => (uint)i.Id == (Counting == 0 ? id : word & Named) && i.Type == BagFile.WeaponType);
            return weapon == null || Counting == 0 || part <= 1 || part <= Last && BagFile.ShotKind((uint)weapon.Code) == Melee ? weapon : null;
        }

        /// <summary>An art's attack % for a part: first is the first part's (BagFile.ArtRow). A part the art hasn't got at that level counts as the first: a word can't claim more than the art has.</summary>
        public static int Attack(BagItem weapon, Zones.PhotonArt art, int level, int part, int first)
        {
            if (Counting == 0) return first;
            int percent = first, tier = Math.Min((level - 1) / LevelsATier, art.Tiers.Length - 1), step = (level - 1) % LevelsATier;
            if (part > 1 && ArtPartRows.Parts.TryGetValue(art.Code, out var tiers) && tier < tiers.Length)
            {
                var r = tiers[tier][part - 2];      // attack, growth, and the source's lowest and highest over the tier, as the first part's (BagFile.Grown)
                if (r != null) percent = r[2] > 0 ? r[2] + (int)Math.Round((r[3] - r[2]) * step / (double)(LevelsATier - 1), MidpointRounding.AwayFromZero) : r[0] + r[1] * step;
            }
            return ArtPartRows.Strong.TryGetValue((uint)weapon.Code, out int tenths) ? percent * tenths / Tenths : percent;
        }
    }
}
