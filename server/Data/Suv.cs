using System;
using System.Linq;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Data
{
    /// <summary>
    /// The SUV weapons of the extra units called Busters and Attackers, as Sega's server has them (added 2026-12-27: "always sega way"; 823D6B18, 823A8EB8, 823A5EE0). A CAST from level 20 with one in the shield fills a gauge with
    /// every hit dealt and taken; full, normal attack and photon art pressed together call the weapon. It strikes with the character's own ATP times a number of its own: no weapon, unit or boost counts.
    /// damage_rules suv_count: 1 the beta's numbers (the only game with all twelve), 2 AOTI's for the six Busters, 0 none of it, as before. The gauge's gains are AOTI's. sheets/suv.json.
    /// </summary>
    public static class Suv
    {
        public const int Full = 10000, FirstLevel = 20;
        public static int Rule = 1;      // damage_rules suv_count (Lobby sets it)

        public sealed class Row { public int Number, Least, Accuracy, Element, ElementPercent, Reaction, Level, Flags, Angle, Height, Reach, Every, AotiMost, AotiLeast; public float Most; public uint Bit; }

        const int Percent = 100, Aoti = 2, Cast = 2, StatAtp = 0, StatAta = 2, StatLuck = 5, MostPower = 0x7FFF, SuvInRow = 0xA * 2;
        const int Sure = 1, StatusSure = 2, NoDefence = 4;
        public const int ShapeSize = 8, Shapes = 12;

        /// <summary>The SUV weapon this character could call: 1 to 12; 0 for none.</summary>
        public static int NumberOf(Character c)
        {
            if (Rule == 0 || c == null || BagFile.RaceOf(c) != Cast) return 0;
            var extra = c.Items.FirstOrDefault(i => i.Equipped != 0 && i.Type == BagFile.UnitType && ((uint)i.Code >> 16 & 0xFF) == Units.Extra);
            Units.Row[] rows;
            if (extra == null || !Zones.LineUnits.TryGetValue((uint)extra.Code, out rows) || rows[0].Bytes.Length < SuvInRow + 2) return 0;
            int number = Convert.ToInt32(rows[0].Bytes.Substring(SuvInRow, 2), 16);
            return number <= Shapes ? number : 0;
        }

        /// <summary>A computer partner's or mag form's shield and SUV unit, as AOTI's kits have them, behind the weapons in their bag (added 2026-12-27).</summary>
        public static void Equip(Character c, int npc, Func<long> nextId)
        {
            uint[] gear;
            if (Rule == 0 || !SuvRows.Partners.TryGetValue(npc, out gear)) return;
            foreach (var code in gear) c.Items.Add(new BagItem { Id = nextId(), Code = code, Count = 1, Type = (int)(code >> 24), Equipped = 1, Name = BagFile.NameOf(code) });
            if (NumberOf(c) == 0) c.Items.RemoveAll(i => gear.Contains((uint)i.Code));      // nobody who could call it
        }

        /// <summary>Whether hits fill their gauge (823D51E8, 823D50C8).</summary>
        public static bool Fills(Character c) { return NumberOf(c) != 0 && c.Level >= FirstLevel; }

        /// <summary>What a hit gives: the last step its share of the target's full health reaches (823D6930, 823D69A8).</summary>
        public static int Gain(bool dealt, int amount, int full)
        {
            if (amount <= 0 || full <= 0) return 0;
            long percent = (long)amount * Percent / full;
            return (dealt ? SuvRows.Dealt : SuvRows.Taken).Where(s => s[0] <= percent).Select(s => s[1]).DefaultIfEmpty(0).Last();
        }

        /// <summary>The hit of a called one (823A8EB8), its status and reaction in the outcome.</summary>
        public static Combat.Outcome Hit(Combat.Copy k, Character c, int number, Combat.Stats target, uint from, Random dice)
        {
            var row = SuvRows.Rows[number - 1];
            var own = BagFile.NumbersOf(c).Stats;
            int least, most;
            Power(row, own[StatAtp], out least, out most);
            var hit = Combat.Hit(k, new Combat.Stats { Atp = Math.Min(MostPower, least + dice.Next(most - least + 1)), Ata = row.Accuracy + own[StatAta], Luck = own[StatLuck], NoDefence = (row.Flags & NoDefence) != 0,
                Sure = (row.Flags & Sure) != 0, Element = Zones.ElementBytes.ContainsKey(row.Element) ? Zones.ElementBytes[row.Element] : 0, ElementPercent = row.ElementPercent }, target, dice);
            if (hit.Damage <= 0) return hit;
            hit.Reaction = EnemyHits.Reaction(BagFile.ReactionFlags(row.Reaction)) | from;
            hit.Ailments = row.Bit; hit.AilLevel = row.Level - 1; hit.AilLuck = own[StatLuck]; hit.AilAlways = (row.Flags & StatusSure) != 0;
            return hit;
        }

        /// <summary>Between which two numbers its power is thrown.</summary>
        public static void Power(Row row, int atp, out int least, out int most)
        {
            bool aoti = Rule == Aoti && row.AotiMost > 0;
            least = (int)(float)((float)((float)(aoti ? row.AotiLeast : row.Least) * 0.01f) * (float)atp);
            most = Math.Max(least, aoti ? (int)(float)((float)((float)row.AotiMost * 0.01f) * (float)atp) : (int)(float)((float)atp * row.Most));
        }

        /// <summary>The twelve shapes as the bag carries them (0A0A +2298, 82212840 turns them round): half the angle, height, reach, time between two hits.</summary>
        public static byte[] ShapeRows()
        {
            var b = new byte[Shapes * ShapeSize];
            if (Rule == 0) return b;
            foreach (var row in SuvRows.Rows)
            {
                int at = (row.Number - 1) * ShapeSize;
                W.U32(b, at, (uint)row.Angle); W.U16(b, at + 4, (ushort)row.Height);
                b[at + 6] = (byte)row.Reach; b[at + 7] = (byte)row.Every;
            }
            return b;
        }
    }
}
