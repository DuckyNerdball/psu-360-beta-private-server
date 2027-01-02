using System.Diagnostics;
using System.Linq;
using PsuServer.Data;
using PsuServer.Net;

namespace PsuServer.Servers
{
    /// <summary>AOTI's timed hits (added 2026-12-29): when each player's blows start, and which of their hits are believed to be timed (Data/TimedHits.cs has the rules).</summary>
    public sealed partial class Lobby
    {
        static readonly Stopwatch timing = Stopwatch.StartNew();

        /// <summary>The player's own blow, art or shot starts (0102): with the left hand's weapon while that one is out, as in BagFile.PpSpender.</summary>
        static void TimedBlow(Session s, int kind, int step)
        {
            if (!Generated.TimedHitRows.On || kind != SwingKind && kind != ArtKind) return;
            var worn = s.Character.Items.Now.Where(i => i.Equipped != 0 && i.Type == BagFile.WeaponType).ToList();
            var right = worn.FirstOrDefault(i => BagFile.Hand((uint)i.Code) != LeftHandOnly);
            var left = worn.FirstOrDefault(i => BagFile.Hand((uint)i.Code) == LeftHandOnly);
            var used = left != null && s.GunDrawn && (right == null || BagFile.Hand((uint)right.Code) != BothHandsWeapon) ? left : right;
            if (used == null) return;
            s.Timing.Blow(timing.Elapsed.TotalSeconds, (int)((uint)used.Code >> 16 & 0xFF), Storage.Looks(s.Character).Sex == 1, kind, step, BagFile.ArtOn(s.Character, used)?.Kind ?? -1);
        }

        const int BothHandsWeapon = 0, LeftHandOnly = 2;

        static Combat.Stats TimedStats(Combat.Stats stats, bool timed) { stats.Timed = timed; return stats; }      // StatsOf makes new ones each time

        /// <summary>Whether this hit is one of a timed blow: the player's own, with a weapon.</summary>
        static bool TimedHit(Session s, Fighter a, uint from, uint word) => a.Player == s && from == s.Lid && s.Timing.Believe(word);
    }
}
