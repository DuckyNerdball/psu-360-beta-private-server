using System;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// The guns' shots as Sega has them (added 2026-12-27: "always sega way"; 823A83A8, 823E05A0). The rows are AOTI's (sheets/aoti_bullets.json): attack, accuracy, PP, how many one shot can hit, reach. And three things of a row the sum
    /// did not know: the shot's element is its bullet's own with the percent it has at that level, never the gun's, and a plain shot has none; a row may leave the creature's defence out (AOTI's bows); a row may never miss.
    /// damage_rules bullets_count: 1 so, 2 the same sum with the beta's rows, 0 as before.
    /// </summary>
    public static class BulletRows
    {
        public static int Rule = 1;      // damage_rules bullets_count (Lobby sets it)

        const int FlagsAt = 3, ElementAt = 6, PercentAt = 7, GrowthAt = 8, LevelsATier = 10, HeadBytes = 12, MostPercent = 127, RowHeadAt = 4;
        const byte Sure = 2, NoDefence = 8;

        /// <summary>The rows in force for an art: AOTI's for a bullet of both games, else its own.</summary>
        public static Zones.ArtTier[] Tiers(Zones.PhotonArt art)
        {
            Zones.ArtTier[] rows;
            return Rule == 1 && art.Bullet && AotiBulletRows.Tiers.TryGetValue(art.Code, out rows) ? rows : art.Tiers;
        }

        /// <summary>A gun's plain shot as it is in force.</summary>
        public static Zones.Bullet Plain(Zones.Bullet shot)
        {
            Zones.Bullet row;
            return Rule == 1 && shot != null && AotiBulletRows.Plain.TryGetValue(shot.Family, out row) ? row : shot;
        }

        /// <summary>What a shot's own row says of its hit. bullet: null for a plain shot; plain: that one's row (its head from the fifth byte).</summary>
        public static void Mark(Combat.Stats hit, Zones.PhotonArt bullet, int level, Zones.Bullet plain)
        {
            if (Rule == 0) return;
            var head = new byte[HeadBytes];
            if (bullet != null)
            {
                var tiers = Tiers(bullet);
                head = BagFile.Hex(tiers[Math.Min((level - 1) / LevelsATier, tiers.Length - 1)].Head, HeadBytes);
            }
            else if (plain != null) head = BagFile.Hex(plain.Row.Substring(RowHeadAt * 2, HeadBytes * 2), HeadBytes);
            int element;
            bool known = Zones.ElementBytes.TryGetValue(head[ElementAt], out element);      // 0 and the beta's 7: none
            hit.Element = known ? element : 0;
            hit.ElementPercent = known ? Math.Max(0, Math.Min(MostPercent, head[PercentAt] + (sbyte)head[GrowthAt] * ((level - 1) % LevelsATier))) : 0;
            hit.NoDefence = (head[FlagsAt] & NoDefence) != 0;
            hit.Sure = (head[FlagsAt] & Sure) != 0;
        }
    }
}
