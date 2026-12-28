using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Data;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Servers
{
    /// <summary>
    /// Computer partners fall and get up again. A mag since 0.6.472 (damage_rules partner_gets_up), story partners and those invited by their cards since 2026-12-27 (damage_rules partners_fall): creatures' and traps' hits on them count by their
    /// own numbers and shield, as the first player's game reports them. In Sega's game one who falls lies there for 20 seconds, then their brain asks to get up (82313ED0: C2S 0110 kind 4, at once while a scene runs) and the server fills their
    /// health and takes the fall away (823D7D88, 823D6248); lying down and getting up again follow from the status alone (82243EB0). Sega's scripts wait for it before a scene (cw_Wait_Apc_Resurrection), so an ask must never go unanswered,
    /// and one who lies longer than that without an ask gets up anyway. Their health goes along from block to block (823D7260); it is full again in a new mission. A fall counts among the party's (823023B8).
    /// </summary>
    public sealed partial class Lobby
    {
        const uint LiesDown = 0x20000;
        const int PartnerClockMs = 1000, TellHealthSeconds = 6;
        public const double LiesLongest = 25;      // Sega's 20 seconds and some time for the way here

        readonly Dictionary<Session, DateTime> downSince = new Dictionary<Session, DateTime>(), cameHere = new Dictionary<Session, DateTime>();
        System.Threading.Timer partnerClock;
        readonly object statusOut = new object();      // what is told of a partner goes out in the order it became true: "up" is never followed by an older "down". Taken before gate, never inside it

        bool PartnersFall => combat.Rule("partners_fall") != 0;

        /// <summary>This player's computer partners here, their mag and a story's. Called with gate held.</summary>
        IEnumerable<Session> PartnersOf(Session owner)
        {
            if (magPartners.TryGetValue(owner, out var mag)) yield return mag;
            if (storyMates.TryGetValue(owner, out var mates)) foreach (var m in mates) yield return m;
        }

        bool IsPartner(Session who) => magPartners.ContainsValue(who) || storyMates.Values.Any(l => l.Contains(who));

        /// <summary>What a partner brings along: the health they left the last block of this mission with, lying down if they did; else full. Called with gate held.</summary>
        void PartnerComes(Session owner, Session mate, int npc)
        {
            int full = BagFile.NumbersOf(mate.Character).Hp, hp = full;
            Session.PartnerHealth had;
            if (owner.PartnersHealth.TryGetValue(npc, out had) && had.Instance == owner.Instance && !Generated.StoryPartners.FillsHealth.Contains(map.Id)) hp = Math.Min(full, had.Full == full ? had.Hp : (int)((long)had.Hp * full / Math.Max(1, had.Full)));
            fighters[mate.Lid] = new Fighter { Hp = hp, MaxHp = full, Player = mate };
            cameHere[mate] = DateTime.UtcNow;
            if (hp == 0) downSince[mate] = DateTime.UtcNow;
            if (partnerClock == null) partnerClock = new System.Threading.Timer(_ => PartnersStep(), null, PartnerClockMs, PartnerClockMs);
            if (hp < full) Log.Info(mate.Character.Name + " comes in with " + hp + " of " + full + " HP" + (hp == 0 ? ", lying down" : ""));
        }

        /// <summary>A partner goes: with their owner to the next place, or because the block's script calls them anew. Called with gate held.</summary>
        void PartnerGoes(Session owner, Session mate)
        {
            Fighter f;
            if (fighters.TryGetValue(mate.Lid, out f) && f.Player == mate)
            {
                fighters.Remove(mate.Lid);
                if (PartnersFall) owner.PartnersHealth[(int)mate.Gid - 1] = new Session.PartnerHealth { Instance = owner.Instance, Hp = f.Hp, Full = f.MaxHp };
            }
            downSince.Remove(mate); cameHere.Remove(mate); ownReports.Remove(mate); lastMateSwing.Remove(mate);
        }

        /// <summary>Once a second: who has lain longer than Sega's 20 seconds without an ask gets up; and who came in hurt or lying is told to their game again until it surely has them.</summary>
        void PartnersStep()
        {
            try
            {
                var up = new List<Session>();
                lock (statusOut)
                {
                    var tell = new List<KeyValuePair<uint, uint[]>>(); List<Session> all;
                    lock (gate)
                    {
                        var now = DateTime.UtcNow;
                        var here = magPartners.Values.Concat(storyMates.Values.SelectMany(l => l)).ToList();
                        foreach (var m in downSince.Keys.Where(k => !here.Contains(k)).ToList()) downSince.Remove(m);
                        foreach (var m in here)
                        {
                            Fighter f;
                            DateTime since, came;
                            if (!fighters.TryGetValue(m.Lid, out f) || f.Player != m) continue;
                            if (f.Hp > 0) downSince.Remove(m);
                            else if (!downSince.TryGetValue(m, out since)) downSince[m] = now;
                            else if ((now - since).TotalSeconds > LiesLongest) up.Add(m);
                            if (f.Hp < f.MaxHp && cameHere.TryGetValue(m, out came) && (now - came).TotalSeconds < TellHealthSeconds) tell.Add(new KeyValuePair<uint, uint[]>(m.Lid, new[] { f.Hp == 0 ? LiesDown : 0, f.Ail?.Word ?? 0, (uint)f.Hp }));
                        }
                        if (here.Count == 0) { partnerClock?.Dispose(); partnerClock = null; }
                        all = players.ToList();
                    }
                    foreach (var t in tell) foreach (var o in all) o.Conn.Send(StatusSet.Build(o.Lid, o.Gid, t.Key, t.Value[0], t.Value[1], t.Value[2]));
                }
                foreach (var m in up) GetsUp(m, "nobody asked for them in " + LiesLongest + " seconds");
            }
            catch (Exception e) { Log.Warn("partners: " + e.Message); }
        }

        /// <summary>The game asks for a fallen partner to get up. One who isn't here any more, because their owner is on the way to the next block, is answered for the asker alone: no script may wait on them.</summary>
        public void PartnerUp(Session owner, uint gid, uint lid)
        {
            Session mate;
            bool story;
            lock (gate)
            {
                mate = PartnersOf(owner).FirstOrDefault(m => m.Gid == gid);
                story = mate != null && !IsMagPartnerGid(gid);
            }
            if (mate == null) { PartnerOnTheWay(owner, gid, lid); return; }
            if (combat.Rule(story ? "partners_fall" : "partner_gets_up") == 0) return;
            if (GetsUp(mate, null)) return;
            Fighter f;      // up already, but the game that asks doesn't know it: told once more, or it would ask on for ever
            uint word, hp;
            lock (statusOut)
            {
                lock (gate) { if (!fighters.TryGetValue(mate.Lid, out f) || f.Player != mate || f.Hp <= 0) return; word = f.Ail?.Word ?? 0; hp = (uint)f.Hp; }
                owner.Conn.Send(StatusSet.Build(owner.Lid, owner.Gid, mate.Lid, 0, word, hp));
            }
        }

        /// <summary>The answer for a partner who is no longer where the ask comes from.</summary>
        public static void PartnerOnTheWay(Session owner, uint gid, uint lid)
        {
            Session.PartnerHealth had;
            if (!owner.PartnersHealth.TryGetValue((int)gid - 1, out had)) return;
            bool lay = had.Hp == 0;
            if (lay) had.Hp = had.Full;
            owner.Conn.Send(StatusSet.Build(owner.Lid, owner.Gid, lid, 0, 0, (uint)had.Hp));
            if (!lay) return;
            Log.Info("partner " + (gid - 1) + " of " + owner.Character?.Name + " gets up on the way to the next block, " + had.Full + " HP");
        }

        /// <summary>False: they stand already, or are not here.</summary>
        bool GetsUp(Session mate, string why)
        {
            List<Session> all;
            Fighter f;
            lock (statusOut)
            {
                lock (gate)
                {
                    if (!fighters.TryGetValue(mate.Lid, out f) || f.Player != mate || f.Hp > 0) return false;
                    f.Hp = f.MaxHp;
                    f.Ail?.Take(uint.MaxValue);
                    downSince.Remove(mate);
                    all = players.ToList();
                }
                foreach (var o in all) o.Conn.Send(StatusSet.Build(o.Lid, o.Gid, mate.Lid, 0, 0, (uint)f.Hp));
            }
            Log.Info(mate.Character.Name + " gets up again, " + f.Hp + " HP" + (why == null ? "" : ": " + why));
            return true;
        }

        /// <summary>Which partners a healing technic of one of theirs reaches (the healer too, as Sega's Resta does): hurt, or down if it raises, and near enough. Called with gate held.</summary>
        IEnumerable<Session> PartnersInNeed(Session owner, Zones.PhotonArt technic, float x, float z)
        {
            if (!PartnersFall) yield break;
            foreach (var m in PartnersOf(owner).ToList())
            {
                var f = FighterFor(m.Lid);
                var c = m.Character;
                if (f != null && Needs(f, technic) && Math.Sqrt((c.X - x) * (c.X - x) + (c.Z - z) * (c.Z - z)) <= Generated.StoryPartners.HealReach) yield return m;
            }
        }
    }
}
