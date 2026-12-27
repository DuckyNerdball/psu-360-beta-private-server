using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Data
{
    /// <summary>
    /// The units in a player's line shield (added 2026-12-26: "Yes, like Sega"). Sega's server puts a shield's and its units' numbers together each time armour is put on or taken off (823A94D0) and adds them
    /// wherever it needs a stat: in a blow (823A7FF0), a shot (823A83A8), a technic (823A8790), and for the one who is hit (823D5E90); always beside the stat, before an art's percent and before what raises or
    /// lowers it. Here they are read from the bag each time, so nothing can stay behind. sheets/line_units.json has the rows; damage_rules units_count: 0 as before, 1 AOTI's numbers, 2 the beta's.
    /// Reach, area and speed are the games' own business: they do as the twelve bytes say that come with the answer to putting armour on (823A7910).
    /// </summary>
    public static partial class Units
    {
        /// <summary>All of them together, and the shield they are in.</summary>
        public sealed class Sum { public int Tp, Mst, Atp, Ata, Dfp, Evp, Element, Sta, Luck, HpStep, PpBack; public BagItem Line; public readonly Row[] In = new Row[Slots + 1]; public bool Any; }

        const int Ten = 10, Slots = 4, Head = 1, Arm = 2, Body = 3;
        internal const int Extra = 4;
        const int LineRankAt = 0x10, LineSlotsAt = 0x12, LineClassesAt = 0xE;      // in a shield's detail (its row +1, +12, +16: 823DACB0)
        static readonly Sum Nothing = new Sum();

        /// <summary>damage_rules units_count, as the newest place was made with.</summary>
        public static int Counting = 1;

        static int SlotOf(BagItem unit) => (int)((uint)unit.Code >> 16 & 0xFF);
        static Row RowOf(BagItem unit) { Row[] r; return Zones.LineUnits.TryGetValue((uint)unit.Code, out r) ? r[Counting == 2 ? 1 : 0] : null; }

        /// <summary>Whether a unit goes into a shield: the shield has that place, and its rank is not below the unit's (823DACB0).</summary>
        static bool Fits(BagItem line, BagItem unit)
        {
            var d = BagFile.DetailData((uint)line.Code);
            var row = RowOf(unit);
            return row != null && (d[LineSlotsAt] >> SlotOf(unit) - 1 & 1) != 0 && d[LineRankAt] >> 4 >= row.Rank;
        }

        /// <summary>The shield a character wears, or null: none, or one their type can't wear.</summary>
        public static BagItem LineOf(Character c)
        {
            var line = c.Items.FirstOrDefault(i => i.Equipped != 0 && i.Type == BagFile.LineType);
            return line == null || (R.U16(BagFile.DetailData((uint)line.Code), LineClassesAt) >> BagFile.JobOf(c) & 1) == 0 ? null : line;
        }

        /// <summary>What the units a character wears give them now.</summary>
        public static Sum Of(Character c)
        {
            if (Counting == 0 || c == null) return Nothing;
            var worn = c.Items.Where(i => i.Equipped != 0 && i.Type == BagFile.UnitType).ToList();
            if (worn.Count == 0) return Nothing;
            var line = LineOf(c);
            if (line == null) return Nothing;
            var sum = new Sum { Line = line };
            foreach (var unit in worn)
            {
                int slot = SlotOf(unit);
                if (slot < Head || slot > Extra || sum.In[slot] != null || !Fits(line, unit)) continue;
                var r = sum.In[slot] = RowOf(unit);
                sum.Any = true;
                sum.Tp += r.Tp; sum.Mst += r.Mst; sum.Atp += r.Atp; sum.Ata += r.Ata; sum.Dfp += r.Dfp; sum.Evp += r.Evp; sum.Sta += r.Sta; sum.Luck += r.Luck;
                sum.Element += r.Element; sum.HpStep += r.HpStep; sum.PpBack += r.PpBack;
            }
            return sum;
        }

        /// <summary>Putting this on takes that off: a unit only another in its place; a shield the units it has no place for (823DACB0).</summary>
        public static bool Replaces(BagItem item, BagItem worn)
        {
            if (Counting == 0 || worn.Type != BagFile.UnitType) return false;
            return item.Type == BagFile.UnitType ? SlotOf(item) == SlotOf(worn) : item.Type == BagFile.LineType && !Fits(item, worn);
        }

        /// <summary>
        /// The units a shield about to be put on throws out, a bit a place (1 &lt;&lt; place), for the answer's +0x37: Sega's server adds them to what the game sent there (823DAEE4), and the game takes those
        /// units off its own character (82239BC0). Without them it would go on showing a unit that no longer counts. Ask before Wear.
        /// </summary>
        public static byte ThrownOut(Character c, BagItem item)
        {
            int bits = 0;
            if (Counting != 0 && item != null && item.Type == BagFile.LineType)
                foreach (var unit in c.Items.Where(i => i.Equipped != 0 && Replaces(item, i))) bits |= 1 << SlotOf(unit);
            return (byte)bits;
        }

        /// <summary>The worn unit that glows about the player, or whose SUV weapon others must know to show it; or null.</summary>
        public static BagItem Glowing(Character c)
        {
            var extra = Of(c).In[Extra];
            return extra == null || extra.Glow == 0 && Suv.NumberOf(c) == 0 ? null : c.Items.First(i => i.Equipped != 0 && i.Type == BagFile.UnitType && SlotOf(i) == Extra);
        }

        /// <summary>A shield that comes off takes its units along (823DA980).</summary>
        public static void ComeOff(Character c, BagItem item)
        {
            if (Counting != 0 && item.Type == BagFile.LineType) foreach (var unit in c.Items.Where(i => i.Equipped != 0 && i.Type == BagFile.UnitType)) unit.Equipped = 0;
        }

        /// <summary>The bytes that go with putting armour on, for all of it together (823A7910): area, reach and range, speed and PP. Null: as the item's own row has them, as before.</summary>
        public static byte[] Shown(Character c, BagItem item)
        {
            if (Counting == 0 || item == null || item.Type != BagFile.LineType && item.Type != BagFile.UnitType) return null;
            var b = new byte[BagFile.EquipBytes];
            var sum = Of(c);
            var line = sum.Line ?? c.Items.FirstOrDefault(i => i.Equipped != 0 && i.Type == BagFile.LineType);
            Row none = new Row(), head = sum.In[Head] ?? none, arm = sum.In[Arm] ?? none, extra = sum.In[Extra] ?? none;
            b[0] = line == null ? (byte)0 : (byte)(BagFile.DetailData((uint)line.Code)[LineSlotsAt] >> 4);
            b[1] = (byte)head.TechArea; b[2] = (byte)head.TechSpeed; b[9] = (byte)head.TechPp;
            b[3] = (byte)arm.BlowReach; b[5] = (byte)arm.ShotRange; b[6] = (byte)arm.ShotSpeed; b[10] = (byte)arm.SkillPp; b[11] = (byte)arm.BulletPp;
            b[8] = (byte)extra.Glow;
            b[7] = (byte)Suv.NumberOf(c);      // the SUV weapon: with a full gauge the game lets the player call it (LobbySuv.cs, added 2026-12-27)
            return b;
        }

        /// <summary>
        /// What the games are told about a unit beside its name (823E1FEC: the row behind the first word; 82212030 swaps the two stats of type 8 back). They show its numbers from it, and by it the game itself
        /// refuses a unit of a higher rank than the shield, or a SUV unit on anyone but a Cast (823E24E0). Null: nothing, as before.
        /// </summary>
        public static byte[] Detail(uint code)
        {
            Row[] rows;
            if (Counting == 0 || !Zones.LineUnits.TryGetValue(code, out rows)) return null;
            string row = rows[Counting == 2 ? 1 : 0].Bytes;
            var b = new byte[BagFile.DetailBytes];
            for (int i = 0; i < row.Length / 2; i++) b[RowInDetail + i] = Convert.ToByte(row.Substring(i * 2, 2), 16);
            for (int at = RowInDetail + 4; at < RowInDetail + 8; at += 2) { var high = b[at]; b[at] = b[at + 1]; b[at + 1] = high; }
            return b;
        }
        /// <summary>The two fields of the item itself that come from its row (823E0E88): its rank, and 1 for a SUV unit.</summary>
        public static void Fields(uint code, byte[] tail)
        {
            var b = Detail(code);
            if (b == null) return;
            tail[ItemRankAt] = b[RowInDetail + 1];
            if ((code >> 16 & 0xFF) == Extra && b[RowInDetail + SuvAt] != 0) tail[ItemSuvAt] = 1;
        }
        const int RowInDetail = 4, SuvAt = 0xA, ItemRankAt = 6, ItemSuvAt = 8;

        /// <summary>What a unit does, in a plain sentence, for the inventory lists of the server's own pages.</summary>
        public static string Words(uint code)
        {
            Row[] rows;
            if (Counting == 0 || !Zones.LineUnits.TryGetValue(code, out rows)) return "";
            var r = rows[Counting == 2 ? 1 : 0];
            var said = new List<string>();
            Action<int, string> stat = (v, name) => { if (v != 0) said.Add((v > 0 ? "+" : "") + v + " " + name); };
            stat(r.Atp, "ATP"); stat(r.Ata, "ATA"); stat(r.Tp, "TP"); stat(r.Dfp, "DFP"); stat(r.Evp, "EVP"); stat(r.Mst, "MST"); stat(r.Sta, "STA"); stat(r.Luck, "LUCK");
            stat(r.Element, "% of the shield's element"); stat(r.PpBack, "PP every 5 seconds");
            if (r.HpStep > 0) said.Add("restores " + (Heal(r.HpStep)?.Amount ?? 0) + "% of the full HP every " + HealEvery(r.HpStep) + " seconds");
            Action<int, string> area = (v, name) => { if (v != Ten) said.Add(name + " x " + v / 10 + "." + v % 10); };
            area(r.TechArea, "technic area"); area(r.BlowReach, "reach"); area(r.ShotRange, "range");
            Action<int, string> pp = (v, name) => { if (v > 0 && v < Zones.UnitPp.Length) said.Add(name + " PP x " + Zones.UnitPp[v].ToString(System.Globalization.CultureInfo.InvariantCulture)); };
            pp(r.TechPp, "technic"); pp(r.SkillPp, "skill"); pp(r.BulletPp, "bullet");
            if (r.TechSpeed != 0) said.Add(r.TechSpeed > 4 ? "technics charge faster" : "technics charge slower");
            if (r.ShotSpeed != 0) said.Add(r.ShotSpeed > 4 ? "shots charge faster" : "shots charge slower");
            return said.Count == 0 ? "" : "In a line shield: " + string.Join(", ", said) + ".";
        }

        /// <summary>What an attack takes with the units on (823DA698, 823DA768, 823DA838: a skill, a bullet that is set, a technic; a plain shot stays), by the table the game itself uses online (82017DF4).</summary>
        public static int PpCost(Character c, BagItem weapon, int cost)
        {
            var sum = Of(c);
            if (!sum.Any || cost <= 0) return cost;
            int kind = BagFile.ShotKind((uint)weapon.Code);
            var row = kind == TechnicWeapon ? sum.In[Head] : sum.In[Arm];
            if (row == null) return cost;
            int at = kind == TechnicWeapon ? row.TechPp : kind == Melee ? row.SkillPp : BagFile.BulletOn(c, weapon) ? row.BulletPp : 0;
            return at < Zones.UnitPp.Length ? (int)(cost * (double)Zones.UnitPp[at]) & 0xFFFF : cost;
        }
        const int Melee = 0, TechnicWeapon = 3;

        /// <summary>A step of slow recovery: every so many seconds, how much of the full health (823A7D88: the ailment table's "recovery").</summary>
        public static int HealEvery(int step) => Heal(step)?.Every ?? 0;
        public static int HealAmount(int step, int full) { var r = Heal(step); return r == null ? 0 : Math.Max(1, r.Mode == 0 ? r.Amount : (ushort)(long)(float)((float)((float)r.Amount * (float)full) * 0.01f)); }
        static Ailments.Row Heal(int step) { var rows = Zones.AilmentTable.Rows[Recovery]; return step < 1 || step > rows.Length ? null : rows[step - 1]; }
        const int Recovery = 12;
    }
}
