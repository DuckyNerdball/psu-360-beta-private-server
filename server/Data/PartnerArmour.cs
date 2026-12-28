using System;
using System.Linq;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// The shields and units of the mags' forms and of the partners with a SUV weapon, as AOTI's kits have them (added 2026-12-27; sheets/partner_armour.json, tools/partner_armour.py).
    /// The game's partner brain dresses them itself as soon as it has their bag: one shield by level, then every unit (823166C0, action 1 of 0105 under their id); Lobby.PartnerItem answers.
    /// They wear the same from the start here, so that the server's numbers and the other players' games don't wait for it. damage_rules partner_armour; 0: none, and no SUV weapon for them.
    /// </summary>
    public static class PartnerArmour
    {
        public static int Rule = 1;      // damage_rules partner_armour (Lobby sets it)
        const int MiddleLevel = 25, HighLevel = 100;

        /// <summary>Which of these shields someone of this level wears: below 25 the lowest, 25 to 99 the second lowest, from 100 on the highest, by the third byte of the item (823166C0).</summary>
        public static uint Pick(uint[] shields, int level)
        {
            Func<uint, uint> rank = c => c >> 8 & 0xFF;
            uint low = shields.OrderBy(rank).First();
            if (level >= HighLevel) return shields.Reverse().OrderByDescending(rank).First();      // the later one of two alike
            if (level < MiddleLevel) return low;
            var above = shields.Where(c => rank(c) != rank(low)).OrderBy(rank).ToArray();
            return above.Length > 0 ? above[0] : low;
        }

        public static void Give(Character c, int npc, Func<long> nextId)
        {
            uint[] gear;
            if (Rule == 0 || !PartnerArmourRows.Items.TryGetValue(npc, out gear)) return;
            uint worn = Pick(gear.Where(g => g >> 24 == BagFile.LineType).ToArray(), c.Level);
            foreach (var code in gear) c.Items.Add(new BagItem { Id = nextId(), Code = code, Count = 1, Type = (int)(code >> 24), Equipped = code == worn || code >> 24 == BagFile.UnitType ? 1 : 0, Name = BagFile.NameOf(code) });
        }
    }
}
