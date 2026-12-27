using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Data;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Servers
{
    /// <summary>
    /// A learned photon art goes back into its disc, as in AOTI (added 2026-12-27; tools/art_to_disc.py is the game's side). The game sends 0105 action 12h with the art's place in its list and its code. AOTI's disc begins at level 1
    /// again; ours keeps the level it had (BagItem.ArtLevel), so nothing learned is lost by selling, lending or storing it; what was gained toward the next level is. A linked art stays, as in AOTI. The game's list and bag come
    /// anew with the same spot (BagAfterGrind's way), which a mission has not: there it is refused.
    /// </summary>
    public sealed partial class Lobby
    {
        const byte ActReturnArt = 0x12;
        const int ArtCodeAt = 0x38;
        const double ArtReloadSeconds = 0.8;

        void ReturnArt(Session s, byte[] p)
        {
            var known = BagFile.Known(s.Character);
            int place = ItemAction.Arg(p);
            uint code = R.U32Be(p, ArtCodeAt);
            var mine = place < known.Count ? known[place] : null;
            var art = mine == null ? null : BagFile.ArtOf(mine.Code);
            if (s.ArtsMoved || art == null || ((uint)mine.Code & ~0xFFu) != (code & ~0xFFu)) { Log.Info(s.Character.Name + " returns art " + place + " (" + code.ToString("x8") + "), which is not there; nothing done"); return; }
            if (map.Kind == ZoneFiles.MissionKind) { Say(s, "Photon arts go back into their discs outside of missions."); return; }
            if (BagFile.IsLinked(s.Character, art)) { Say(s, mine.Name + " is linked to a weapon."); return; }
            if (!BagFile.Fits(s.Character, art.Disk, 1)) { Say(s, "No room in your bag for the disc of " + mine.Name + "."); return; }
            BagItem disc;
            if (!BagFile.Add(s.Character, (uint)BagFile.NewId(s.Character), art.Disk, mine.Name, 1, out disc)) return;
            disc.ArtLevel = mine.Level > 1 ? mine.Level : 0;
            s.Character.Arts.Remove(mine);
            storage.Save(s.Account);
            Log.Info(s.Character.Name + " put " + mine.Name + " (level " + mine.Level + ") back into its disc");
            Melty.Pass("art-to-disc");
            Say(s, mine.Name + " is a disc again" + (mine.Level > 1 ? ", level " + mine.Level + "." : "."));
            if (s.BagHeld && ReloadLater != null) { s.ArtsMoved = true; s.BagStale = true; s.BagDueAt = null; ReloadLater(s, ArtReloadSeconds); }      // until then the game's places are the old ones: ItemAction links and learns nothing
            else if (!BagSoon(s)) SendBag(s);
        }
    }
}
