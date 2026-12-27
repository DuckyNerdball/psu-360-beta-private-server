using System;
using System.Linq;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// What a technic that heals does (added 2026-12-27; 823A8790, 823AB0D0, 823AB1D8): as much as an attack technic would have power (TechnicHits.Power: the caster's TP, the weapon's rolled between its ends, grinds, shield, units and set, times the
    /// technic's percent, times what raises or lowers TP), no more than is missing. Giresta raises the fallen with that much; Resta and Reverser do nothing for them. Until now neither the roll, the grinds nor a boost of TP counted, and any heal
    /// on a fallen player gave them health here while the games left them lying. damage_rules heals_count 0: so.
    /// </summary>
    public static class TechnicHeals
    {
        const int FlagsAt = 0xC, KindAt = 1, Helps = 1, Light = 5, TechnicWeapon = 3; const byte Raises = 0x40, Cures = 0x20;      // the row's flags (+F: 823E1340)
        const uint Revival = 0x5C0C;      // the attack's flags in 0E07

        /// <summary>Resta, Giresta or Reverser: a light technic of the helping kind.</summary>
        public static bool Is(Zones.PhotonArt t) => t != null && t.Technic && t.Family == Light && (TechnicHits.Byte(t.Tiers[0].Head, KindAt) & 0xF) == Helps;
        public static bool RaisesFallen(Zones.PhotonArt t) => Is(t) && (TechnicHits.Byte(t.Tiers[0].Pairs, FlagsAt) & Raises) != 0;
        public static bool OnlyCures(Zones.PhotonArt t) => Is(t) && TechnicHits.PercentOf(t, 1) <= 0 && (TechnicHits.Byte(t.Tiers[0].Pairs, FlagsAt) & Cures) != 0;

        /// <summary>What it does to a player with hp of max. weapon: what it was cast with. level: a computer partner's or mag's, from their weapon; 0: the caster's own. Null: not such a technic, or the switch is off.</summary>
        public static Combat.Outcome On(Combat.Copy k, Character c, BagItem weapon, Zones.PhotonArt cast, int level, double times, int hp, int max, Random dice)
        {
            if (k.Rule("heals_count") == 0 || c == null || !Is(cast)) return null;
            var o = new Combat.Outcome();
            if (hp <= 0 && !RaisesFallen(cast)) return o;
            if (level <= 0) level = BagFile.LevelOfTechnic(c, cast);
            int power = weapon == null ? 0 : TechnicHits.Power(c, weapon, TechnicHits.PercentOf(cast, level), times, dice);
            o.Healed = Math.Max(0, Math.Min(power, max - hp));
            if (hp <= 0 && o.Healed > 0) { o.StandsUp = true; o.Shows = Revival; }
            return o;
        }

        /// <summary>What a hit was cast with: the technic weapon it names, else the left hand's T-Mag the cast came from, else the rod or wand in hand.</summary>
        public static BagItem With(Character c, uint word, BagItem last)
        {
            const uint Named = 0x1FFFFFFF;
            Func<BagItem, bool> casts = i => i != null && i.Type == BagFile.WeaponType && BagFile.ShotKind((uint)i.Code) == TechnicWeapon;
            var named = word == 0 || word == uint.MaxValue ? null : c?.Items.FirstOrDefault(i => (uint)i.Id == (word & Named));
            return casts(named) ? named : casts(last) ? last : c?.Items.Where(i => i.Equipped != 0 && casts(i)).OrderBy(i => BagFile.LeftTMag((uint)i.Code)).FirstOrDefault();      // no T-Mag cast it (last), so it was the right hand's
        }
    }
}
