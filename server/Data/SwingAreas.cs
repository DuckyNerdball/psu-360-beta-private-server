using System;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// Where a computer partner's or mag's attack lands and on how many (added 2026-12-27). In Sega's game a swing strikes every body in the weapon's area, nearest first, up to a number of them (82249380, 82249150, 82234FC0); online the game
    /// makes that area for its own player only (8222C830), so the server has to know it. All of it is in rows the game itself gets:
    /// a blade's in its equip row (821DEF38): +4 reach in tenths, +6 how far before (or behind) the one who strikes the middle lies in hundredths, +8 the angle to each side, +A up and down (65536 a turn), +C how many;
    /// an art has angles of its own for each part (its row's +C, four bytes a part) and numbers (+7, one a part), the reach is the weapon's (821E2278); a bullet has count, reach and angles (+5, +12, +14, +16; 821E3DD0);
    /// a technic has how many (+1A, 821D7830), how far off it bursts (+1C), how wide (+20) and how far it flies (+22), its first bytes say which way it goes.
    /// The walls count for none of a blade's area, in Sega's game either.
    /// </summary>
    public sealed class SwingArea
    {
        public enum Way { Fan, Line, Burst, Around }

        const int Blade = 0, TechnicWeapon = 3, LevelsATier = 10, PartShift = 29, CountBits = 0x7F, Parts = 3, HalfTurn = 0x8000;
        const int ReachAt = 4, MiddleAt = 6, SideAt = 8, UpAt = 0xA, CountAt = 0xC;       // equip row
        const int ArtCountAt = 7, ArtPartsAt = 0xA, PairBytes = 4;      // skill row's head; its pairs are +C on
        const int BulletCountAt = 5, BulletReachAt = 6, BulletSideAt = 8, BulletUpAt = 0xA;     // the last three in its pairs
        const int WayAt = 1, ShapeAt = 9, TechCountAt = 0xE, WideAt = 0x14, FliesAt = 0x16;      // the first in the head, the others in its pairs
        const int ShapeCaster = 3, ShapeBurst = 2, WayFlies = 0x10, WayBurst = 0x40, WayStream = 0x50, WayRuns = 0x60;
        const float Tenth = .1f, Hundredth = .01f;

        public Way How;
        public float Reach, Middle;     // of a burst: how wide; of a line: how long
        public float Wide;      // of a line
        public int Side = HalfTurn, Up = HalfTurn, Count = 1;

        /// <summary>The area of this weapon's attack. word: the hit's weapon word, its top three bits the art's part; technic and level: what a rod or wand casts. null: nobody knows, one creature.</summary>
        public static SwingArea Of(BagItem weapon, uint word, Zones.PhotonArt technic, int level)
        {
            if (weapon == null) return null;
            int kind = BagFile.ShotKind((uint)weapon.Code);
            if (technic != null) return OfTechnic(technic, level);
            if (kind == TechnicWeapon) return null;
            var equip = BagFile.EquipData((uint)weapon.Code);
            if (equip == null || equip.Length <= CountAt || BitConverter.ToInt16(equip, ReachAt) <= 0) return null;
            var area = new SwingArea
            {
                Reach = BitConverter.ToInt16(equip, ReachAt) * Tenth, Middle = BitConverter.ToInt16(equip, MiddleAt) * Hundredth,
                Side = BitConverter.ToUInt16(equip, SideAt), Up = BitConverter.ToUInt16(equip, UpAt), Count = equip[CountAt] & CountBits
            };
            var art = weapon.KitArt == null ? null : BagFile.ArtOf(weapon.KitArt.Code);
            if (art == null) return area;
            if (kind != Blade)
            {
                var bullet = BulletRows.Tiers(art);
                var row = bullet[Math.Min((weapon.KitArt.Level - 1) / LevelsATier, bullet.Length - 1)];
                area.Count = TechnicHits.Byte(row.Head, BulletCountAt);
                area.Reach = Word(row.Pairs, BulletReachAt) * Tenth; area.Side = Word(row.Pairs, BulletSideAt); area.Up = Word(row.Pairs, BulletUpAt);
                return area;
            }
            int part = (int)(word >> PartShift) - 1;
            var tier = art.Tiers[Math.Min((weapon.KitArt.Level - 1) / LevelsATier, art.Tiers.Length - 1)];
            if (part < 0 || part >= Math.Min(Parts, (int)TechnicHits.Byte(tier.Head, ArtPartsAt))) return area;     // a plain blow
            area.Count = TechnicHits.Byte(tier.Head, ArtCountAt + part);
            area.Side = Word(tier.Pairs, part * PairBytes); area.Up = Word(tier.Pairs, part * PairBytes + 2);
            return area;
        }

        static SwingArea OfTechnic(Zones.PhotonArt technic, int level)
        {
            var row = technic.Tiers[Math.Min((Math.Max(1, level) - 1) / LevelsATier, technic.Tiers.Length - 1)];
            int way = TechnicHits.Byte(row.Head, WayAt) & 0xF0, shape = TechnicHits.Byte(row.Pairs, ShapeAt);
            var area = new SwingArea { Count = TechnicHits.Byte(row.Pairs, TechCountAt), Reach = Word(row.Pairs, WideAt) * Tenth };
            if (way == WayFlies || way == WayStream || way == WayRuns) { area.How = Way.Line; area.Wide = area.Reach; area.Reach = Word(row.Pairs, FliesAt) * Tenth; }
            else area.How = shape == ShapeBurst && way == WayBurst ? Way.Burst : Way.Around;
            return area;
        }

        /// <summary>Two bytes of a row, which stand as the bag carries them: the low one first.</summary>
        static int Word(string hex, int at) { return TechnicHits.Byte(hex, at) | TechnicHits.Byte(hex, at + 1) << 8; }

        /// <summary>
        /// Is (x, y, z) in the area of one who stands at fx, fy, fz and looks to face (65536 a turn, 0 along z)? How far it is, or -1. A burst's place is its target's, given as from.
        /// </summary>
        public float Within(float fx, float fy, float fz, int face, float x, float y, float z)
        {
            double turn = face * Math.PI / HalfTurn, sx = Math.Sin(turn), sz = Math.Cos(turn);
            double cx = fx, cz = fz;
            if (How == Way.Fan) { cx += sx * Middle; cz += sz * Middle; }
            double dx = x - cx, dz = z - cz, far = Math.Sqrt(dx * dx + dz * dz), dy = Math.Abs(y - fy);
            if (How == Way.Line)
            {
                double along = dx * sx + dz * sz, off = Math.Abs(dx * sz - dz * sx);
                return along < 0 || along > Reach || off > Wide || dy > Math.Max(Wide, Level) ? -1 : (float)along;
            }
            if (far > Reach) return -1;
            if (How != Way.Fan) return dy > Reach ? -1 : (float)far;
            double side = Math.Abs(Math.Atan2(dx * sz - dz * sx, dx * sx + dz * sz)) * HalfTurn / Math.PI;
            if (side > Side) return -1;
            return dy > Level && Math.Atan2(dy, far) * HalfTurn / Math.PI > Up ? -1 : (float)far;
        }

        const double Level = 10;        // places are told at the feet or at the chest: this much up or down says nothing
    }
}
