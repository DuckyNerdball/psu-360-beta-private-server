using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Data;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Servers
{
    /// <summary>
    /// A player's health goes from block to block (added 2026-12-27, the user: 'Yes, like Sega'; damage_rules own_health, 0: full in every block and no ailment goes along, as before). Sega's server keeps one record a character for the whole
    /// mission, health, ailments and all (823D7260 only hands it to the next zone), and fills it, ailments gone, on coming into a city, a lobby or a room and into the few zones whose row says so (823E42F0; story_partners.json fills_health).
    /// PP and the SUV gauge went along before. A game makes its characters anew in every block, with full health (8222EC08), so it is told what is true: once it says that it has loaded, again a little after the block starts, and whenever its player
    /// acts though they lie here. Lying down and getting up follow from that alone (82243EB0), and so do the question whether to go back to the lobby and a Scape Doll. Clocks of ailments stand still while a block loads.
    /// Our own: whom a story moves on while they lie gets up where a scene or a play begins, as its routines wait until the player can take a pose, for ever if need be.
    /// </summary>
    public sealed partial class Lobby
    {
        const int TellAgainMs = 1000;

        bool OwnHealth => combat.Rule("own_health") != 0;

        /// <summary>Someone goes: what they had is kept for the next block of this mission. Called with the gate held.</summary>
        void HealthGoes(Session s)
        {
            Fighter f;
            var had = s.Health;      // not yet taken up here, if they go on before the block is there
            s.Health = null;
            if (!fighters.TryGetValue(s.Lid, out f) || f.Player != s) return;
            var ail = f.Ail != null && f.Ail.Word != 0 ? f.Ail : had?.Ail;
            s.WasAiling |= ail != null;
            f.Ail = null;
            if (map.Kind == ZoneFiles.MissionKind) s.Health = new Session.OwnHealth { Instance = s.Instance, Hp = f.Hp, Ail = ail, At = ail != null && ail == had?.Ail ? had.At : ailTime.ElapsedMilliseconds };
        }

        /// <summary>Someone comes: with what they left the last block of this mission with, else full.</summary>
        void HealthComes(Session s)
        {
            bool staged = map.Kind == ZoneFiles.MissionKind && s.Health != null && s.Health.Hp <= 0 && (ScenesFor(s).Count > 0 || StoryScripts.PlaysAt(map, new List<StoryScripts.Scene>()).Count > 0);
            lock (gate)
            {
                int full = BagFile.NumbersOf(s.Character).Hp, hp = full;
                var had = s.Health;
                if (had != null && (map.Kind != ZoneFiles.MissionKind || had.Instance != s.Instance || Generated.StoryPartners.FillsHealth.Contains(map.Id) || staged)) had = s.Health = null;
                if (had != null) hp = Math.Min(full, had.Hp);
                fighters[s.Lid] = new Fighter { Hp = hp, MaxHp = full, Player = s };
                if (hp < full || had?.Ail != null) Log.Info(s.Character.Name + " comes into " + map.Name + " with " + hp + " of " + full + " HP" + (hp == 0 ? ", lying down" : "") + (had?.Ail != null ? ", ailments " + had.Ail.Word.ToString("X") : ""));
                else if (staged) Log.Info(s.Character.Name + " lay and gets up: a scene of the story begins in " + map.Name);
            }
        }

        /// <summary>The block is there for them: their ailments run on, and every game here hears how they are; the first time theirs hears how the others are.</summary>
        public void HealthArrives(Session s)
        {
            if (!OwnHealth || map.Kind != ZoneFiles.MissionKind) return;
            lock (gate)
            {
                Fighter f;
                var had = s.Health;
                s.Health = null;
                if (had?.Ail != null && fighters.TryGetValue(s.Lid, out f) && f.Player == s && f.Hp > 0 && f.Ail == null)
                {
                    had.Ail.Later(ailTime.ElapsedMilliseconds - had.At);
                    f.Ail = had.Ail;
                    if (ailClock == null) ailClock = new System.Threading.Timer(_ => AilStep(), null, AilClockMs, AilClockMs);
                }
            }
            TellHealth(s, true);
        }

        /// <summary>How they are, to everyone here; read and sent as one, so that no older number follows a newer one.</summary>
        void TellHealth(Session s, bool others = false)
        {
            lock (hitsOut)
            {
                var tell = new List<Tuple<Session, uint, uint, uint>>();
                List<Session> all;
                lock (gate)
                {
                    if (!players.Contains(s)) return;
                    all = players.ToList();
                    foreach (var who in others ? all : new List<Session> { s })
                    {
                        var f = FighterFor(who.Lid);
                        if (f != null && f.Player == who) tell.Add(Tuple.Create(who, f.Hp <= 0 ? LiesDown : 0, f.Ail?.Word ?? 0, (uint)f.Hp));
                    }
                }
                foreach (var t in tell)
                    foreach (var o in t.Item1 == s ? all : new List<Session> { s }) o.Conn.Send(StatusSet.Build(o.Lid, o.Gid, t.Item1.Lid, t.Item2, t.Item3, t.Item4));
            }
        }

        /// <summary>Their game says they strike, but they lie here: it hears it again, once a second at most.</summary>
        void LiesHere(Session s)
        {
            if (!OwnHealth || map.Kind != ZoneFiles.MissionKind) return;
            lock (gate)
            {
                Fighter f;
                if (!fighters.TryGetValue(s.Lid, out f) || f.Player != s || f.Hp > 0 || (DateTime.UtcNow - s.ToldHealthAt).TotalMilliseconds < TellAgainMs) return;
                s.ToldHealthAt = DateTime.UtcNow;
            }
            TellHealth(s);
        }

        /// <summary>Their game says they lie, but they have health here: it hears that instead of the question whether to go back to the lobby. False: they do lie.</summary>
        public bool StandsHere(Session s)
        {
            if (!OwnHealth) return false;
            lock (gate)
            {
                Fighter f;
                if (!fighters.TryGetValue(s.Lid, out f) || f.Player != s || f.Hp <= 0) return false;
            }
            TellHealth(s);
            Log.Info(s.Character.Name + "'s game has them on the ground, but they are up here: told so");
            return true;
        }
    }
}
