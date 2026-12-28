using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Data;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Servers
{
    /// <summary>
    /// The beasts' nanoblast (added 2026-12-27; Nanoblast). Called with the same ask as a SUV weapon (C2S 0110 kind 1; LobbySuv.cs). Granted: S2C 0112 to everybody (how long, and the reach of the two attacks), the player's numbers with an
    /// empty gauge, then their action 11h, in which the game changes them (823D6B18). It is over after the type's seconds with action 12h (823D7028); when a scene begins (kind 6), they fall (kind 7) or leave, with 0111 kind 2: the game
    /// changes back whoever is changed and does nothing to anybody else (8223BA68), so it is safe to send once too often. That is also how nobody can stay a beast: it is sent again when they come into the next place, and whenever a hit
    /// of a changed beast comes from someone who, here, is none.
    /// </summary>
    public sealed partial class Lobby
    {
        const byte ChangeAction = 0x11, ChangeBackAction = 0x12, ChangeOver = 2;
        const int BeastRemindMs = 2000, BeastStrayMinutes = 10;

        /// <summary>The game asks to change (kind 1). owner: whose partner who is, or null.</summary>
        void NanoAsked(Session s, Session owner)
        {
            var game = owner ?? s;
            int type = Nanoblast.TypeOf(s.Character);
            string why;
            List<Session> all = null;
            bool cleared = false;
            var mark = new object();
            lock (gate)
            {
                Fighter f;
                fighters.TryGetValue(s.Lid, out f);
                why = Nanoblast.Rule == 0 ? "switched off" : map.Kind != ZoneFiles.MissionKind ? "not in a mission" : !Nanoblast.Fills(s.Character, owner != null) ? "below level " + Nanoblast.FirstLevel : s.Character.Gauge < Suv.Full ? "the gauge holds " + s.Character.Gauge
                    : s.Beast != 0 ? "already changed" : f != null && f.Hp <= 0 ? "down" : null;
                if (why == null)
                {
                    s.Character.Gauge = 0;
                    if (owner != null) lock (owner.PartnerGauge) owner.PartnerGauge.Remove((int)s.Gid);
                    s.Beast = type;
                    s.BeastMark = mark;
                    s.BeastUntil = DateTime.UtcNow.AddSeconds(Nanoblast.Seconds(type));
                    cleared = f?.Ail != null && f.Ail.Take(uint.MaxValue) != 0;      // well before it begins, and nothing takes while it lasts (ImmuneOf)
                    all = owner == null ? players.ToList() : SuvAudience(owner, s);
                }
            }
            if (why != null)
            {
                game.Conn.Send(PlayerDownAnswer.Build(game.Gid, s.Gid, s.Lid, SuvRefused, 0));
                Log.Info(s.Character.Name + " asked for a nanoblast: refused, " + why);
                return;
            }
            foreach (var o in all) o.Conn.Send(NanoStart(o, SuvIdIn(o, s, owner), s, type, Nanoblast.Seconds(type)));
            if (cleared) foreach (var o in all) { Fighter f = FighterFor(s.Lid); if (f != null) o.Conn.Send(StatusSet.Build(o.Lid, o.Gid, s.Lid, 0, 0, (uint)f.Hp)); }
            SuvTell(game, s);
            foreach (var o in all) o.Conn.Send(ActionOf(o, SuvIdIn(o, s, owner), s.Lid, ChangeAction));
            Log.Info(s.Character.Name + " changes into a beast of type " + type + " for " + Nanoblast.Seconds(type) + " seconds");
            Melty.Pass("nanoblast");
            Guarded.After(Nanoblast.Seconds(type) * 1000, "the end of a nanoblast", () => { if (s.BeastMark == mark) NanoOver(s, owner, true, "its time is up"); });
        }

        /// <summary>S2C 0112 (823D49A0): whose, the seconds left, and what the game keeps with the beast.</summary>
        static byte[] NanoStart(Session to, uint who, Session s, int type, int seconds)
        {
            return Generated.NanoblastStart.Build(to.Gid, who, s.Lid, (byte)Math.Max(1, Math.Min(sbyte.MaxValue, seconds)), Nanoblast.Shape(type));
        }

        /// <summary>It is over. byAction: with the change back as an action of theirs (823D56C8, 12h), else with 0111 kind 2 (823D5790).</summary>
        void NanoOver(Session s, Session owner, bool byAction, string why)
        {
            List<Session> all;
            lock (gate)
            {
                if (s.Beast == 0) return;
                s.Beast = 0;
                s.BeastMark = null;
                if (!players.Contains(owner ?? s)) return;
                all = owner == null ? players.ToList() : SuvAudience(owner, s);
            }
            foreach (var o in all) o.Conn.Send(byAction ? ActionOf(o, SuvIdIn(o, s, owner), s.Lid, ChangeBackAction) : PlayerDownAnswer.Build(o.Gid, SuvIdIn(o, s, owner), s.Lid, ChangeOver, 0));
            Log.Info(s.Character.Name + " is no beast any more: " + why);
            Melty.Pass("nanoblast-over");
        }

        /// <summary>Someone who comes in while others are changed sees them so: the change is played for them (0112 and the action), as they came too late to see it. Called when the newcomer has been told about the others.</summary>
        void ShowBeasts(Session to)
        {
            List<(Session Who, int Type)> changed;
            lock (gate) changed = players.Where(p => p != to && p.Beast != 0).Select(p => (p, p.Beast)).ToList();      // no mag is a beast, and a story partner is in nobody else's game
            foreach (var (who, type) in changed)
            {
                to.Conn.Send(NanoStart(to, who.Gid, who, type, (int)(who.BeastUntil - DateTime.UtcNow).TotalSeconds));
                to.Conn.Send(ActionOf(to, who.Gid, who.Lid, ChangeAction));
            }
        }

        /// <summary>They leave as a beast: the server's side ends here; their game is told as soon as it does something in the next place, in case it kept the shape.</summary>
        void BeastLeaves(Session s)
        {
            if (s.Beast == 0) return;
            s.Beast = 0;
            s.BeastMark = null;
            s.BeastRemind = true;
        }

        /// <summary>The first thing they do in a new place after leaving one as a beast.</summary>
        void BeastArrived(Session s)
        {
            if (!s.BeastRemind) return;
            s.BeastRemind = false;
            s.Conn.Send(PlayerDownAnswer.Build(s.Gid, s.Gid, s.Lid, ChangeOver, 0));
        }

        /// <summary>A hit of a changed beast (it names 0 or 1, no weapon of anybody's) from a beast who is none here: their game missed the end, so it is told again. True: such a hit, and it does nothing.</summary>
        bool BeastStray(Session s, uint word, Fighter target)
        {
            if (Nanoblast.Rule == 0 || word > 1 || !Nanoblast.Is(s.Character) || target.Player != null || (DateTime.UtcNow - s.BeastUntil).TotalMinutes > BeastStrayMinutes) return false;
            if (s.Conn != null && (DateTime.UtcNow - s.BeastTold).TotalMilliseconds > BeastRemindMs)
            {
                s.BeastTold = DateTime.UtcNow;
                s.Conn.Send(PlayerDownAnswer.Build(s.Gid, s.Gid, s.Lid, ChangeOver, 0));
                Log.Info(s.Character.Name + " still strikes as a beast: told again that it is over");
            }
            return true;
        }
    }
}
