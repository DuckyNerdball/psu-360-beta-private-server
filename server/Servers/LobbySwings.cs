using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Data;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Servers
{
    /// <summary>
    /// Whom a computer partner's or mag's attack strikes (added 2026-12-27; SwingArea; damage_rules partner_swing_area, 0: one, the nearest, as before). Sega's game asks the bodies themselves; this server knows a creature's place only from the
    /// last hit on it or by it, and creatures walk: 8 units in one second, 13 in two, 25 in three (half of them, players' real fights of 2026-12-25). So the one they attack may have been seen a while ago, as before,
    /// but further ones count only if they were seen in the last two seconds: rather one too few than one too many. Boxes stand still. Traps are left out: the game names them only when something hits them.
    /// </summary>
    public sealed partial class Lobby
    {
        const int ActionFaceAt = 0x36, Turn = 0x10000;
        const double FreshSeconds = 2;
        const int Straight = 0x200, LooksAt = 0x1000;     // 3 and 22 degrees: they turn to the one they attack before they do

        readonly HashSet<Session> ownReports = new HashSet<Session>();

        /// <summary>
        /// The shots and technics of a partner fly as bodies of their own, and by its code (821D8040, 82171CC8) the first player's game reports what those strike, unlike a blade's blows. Not seen yet; if it does, the server makes no more of its
        /// own for them, or each would count twice. Called before Attack, for hits a game sent.
        /// </summary>
        public void NoteOwnReports(Session s, byte[] p)
        {
            if (combat.Rule("partner_swing_area") == 0) return;
            int count = Math.Min((int)Generated.AttackHit.Count(p), MaxHits);
            lock (gate)
                for (int i = 0; i < count && HitsAt + (i + 1) * HitSize <= p.Length; i++)
                {
                    uint from = R.U32(p, HitsAt + i * HitSize + 0xC), word = R.U32(p, HitsAt + i * HitSize + HitWeaponAt);
                    var who = magPartners.TryGetValue(s, out var mag) && mag.Lid == from ? mag : storyMates.TryGetValue(s, out var mates) ? mates.FirstOrDefault(m => m.Lid == from) : null;
                    var weapon = who == null || word == NoWeapon ? null : who.Character.Items.FirstOrDefault(w => w.Type == BagFile.WeaponType && (uint)w.Id == (word & NamedItem));
                    if (weapon != null && BagFile.ShotKind((uint)weapon.Code) != 0 && ownReports.Add(who)) Log.Info(who.Character.Name + "'s shots are reported by " + s.Character?.Name + "'s game: the server makes none of its own any more");
                }
        }
        const uint NamedItem = 0x1FFFFFFF;

        /// <summary>Does the game itself report this one's hits with what is in hand? Called with gate held.</summary>
        bool ReportsOwn(Session who, BagItem weapon) => ownReports.Contains(who) && weapon != null && BagFile.ShotKind((uint)weapon.Code) != 0;

        /// <summary>The creatures (and boxes) this attack (0102) strikes, the one it is for first, each with where it was; empty: none. Called with gate held.</summary>
        List<(uint Id, float X, float Y, float Z)> SwingTargets(Session who, BagItem weapon, uint word, Zones.PhotonArt technic, int level, byte[] p, float x, float y, float z, DateTime now)
        {
            var all = new List<(uint, float, float, float)>();
            float reach = MagReach(who);
            var area = combat.Rule("partner_swing_area") == 0 ? null : SwingArea.Of(weapon, word, technic, level);
            if (area == null) { uint one = EnemyNear(x, z, reach, now); if (one != 0) all.Add((one, x, y, z)); return all; }
            if (ReportsOwn(who, weapon)) return all;
            int face = R.U16(p, ActionFaceAt);
            List<(uint Id, float X, float Y, float Z)> Seen(double seconds) => enemiesSeen.Where(kv => (now - kv.Value.At).TotalSeconds <= seconds && fighters.TryGetValue(kv.Key, out var f) && f.Hp > 0 && f.Box == null)
                .Select(kv => (Id: kv.Key, kv.Value.X, kv.Value.Y, kv.Value.Z)).ToList();
            var near = Seen(FreshSeconds);
            // the one it is for: the nearest in a blade's or gun's area, else the one they look at, else the nearest as before
            var first = area.How == SwingArea.Way.Fan ? Nearest(area, near, x, y, z, face) : LookedAt(near, reach, x, y, z, face);
            if (first.Id == 0) first = LookedAt(near, reach, x, y, z, face);
            if (first.Id == 0) first = LookedAt(Seen(Generated.MagActs.PartySwingSeenSeconds), reach, x, y, z, face);
            if (first.Id == 0)
            {
                uint id = EnemyNear(x, z, reach, now);
                if (id == 0) return all;
                bool fresh = near.Any(n => n.Id == id);
                first = fresh ? near.First(n => n.Id == id) : (id, x, y, z);
                if (!fresh && area.How == SwingArea.Way.Burst) { all.Add(first); return all; }      // nobody knows where it bursts
            }
            all.Add(first);
            if (area.Count < 2) return all;
            bool burst = area.How == SwingArea.Way.Burst;
            float fx = burst ? first.X : x, fy = burst ? first.Y : y, fz = burst ? first.Z : z;
            if (area.How == SwingArea.Way.Line && (first.X != x || first.Z != z)) face = (int)(Math.Atan2(first.X - x, first.Z - z) * Turn / (2 * Math.PI)) & (Turn - 1);       // at the one it is for
            near.AddRange(fighters.Where(kv => kv.Value.Box != null && kv.Value.Hp > 0 && BoxShown(kv.Value.Box)).Select(kv => (kv.Key, kv.Value.Box.X, kv.Value.Box.Y, kv.Value.Box.Z)));
            all.AddRange(near.Where(n => n.Id != first.Id).Select(n => (n, Far: area.Within(fx, fy, fz, face, n.X, n.Y, n.Z))).Where(n => n.Far >= 0).OrderBy(n => n.Far).Take(area.Count - 1).Select(n => n.n));
            return all;
        }

        static (uint Id, float X, float Y, float Z) Nearest(SwingArea area, List<(uint Id, float X, float Y, float Z)> near, float x, float y, float z, int face) =>
            near.Select(n => (n, Far: area.Within(x, y, z, face, n.X, n.Y, n.Z))).Where(n => n.Far >= 0).OrderBy(n => n.Far).Select(n => n.n).FirstOrDefault();

        /// <summary>Before an attack a partner turns to whom they attack (often to the degree in the real fights of 2026-12-25): the one straightest ahead, of two as straight the nearer.</summary>
        static (uint Id, float X, float Y, float Z) LookedAt(List<(uint Id, float X, float Y, float Z)> near, float reach, float x, float y, float z, int face)
        {
            for (int side = Straight; side <= LooksAt; side *= 2)
            {
                var one = Nearest(new SwingArea { Reach = reach, Side = side }, near, x, y, z, face);
                if (one.Id != 0) return one;
            }
            return default((uint, float, float, float));
        }

        /// <summary>A box that stays hidden until a flag of the mission is up can't be struck before.</summary>
        bool BoxShown(Generated.Zones.Box box) => box.ShowFlag == NoShowFlag || flags.Contains(box.ShowFlag);
        const int NoShowFlag = 0xFFFF;

        /// <summary>One hit for each of them, one after the other, as the game reports a player's.</summary>
        void Strike(Session owner, Session who, uint word, List<(uint Id, float X, float Y, float Z)> struck)
        {
            foreach (var t in struck) Attack(owner, PartnerHit(who.Lid, t.Id, word, t.X, t.Y, t.Z));
            ShowBrokenBoxes();
        }
    }
}
