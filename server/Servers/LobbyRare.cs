using PsuServer.Data;
using PsuServer.Generated;

namespace PsuServer.Servers
{
    /// <summary>A rare mission is told to each player once, in the first of its blocks they stand in (added 2026-12-29; RareMissions.cs): the block's file they get carries the routine, and a moment after their game has loaded it the server turns the flag on that runs it, for them alone, as with a race's news.</summary>
    public sealed partial class Lobby
    {
        const int RareAfterMs = 2000;      // the picture has come up by then

        /// <summary>What this block has to announce to them, or null. Asked as its file is made for them.</summary>
        RareMissions.Rule RareNews(Session s)
        {
            if (map.Kind != ZoneFiles.MissionKind || s.RareTold == s.Instance) return null;
            var rule = RareMissions.Of(s.Instance);
            if (rule == null || rule.Words.Length == 0 && rule.Sound == RareMissions.NoSound) return null;
            s.RareDue = this;
            return rule;
        }

        /// <summary>Their game has loaded the place.</summary>
        public void RareArrives(Session s)
        {
            if (s.RareDue != this) return;
            s.RareDue = null;
            uint area = s.AreaNb;
            Guarded.After(RareAfterMs, "a rare mission's words", () =>
            {
                if (s.Lobby != this || s.AreaNb != area) return;      // gone on already: the next block tells them
                s.RareTold = s.Instance;
                s.Conn.Send(ObjectStateBReply.Build(s.Lid, s.Gid, RareMissions.Flag, FlagOff));
                s.Conn.Send(ObjectStateBReply.Build(s.Lid, s.Gid, RareMissions.Flag, FlagOn));
                Log.Info("rare missions: told " + s.Character?.Name);
            });
        }
    }
}
