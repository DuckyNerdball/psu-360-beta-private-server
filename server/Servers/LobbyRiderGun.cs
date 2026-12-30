using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Data;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Servers
{
    /// <summary>
    /// Shooting from the airboard (added 2026-12-28; sheets/rider_gun.json, tools/rider_gun_patch.py is the game's half). A shot on the move is the game's own message, 010F kind 1. On foot it is passed on as ever; from a board
    /// the server first looks whether it may be: one of the sheet's guns worn, its own pace, its PP. A machinegun's stream is told by 0104, mark 20h; its game sends the shot's message beside it once for each of its bullet's rounds, so both guns are counted alike. A rider's hit counts only for a shot that
    /// was let through, as many as its bullet strikes at once, and only near the board.
    /// And what a creature's blow on the board takes off it (823B0E60, 823C4DA0): the game of whoever leads reports it, target the board's number; the rider is not hurt by it.
    /// </summary>
    public sealed partial class Lobby
    {
        const byte MovingShot = 1;
        const uint HeldFire = 0x60;      // 0104 +34: 20h and 40h, a button held down (82243B10)
        const int MovingKindAt = 0x34, WeaponKind = 2, HitBytes = HitSize;
        const uint BoardHealth = 0;      // 1211 +34: its +38 is the health it has left (823C4DA0)
        const int BrokenBackSeconds = 10;      // a broken one that would never go back by itself. Ours
        const double SameBlowSeconds = 1;      // the same creature's blow told by two games
        sealed class RiderShots { public DateTime Next; public readonly List<DateTime> Out = new List<DateTime>(); }
        readonly Dictionary<Session, RiderShots> riderShots = new Dictionary<Session, RiderShots>();
        readonly Dictionary<(uint Creature, uint Board), (Session By, DateTime At)> boardBlows = new Dictionary<(uint, uint), (Session, DateTime)>();

        /// <summary>What they ride, or null. Called with gate held.</summary>
        Vehicle Ridden(Session s) => vehicles.Count == 0 ? null : vehicles.FirstOrDefault(v => v.There && v.Who.Contains((uint)s.Lid));

        /// <summary>The gun they may shoot from where they sit, or null. Called with gate held. An R-Mag has a machinegun's number or one of its own and is neither.</summary>
        RiderGun.Gun RidersGun(Session s, Vehicle v, BagItem gun) => RiderGun.On == 0 || v == null || v.Spot.Kind != RiderGun.Vehicle || v.Hp < 1 || gun == null || MagTypes.Is((uint)gun.Code) || BagFile.IsRMag((uint)gun.Code) ? null : RiderGun.Guns.FirstOrDefault(g => g.Type == ((uint)gun.Code >> 16 & 0xFF));

        /// <summary>0104 as the others are to get it: a rider's held button only with a machinegun that has PP.</summary>
        public byte[] RiderStance(Session s, byte[] p)
        {
            uint flags = Generated.PlayerStance.Flags(p);
            if ((flags & HeldFire) == 0) return p;
            var gun = BagFile.PpSpender(s.Character, SwingKind, 0, true, out int cost);
            lock (gate)
            {
                var v = Ridden(s);
                if (v == null || R.U32(p, 0x30) != s.Lid) return p;
                var may = RidersGun(s, v, gun);
                if (may != null && may.Stream && BagFile.PpLeft(gun) >= Units.PpCost(s.Character, gun, cost)) return p;
            }
            p = (byte[])p.Clone();
            W.U32(p, 0x34, flags & ~HeldFire);
            return p;
        }

        /// <summary>010F: something done on the move. A rider's shot is looked at first.</summary>
        public void MovingAct(Session s, byte[] p)
        {
            bool rides;
            lock (gate) rides = Ridden(s) != null;
            if (!rides || p.Length <= MovingKindAt || p[MovingKindAt] != MovingShot || R.U32(p, 0x30) != s.Lid) { Relay(s, p); return; }
            var gun = BagFile.PpSpender(s.Character, SwingKind, 0, true, out int cost);
            string no = null;
            var now = DateTime.UtcNow;
            lock (gate)
            {
                var v = Ridden(s);
                var may = RidersGun(s, v, gun);
                int targets = 1, frames = 0;
                if (may == null) no = "not with this weapon, or not from this vehicle";
                else if (!BagFile.BulletOf(s.Character, gun, out targets, out frames)) no = "no bullet";
                else
                {
                    cost = Units.PpCost(s.Character, gun, cost);
                    RiderShots of;
                    if (!riderShots.TryGetValue(s, out of)) riderShots[s] = of = new RiderShots();
                    if (BagFile.PpLeft(gun) < cost) no = "no PP";
                    else if (now.AddMilliseconds(RiderGun.EarlyMs) < of.Next) no = "too soon";
                    else
                    {
                        of.Next = (now > of.Next ? now : of.Next).AddMilliseconds((may.Frames > 0 ? may.Frames : Math.Max(1, frames)) * 1000 / 30);
                        of.Out.RemoveAll(t => (now - t).TotalMilliseconds > RiderGun.ShotLivesMs);
                        for (int i = 0; i < targets; i++) of.Out.Add(now);
                        gun.PpUsed = Math.Min(BagFile.PpFull(gun), gun.PpUsed + cost);
                    }
                }
            }
            if (gun != null) SendPp(s, gun);
            if (no != null) { Log.Info(s.Character.Name + "'s shot from the board: refused, " + no); return; }
            storage.Save(s.Account);
            Log.Info(s.Character.Name + " shoots from the board: " + cost + " PP from " + gun.Name + ", " + BagFile.PpLeft(gun) + " left");
            Relay(s, p);
        }

        /// <summary>A hit report as Attack is to see it: without the blows on a board (they are counted here) and without a rider's hits that no shot of theirs can have made. null: nothing left of it.</summary>
        public byte[] BoardHits(Session s, byte[] p)
        {
            if (vehicles.Count == 0) return p;
            int count = Math.Min((int)AttackHit.Count(p), MaxHits);
            var keep = new List<int>();
            for (int i = 0; i < count && HitsAt + (i + 1) * HitBytes <= p.Length; i++)
            {
                int at = HitsAt + i * HitBytes;
                uint from = R.U32(p, at + 0xC), target = R.U32(p, at + 0x10);
                if (target >= Vehicles.FirstId && target < Vehicles.FirstId + Vehicles.Most) BoardStruck(s, from, target);
                else if (from != s.Lid || target < FirstEnemyId || RiderMayHit(s, p, at)) keep.Add(at);
            }
            if (keep.Count == count) return p;
            if (keep.Count == 0) return null;
            var c = new byte[HitsAt + keep.Count * HitBytes];
            Buffer.BlockCopy(p, 0, c, 0, HitsAt);
            for (int i = 0; i < keep.Count; i++) Buffer.BlockCopy(p, keep[i], c, HitsAt + i * HitBytes, HitBytes);
            W.U32(c, 0, (uint)c.Length);
            W.U32(c, 0x2C, (uint)keep.Count);
            return c;
        }

        bool RiderMayHit(Session s, byte[] p, int at)
        {
            uint word = R.U32(p, at + HitWeaponAt);
            if (LaidTrap(s, word) != 0) return true;      // a trap laid before they got on
            string no = null;
            var now = DateTime.UtcNow;
            lock (gate)
            {
                var v = Ridden(s);
                if (v == null || v.Spot.Kind != RiderGun.Vehicle || (now - v.RiddenAt).TotalMilliseconds < RiderGun.ShotLivesMs) return true;      // on foot; or shot on foot, just before
                RiderShots of;
                double x = R.F32(p, at + HitPlaceAt) - R.F32(v.Moving, 0), y = R.F32(p, at + HitPlaceAt + 4) - R.F32(v.Moving, 4), z = R.F32(p, at + HitPlaceAt + 8) - R.F32(v.Moving, 8);
                if (!(Math.Sqrt(x * x + y * y + z * z) <= RiderGun.Far)) no = "too far";      // no number at all fails too
                else if (!riderShots.TryGetValue(s, out of) || (of.Out.RemoveAll(t => (now - t).TotalMilliseconds > RiderGun.ShotLivesMs) >= 0 && of.Out.Count == 0)) no = "no shot of theirs";
                else of.Out.RemoveAt(0);
            }
            if (no != null) Log.Info(s.Character.Name + "'s hit from the board on " + R.U32(p, at + 0x10).ToString("X") + ": refused, " + no);
            return no == null;
        }

        /// <summary>A blow on a vehicle. At 0 the riders' games put them on the ground and say so (8226FFF0, 0F04), and it goes back to its place.</summary>
        void BoardStruck(Session s, uint from, uint id)
        {
            int left;
            var now = DateTime.UtcNow;
            lock (gate)
            {
                var v = VehicleOf(id);
                Fighter f;
                if (v == null || v.Hp < 1 || !players.Contains(s) || !fighters.TryGetValue(from, out f) || f.Player != null || f.Row == null || f.Hp < 1) return;
                if (boardBlows.TryGetValue((from, id), out var last) && last.By != s && (now - last.At).TotalSeconds < SameBlowSeconds) return;
                boardBlows[(from, id)] = (s, now);
                left = v.Hp = Math.Max(0, v.Hp - RiderGun.BlowHp);
                if (left == 0 && v.Spot.Returns == 0) Guarded.After(BrokenBackSeconds * 1000, "a broken vehicle goes back", () => { lock (gate) if (!v.There || v.Hp > 0) return; PutBack(v); });
            }
            Log.Info("hit: " + from.ToString("X") + " on vehicle " + id.ToString("X") + ", " + left + " HP left");
            ToAll(o => ObjectDone.Build(o.Gid, id, id, BoardHealth, (uint)left));
        }
    }
}
