using System;
using System.Linq;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Data
{
    /// <summary>
    /// What a technic does to a creature, as Sega's server works it out (added 2026-12-26: "Yes, like Sega"; 823A8790, 823E1340, 823AB410): the caster's TP, the weapon's (rolled between its low and high end), its grinds and the
    /// TP of shield, units and set, times the technic's percent at its level (photon_arts.json tiers: attack, growth) and times what raises or lowers TP; less the creature's MST, not its DFP. It never misses. Its element counts
    /// 10 percent and one more a level, and 4 for each further technic on the weapon while all of them are of that element. Until now a rod or wand hit with the caster's ATP and the weapon's full TP whatever the technic.
    /// damage_rules technics_count: 0 as before, 1 AOTI's rows, 2 the beta's (they are the same for every attack technic). sheets/technic_hits.json has the weapons' low ends and the creatures' MST.
    /// </summary>
    public static class TechnicHits
    {
        /// <summary>A technic on its way, and the weapon it came from.</summary>
        public sealed class Throw { public BagItem Weapon; public Zones.PhotonArt Technic; public int Level, More; }

        const uint NoWeapon = uint.MaxValue, Named = 0x1FFFFFFF, Diverse = 0x06040600;      // the hit's weapon word (823ABA90): the item's id is what is left without its top three bits. Diverse: its number is PP, not damage
        const int TechnicWeapon = 3, KindAt = 1, FlagsAt = 0xC, Attacks = 0, StatTp = 6, StatLuck = 5, PowerAt = 6, Percent = 100, RollMax = 101, LevelsATier = 10, BaseElement = 10, SameElement = 4, Most = 0x7FFF;
        const byte NoDefence = 2;

        /// <summary>
        /// A hit of this technic (which one it is, Lobby.HitCast says), or null: a blow or shot of another weapon, or one no longer in the bag, worked out as any other. The weapon is the one the hit names, from the bag even if it is no longer in the
        /// hand: some technics go on hitting for half a minute. level and more: for computer partners and mags, whose technics are their weapon's: its level there (else the character's) and what its other technics add to the element percent.
        /// </summary>
        public static Throw Of(Character c, uint word, Zones.PhotonArt technic, int level, int more = 0)
        {
            if (c == null || technic == null || !technic.Technic) return null;
            var weapon = word == NoWeapon ? c.Items.Where(i => i.Equipped != 0 && i.Type == BagFile.WeaponType && BagFile.ShotKind((uint)i.Code) == TechnicWeapon).OrderBy(i => BagFile.LeftTMag((uint)i.Code)).FirstOrDefault()      // the right hand's first (2026-12-27)
               
                : c.Items.FirstOrDefault(i => (uint)i.Id == (word & Named) && i.Type == BagFile.WeaponType);
            if (weapon == null || BagFile.ShotKind((uint)weapon.Code) != TechnicWeapon) return null;
            return new Throw { Weapon = weapon, Technic = technic, Level = level > 0 ? level : BagFile.LevelOfTechnic(c, technic),
                More = level > 0 ? more : SameElementMore(weapon.Technics.Select(t => BagFile.TechnicOf(c, t))) };
        }

        /// <summary>The power a technic has, to harm or to heal (823A8790): (the caster's TP, the weapon's rolled between its low and high end, its grinds, the TP of units, shield and set) x percent, x what raises or lowers TP now.</summary>
        public static int Power(Character c, BagItem weapon, int percent, double times, Random dice)
        {
            int high = R.U16(BagFile.DetailData((uint)weapon.Code), PowerAt), low;
            if (!TechnicRows.LowTp.TryGetValue((uint)weapon.Code, out low) || low > high) low = high;
            int tp = BagFile.NumbersOf(c).Stats[StatTp] + low + dice.Next(high - low + 1) + BagFile.GrindAtp(weapon) + Units.Of(c).Tp + Shields.Of(c, weapon).Tp;
            int power = (int)((float)((float)(tp * percent) * 0.01f));
            return Math.Max(0, Math.Min(Most, (int)((float)power * (float)times)));
        }

        /// <summary>What it does. times: what raises or lowers the caster's TP now; target: the creature's numbers, its MST in; last: what the finished power goes through (Drains, added 2026-12-27).</summary>
        public static Combat.Outcome Hit(Combat.Copy k, Character c, Throw w, double times, Combat.Stats target, Random dice, Func<int, int> last = null, bool timed = false)
        {
            int percent = PercentOf(w.Technic, w.Level);
            if (!Hurts(w.Technic) || percent <= 0) return new Combat.Outcome { Lands = true };      // Jellen and its like do no harm of their own (823E1340: kinds 2 and 3)
            var gear = Shields.Of(c, w.Weapon); var units = Units.Of(c);
            var stats = BagFile.NumbersOf(c).Stats;
            int attack = Power(c, w.Weapon, percent, times, dice);
            if (last != null) attack = last(attack);
            double raw = attack * Combat.ElementFactor(new Combat.Stats { Element = Zones.ElementBytes[w.Technic.Family], ElementPercent = Math.Min(Percent, BaseElement + w.Level - 1 + w.More) }, target);
            if ((Byte(TierOf(w.Technic, w.Level).Pairs, FlagsAt) & NoDefence) == 0) raw -= target.Mst;
            if (raw <= 0) return new Combat.Outcome();
            raw *= k.Rule("damage_scale");
            double chance = k.Rule("crit_percent") + Math.Max(0, stats[StatLuck] + units.Luck + gear.Luck - target.Luck) * k.Rule("crit_per_luck");
            bool critical = dice.Next(RollMax) < chance || timed;
            if (critical) raw *= k.Rule("crit_multiplier");
            return new Combat.Outcome { Critical = critical, Damage = (int)raw };
        }

        /// <summary>A technic that strikes, not one that heals, helps or lowers (its head's second byte, low half: 823E0B00).</summary>
        public static bool Hurts(Zones.PhotonArt t) { return t.Code != Diverse && (Byte(t.Tiers[0].Head, KindAt) & 0xF) == Attacks; }

        /// <summary>Its percent of the caster's TP at a level; the last tier goes on past its ten levels, as in 823E0B00.</summary>
        public static int PercentOf(Zones.PhotonArt t, int level)
        {
            int tier = Math.Min((level - 1) / LevelsATier, t.Tiers.Length - 1);
            return Math.Max(0, Math.Min(Most, t.Tiers[tier].Attack + t.Tiers[tier].AttackGrowth * (level - 1 - tier * LevelsATier)));
        }

        /// <summary>823DF120: every further technic linked to the weapon adds 4 while all are of one element; a mixed weapon adds nothing.</summary>
        public static int SameElementMore(System.Collections.Generic.IEnumerable<Zones.PhotonArt> onWeapon)
        {
            var linked = onWeapon.Where(t => t != null).ToArray();
            return linked.Length > 1 && linked.All(t => t.Family == linked[0].Family) ? (linked.Length - 1) * SameElement : 0;
        }

        /// <summary>A creature's MST at its level (823AD920), a boss's by its own file (823B3968); one of neither has the level's own, as its other numbers come from the same table.</summary>
        public static int Mst(int type, int level, string boss, double dfpRate)
        {
            double[] own;
            if (boss != null && TechnicRows.BossMst.TryGetValue(boss, out own)) return (int)(own[0] + own[1] * Math.Max(1, Math.Min(200, level)));
            int known = TechnicRows.MstLevels.Length, at = Math.Max(1, level);
            double floor = at <= known ? TechnicRows.MstLevels[at - 1] : (double)TechnicRows.MstLevels[known - 1] * Combat.AtpAt(at) / Math.Max(1, Combat.AtpAt(known));      // past Sega's 200 levels as the creatures' TP does (Combat.EnemyHit)
            float rate;
            return (int)(floor * (TechnicRows.MstRates.TryGetValue(type, out rate) ? rate : dfpRate));
        }

        static Zones.ArtTier TierOf(Zones.PhotonArt t, int level) { return t.Tiers[Math.Min((level - 1) / LevelsATier, t.Tiers.Length - 1)]; }
        internal static byte Byte(string hex, int at) { return Convert.ToByte(hex.Substring(at * 2, 2), 16); }
    }
}
