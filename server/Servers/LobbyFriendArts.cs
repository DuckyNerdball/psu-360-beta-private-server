using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Data;
using PsuServer.Generated;

namespace PsuServer.Servers
{
    /// <summary>
    /// What a player's skill arts, bullets and technics look like in the other players' games (added 2026-12-27; damage_rules friend_arts, 0: as before). A game finds another character's art only in its table of them (S2C 0A01; the row:
    /// ArtData). Without a row it skips the first part's movement (82231368 asks 821E2AF8) and shows a plain shot for a bullet. It takes the art's link onto the weapon in two ways: as the weapon is put on, from the row already there
    /// (821D9398), and by a 0105 of action 3 for one already in the hand (822372B0). So a row goes before the equip, or before that 0105. Until now only technics went, after the equip and without the 0105.
    /// When: someone arrives (both ways), a weapon is put on, an art linked to one in the hand, an art goes up a level. Never for a swing.
    /// Who, when the table is full (TechnicRoom; 5 characters, a party of 6 less the player, mags and partners have seats in it): the player's own mag and partners, whose arts their game plays; then the players here, the party first; then the
    /// others' mags. A row is free again only when that game loads a place; whoever has none is shown as before.
    /// </summary>
    public sealed partial class Lobby
    {
        bool FriendArts => combat.Rule("friend_arts") != 0;

        /// <summary>The rows of what a player has in their hands to one other game. linked: that game already shows the weapons, so the 0105 follows. only: this weapon.</summary>
        void ShowArts(Session owner, Session receiver, bool linked, BagItem only = null)
        {
            var c = owner.Character;
            if (c == null || receiver?.Conn == null || owner == receiver || owner.Loan?.InHand == true) return;
            foreach (var weapon in BagNow(c).Where(i => i.Equipped != 0 && i.Type == BagFile.WeaponType && (only == null || i == only)))      // BagNow: it may be another player's bag, whose own thread changes it (2026-12-27)
            {
                var buttons = new List<int>();
                if (BagFile.ShotKind((uint)weapon.Code) == MagTechKind)
                {
                    var links = ToldTechnics(receiver, BagFile.TechnicLinks(c, weapon));
                    buttons.AddRange(Enumerable.Range(0, MagTechButtons).Where(b => MagTechnicNumbered(links[b * 2]) != null));
                    if (buttons.Count > 0) SendTechnics(owner, receiver, weapon);
                }
                else
                {
                    var p = ArtData(receiver, owner.Gid, c, weapon);
                    if (p == null || !TechnicRoom(receiver, owner.Gid, TechnicOwner.Player)) continue;
                    receiver.Conn.Send(p);
                    buttons.Add(0);
                    Melty.Pass("friend-art");
                }
                if (linked)
                    foreach (int b in buttons)
                        receiver.Conn.Send(ItemActionReply.Build(receiver.Lid, receiver.Gid, owner.Gid, owner.Lid, (byte)c.Items.IndexOf(weapon), ActSetTechnic, 0, (byte)b, (uint)weapon.Id, new byte[BagFile.EquipBytes]));
            }
        }

        /// <summary>A rod's or wand's links without the technics a game may not have (AddedArts, ContentShare.Has).</summary>
        static byte[] ToldTechnics(Session to, byte[] links)
        {
            if (ContentShare.Has(to.Conn)) return links;
            var told = (byte[])links.Clone();
            for (int b = 0; b < MagTechButtons; b++)
                if (MagTechnicNumbered(told[b * 2]) is Zones.PhotonArt t && AddedArts.Codes.Contains(t.Code)) told[b * 2] = told[b * 2 + 1] = 0;
            return told;
        }

        /// <summary>An art went up a level: the others' games hold its row at the old one. art null: whatever is in the hand.</summary>
        void ArtsLeveled(Session s, Zones.PhotonArt art)
        {
            var c = s.Character;
            if (c == null) return;
            List<Session> others;
            lock (gate)
            {
                if (!players.Contains(s)) return;
                others = players.Where(o => o != s).ToList();
            }
            foreach (var weapon in c.Items.Where(i => i.Equipped != 0 && i.Type == BagFile.WeaponType).ToList())
                if (art == null || (BagFile.ShotKind((uint)weapon.Code) == MagTechKind ? weapon.Technics.Any(t => BagFile.TechnicOf(c, t) == art) : BagFile.ArtOn(c, weapon) == art))
                    foreach (var o in others) ShowArts(s, o, false, weapon);
        }

        /// <summary>Whether a player has something in the hand that needs a row.</summary>
        static bool NeedsRow(Character c) => c != null && BagNow(c).Any(i => i.Equipped != 0 && i.Type == BagFile.WeaponType && (BagFile.ShotKind((uint)i.Code) == MagTechKind ? BagFile.TechnicLinks(c, i).Where((x, k) => k % 2 == 0).Any(x => x != 0) : BagFile.ArtOn(c, i) != null));
    }
}
