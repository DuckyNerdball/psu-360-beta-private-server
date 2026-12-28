using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Data;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Servers
{
    /// <summary>The units that give health back (added 2026-12-26). Sega's server gives it on its own clock and tells it as a healing hit nobody made (823A6AA0, 823B0CD0); at full health nothing is told.</summary>
    public sealed partial class Lobby
    {
        /// <summary>
        /// A line shield put on, told to everyone: byte 0x37 says which units come off with it (82239D88), where RemoteEquipReply puts a weapon's shot kind (added 2026-12-26).
        /// </summary>
        void TellShield(List<Session> all, Session s, BagItem shield, byte slot, byte arg, byte unitsOff, uint id, byte[] data)
        {
            foreach (var o in all)
            {
                var reply = ItemActionReply.Build(o.Lid, o.Gid, s.Gid, s.Lid, slot, ActEquip, arg, unitsOff, id, data);
                if (o != s) reply = RemoteEquipReply(reply, (uint)shield.Code);
                reply[UnitsOffAt] = unitsOff;
                o.Conn.Send(reply);
            }
        }

        const int UnitClockMs = 200;
        System.Threading.Timer unitClock;

        /// <summary>What the player wears may have changed. Called while their messages wait.</summary>
        void UnitsWatch(Session s)
        {
            int step = Units.Of(s.Character).HpStep;
            lock (gate)
            {
                if (step == s.HealStep && s.HealIn == this && (step == 0 || unitClock != null)) return;
                if (step != s.HealStep || s.HealIn != this) s.HealAt = ailTime.ElapsedMilliseconds + Units.HealEvery(step) * 1000L;
                s.HealStep = step;
                s.HealIn = this;
                if (step != 0 && unitClock == null) unitClock = new System.Threading.Timer(_ => UnitsHeal(), null, UnitClockMs, UnitClockMs);
            }
        }

        /// <summary>A unit's glow for someone who was not here when it was put on: the same answer the others got then (82239D88 starts it on another player's character).</summary>
        static void SendGlow(Session owner, Session receiver)
        {
            var unit = owner.Character == null ? null : Units.Glowing(owner.Character);
            if (unit == null || receiver?.Conn == null) return;
            var reply = ItemActionReply.Build(receiver.Lid, receiver.Gid, owner.Gid, owner.Lid, SlotOfUnit(owner, unit), ActEquip, (byte)(unit.Code >> 24), 0, (uint)unit.Id, Units.Shown(owner.Character, unit));
            receiver.Conn.Send(RemoteEquipReply(reply, (uint)unit.Code));
        }
        static byte SlotOfUnit(Session s, BagItem unit) { return (byte)s.Character.Items.IndexOf(unit); }

        void UnitsHeal()
        {
            try
            {
                var results = new List<byte[]>();
                List<Session> all;
                lock (gate)
                {
                    long now = ailTime.ElapsedMilliseconds;
                    all = players.ToList();
                    var wearers = all.Concat(magPartners.Values).Concat(PartnersFall ? storyMates.Values.SelectMany(l => l) : new List<Session>()).Where(p => p.HealStep != 0 && p.HealIn == this).ToList();      // a mag's unit too (2026-12-27)
                    if (wearers.Count == 0) { unitClock?.Dispose(); unitClock = null; return; }
                    foreach (var p in wearers)
                    {
                        if (now < p.HealAt) continue;
                        p.HealAt = Math.Max(p.HealAt, now - Units.HealEvery(p.HealStep) * 1000L) + Units.HealEvery(p.HealStep) * 1000L;
                        Fighter f;
                        if (!fighters.TryGetValue(p.Lid, out f) || f.Player != p || f.Hp <= 0 || f.Hp >= f.MaxHp) continue;
                        int given = Math.Min(Units.HealAmount(p.HealStep, f.MaxHp), f.MaxHp - f.Hp);
                        f.Hp += given;
                        results.Add(NobodysHit(p.Lid, f, given, Healed, ShowHeal, 0));
                    }
                }
                foreach (var o in all) foreach (var r in results) o.Conn.Send(AttackResult.Build(o.Lid, o.Gid, 1, r));
            }
            catch (Exception e) { Log.Warn("units: " + e.Message); }
        }
    }
}
