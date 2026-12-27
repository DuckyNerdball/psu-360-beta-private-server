using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// The photon arts of the computer partners' and mags' blades and guns, from AOTI's kits (sheets/partner_arts.json, added 2026-12-27). Sega's partner brain has eight combos for a blade and presses the art button in five of them (82318F30),
    /// whether an art is there or not; ours had none linked, so in those combos a partner stood still. A partner's art is on the weapon, not learned: its level is the kit's and it never gains experience.
    /// damage_rules partner_arts_count: 0 as before.
    /// </summary>
    public static class PartnerArts
    {
        const uint First = 0x20000000;
        const int PartShift = 29, StepShift = 4, Last = 3, Melee = 0;

        /// <summary>Puts the kit's arts on the weapons of partner npc.</summary>
        public static void Give(Character c, int npc)
        {
            foreach (var i in c.Items)
                if (i.Type == BagFile.WeaponType && PartnerArtRows.Arts.TryGetValue(((long)npc << 32) | (uint)i.Code, out var a) && BagFile.ArtOf(a[0]) != null)
                    i.KitArt = new KnownArt { Code = a[0], Name = BagFile.ArtOf(a[0]).Name, Level = (int)a[1], FromKit = true };
        }

        /// <summary>The weapon word of a hit the server makes for a partner's art: which part of it, from the step of the swing their owner's game reported (0102 +38: 2x, 3x, 4x are parts 1, 2, 3, as 823DA698 takes their PP).</summary>
        public static uint Word(BagItem weapon, int step)
        {
            uint id = (uint)(weapon?.Id ?? 0);
            if (weapon?.KitArt == null || BagFile.ShotKind((uint)weapon.Code) != Melee) return id;
            int part = (step >> StepShift) - 1;
            return part < 1 || part > Last ? id | First : id | (uint)part << PartShift;
        }
    }
}
