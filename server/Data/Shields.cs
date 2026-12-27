using System;
using System.Linq;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// What a line shield gives besides DFP, EVP and MST, and a weapon and a shield that belong together (added 2026-12-26: "Yes, like Sega"). Sega's server puts a shield's own ATP, TP, ATA and STA under the units'
    /// (823A94D0) and gives a weapon its set's bonus while the shield it names is worn (823A9360, 823A7E00): in an attack the bonus of the weapon that makes it, for the one who is hit both hands' (823A7640). Read from the
    /// bag each time, as Units, so nothing stays behind. sheets/shield_stats.json has the rows; damage_rules shields_count: 0 as before, 1 AOTI's numbers, 2 the beta's. The game is told none of this and shows none of it.
    /// </summary>
    public static class Shields
    {
        /// <summary>Numbers in the order of the stats in Sega's server: ATP, DFP, ATA, EVP, STA, LUCK, TP, MST.</summary>
        public sealed class Added { public int Atp, Dfp, Ata, Evp, Sta, Luck, Tp, Mst; public bool Worn; }
        static readonly Added Nothing = new Added();

        /// <summary>damage_rules shields_count, as the newest place was made with.</summary>
        public static int Counting = 1;

        /// <summary>damage_rules shield_element_most: the most of a shield's element, a body unit's percent in, that counts for the one who wears it. 100: Sega's.</summary>
        public static int ElementMost = 100;

        /// <summary>weapon: the one that makes the attack; null: for the one who is hit, whatever is in their hands.</summary>
        public static Added Of(Character c, BagItem weapon)
        {
            if (Counting == 0 || c == null) return Nothing;
            var sum = new Added();
            var line = Units.LineOf(c);
            if (line != null)
            {
                sum.Worn = true;
                if (ShieldRows.Gives.TryGetValue((uint)line.Code, out var rows))
                {
                    var r = rows[Counting == 2 ? 1 : 0];
                    sum.Atp = r[0]; sum.Tp = r[1]; sum.Ata = r[2]; sum.Sta = r[3];
                }
            }
            foreach (var hand in c.Items.Where(i => i.Equipped != 0 && i.Type == BagFile.WeaponType && (weapon == null || i == weapon)))
                if (ShieldRows.Sets.TryGetValue((uint)hand.Code, out var set) && (set.Shield == 0 || line != null && (uint)line.Code == set.Shield))
                {
                    var b = set.Gives;
                    sum.Atp += b[0]; sum.Dfp += b[1]; sum.Ata += b[2]; sum.Evp += b[3]; sum.Sta += b[4]; sum.Luck += b[5]; sum.Tp += b[6]; sum.Mst += b[7];
                }
            return sum;
        }

        /// <summary>The TP a player's shield, units and set add to a healing technic, in the same place as in every technic (823A8790).</summary>
        public static int HealTp(Character c, BagItem weapon) { return Counting == 0 || weapon == null ? 0 : Of(c, weapon).Tp + Units.Of(c).Tp; }
    }
}
