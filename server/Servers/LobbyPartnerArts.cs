using System;
using PsuServer.Data;
using PsuServer.Generated;

namespace PsuServer.Servers
{
    /// <summary>What a game needs before another character can use the art on a blade or gun (added 2026-12-27; PartnerArts).</summary>
    public sealed partial class Lobby
    {
        /// <summary>
        /// The art on a blade or gun, a partner's or another player's, for the game's table of other characters' arts (S2C 0A01, 82213198 -> 821D8148), as their technics go (MagTechnics): one row under the weapon's id, in place 0 for a blade (821E23D8), 2 for a gun (821E32B0). 821E2AF8 lets a blade take an
        /// art's step only with its link (the bag row's +1C, which BagFile.Tail writes) and this row. The table has four places a character, so the row goes again at each change of weapon. Null: no art on it.
        /// </summary>
        static byte[] ArtData(Session to, uint id, Character c, BagItem weapon)
        {
            const int KindAt = 0x39; const byte Skill = 4, Bullet = 5, GunPlace = 2;      // 823D9638: 4 a skill, 5 a bullet, 6 a technic
            var art = weapon == null ? null : BagFile.ArtOn(c, weapon);
            if (art == null || AddedArts.Codes.Contains(art.Code) && !ContentShare.Has(to.Conn)) return null;      // a game that may not have the art's files is told nothing of it (added 2026-12-27)
            int level = BagFile.ArtLevel(c, weapon);
            var links = new byte[MagLinkBytes];
            links[0] = (byte)art.Family; links[1] = (byte)art.Kind; links[2] = (byte)(level - 1);
            var data = new byte[MagTechButtons * MagTechData];
            Buffer.BlockCopy(BagFile.ArtRow(art, level), MagRowDataAt, data, 0, MagTechData);
            var p = RemoteTechnics.Build(to.Lid, id, to.Gid, links, (uint)weapon.Id, 1, new byte[] { art.Bullet ? GunPlace : (byte)0, 0, 0, 0 }, data);
            p[KindAt] = art.Bullet ? Bullet : Skill;
            return p;
        }

        /// <summary>The rows for the weapon now in a partner's hand: a rod's or wand's technics, or a blade's or gun's art.</summary>
        static void SendPartnerArt(Session to, uint id, Character partner, BagItem weapon, byte[] links, TechnicOwner who)
        {
            var p = weapon == null ? null : BagFile.ShotKind((uint)weapon.Code) == MagTechKind ? MagTechnics(to, id, partner, links) : ArtData(to, id, partner, weapon);
            if (p == null || !TechnicRoom(to, id, who)) return;
            to.Conn.Send(p);
            if (weapon.KitArt != null) Melty.Pass("partner-art");
        }
    }
}
