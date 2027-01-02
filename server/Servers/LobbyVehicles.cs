using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Data;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Servers
{
    /// <summary>
    /// The vehicles of a block (added 2026-12-28; Vehicles.cs says where they stand). What the beta's own offline server does (823C4E30 to 823C5A38): it keeps a table of six, says who sits where, and passes the driver's
    /// movements on to everybody. The driver's game does the driving. Each ask to get on gets an answer: the game keeps its player still until it has one (82273EF0, the list at +190).
    /// Ours differs in what happens as a rider goes: in Sega's missions the vehicle goes along to the next block, here it is put back where it stood.
    /// </summary>
    public sealed partial class Lobby
    {
        public static readonly string[] VehicleCommands = { "0F00", "0F01", "0F02", "0F03", "0F04", "0F05", "0F06", "0F07", "0F08", "0F09" };
        const int VehicleAgainMs = 1500, RidersMs = 1500;       // the game takes one away, or makes one, at its next step: well after it
        const float AwayFromItsPlace = 30, FarthestPlace = 100000;
        const byte OwnFlags = 3, Dropped = 0x10;       // of its row's +36: 1 and 2 are the server's (823C5698)

        sealed class Vehicle
        {
            public uint Id; public Vehicles.Spot Spot; public bool There = true; public byte[] Moving; public byte State, Flags = Vehicles.There; public int Hp = Vehicles.Health, Shots = Vehicles.Shots;
            public readonly uint[] Who = { Vehicles.NoOne, Vehicles.NoOne, Vehicles.NoOne, Vehicles.NoOne };
            public uint LastDriver = Vehicles.NoOne; public DateTime RiddenAt; public object Empty;      // Empty: a mark of its own each time the last one gets off
            public uint Driver { get { foreach (uint w in Who) if (w != Vehicles.NoOne) return w; return Vehicles.NoOne; } }      // the first seat taken (823C44D8)
            public byte[] Row(int map) => Vehicles.Row(Id, Spot.Kind, map, Moving, Who, State, Flags, Hp, Shots);
            public void Back() { Moving = Vehicles.Standing(Spot); State = 0; Flags = Vehicles.There; Hp = Vehicles.Health; Shots = Vehicles.Shots; LastDriver = Vehicles.NoOne; Empty = null; for (int i = 0; i < Who.Length; i++) Who[i] = Vehicles.NoOne; }
            public bool Away => Math.Abs(R.F32(Moving, 0) - Spot.X) + Math.Abs(R.F32(Moving, 4) - Spot.Y) + Math.Abs(R.F32(Moving, 8) - Spot.Z) > AwayFromItsPlace || Hp < 1;
        }

        List<Vehicle> vehicles = new List<Vehicle>();

        void MakeVehicles()
        {
            vehicles = Vehicles.At(map.Id).Select((s, i) => { var v = new Vehicle { Id = Vehicles.FirstId + (uint)i, Spot = s }; v.Back(); return v; }).ToList();
        }

        /// <summary>The whole table for a game that has loaded the block, and a little later who rides what: by then the vehicles are there to sit on.</summary>
        public void ShowVehicles(Session s)
        {
            if (vehicles.Count == 0) return;
            var rows = new byte[Vehicles.Most * Vehicles.RowSize];
            lock (gate)
                for (int i = 0; i < Vehicles.Most; i++) Buffer.BlockCopy(i < vehicles.Count && vehicles[i].There ? vehicles[i].Row(map.MapId) : Vehicles.Free(), 0, rows, i * Vehicles.RowSize, Vehicles.RowSize);
            s.Conn.Send(VehicleTable.Build(s.Gid, rows));
            uint area = s.AreaNb;
            Guarded.After(RidersMs, "who rides here", () =>
            {
                if (s.AreaNb != area) return;
                var seated = new List<byte[]>();
                lock (gate)
                {
                    if (!players.Contains(s)) return;
                    foreach (var v in vehicles.Where(v => v.There))
                        for (int i = 0; i < v.Who.Length; i++) if (v.Who[i] != Vehicles.NoOne && v.Who[i] != s.Lid) seated.Add(VehicleRides.Build(s.Gid, v.Who[i], v.Id, (byte)i, 0, 0, (ushort)v.Hp));
                }
                foreach (var b in seated) s.Conn.Send(b);
            });
        }

        void ToAll(Func<Session, byte[]> packet)
        {
            List<Session> all;
            lock (gate) all = players.ToList();
            foreach (var o in all) o.Conn.Send(packet(o));
        }

        /// <summary>One of the game's ten messages about vehicles.</summary>
        public void VehicleSays(Session s, byte[] p)
        {
            switch (p[5])
            {
                case VehicleRide.Sub: Ride(s, p); break;
                case VehicleDrive.Sub: Drive(s, p); break;
                case VehicleThrown.Sub: OffVehicle(s, VehicleThrown.Id(p)); break;
                case VehicleFlags.Sub: VehicleBits(s, p); break;
                case VehicleShot.Sub: ShotsFired(s, p); break;
                case VehicleBackAsk.Sub: BackAsked(VehicleBackAsk.Id(p)); break;
                case VehicleMake.Sub: Log.Info(s.Conn.Name + "'s mission script asks for vehicle " + VehicleMake.Number(p) + " of kind " + VehicleMake.Kind(p) + ": left out, the block's own stand in the database"); break;
                // 0F01 is a script's too; 0F05 and 0F06, the rider's block unloads and the next one loads: Leave and ShowVehicles do that here
            }
        }

        Vehicle VehicleOf(uint id) => vehicles.FirstOrDefault(v => v.Id == id && v.There);

        void Ride(Session s, byte[] p)
        {
            uint id = VehicleRide.Id(p);
            int seat = VehicleRide.Seat(p);
            bool off = VehicleRide.Off(p) != 0, done = false;
            int hp = 0;
            if (VehicleRide.Who(p) != s.Lid) return;       // only for oneself
            lock (gate)
            {
                var v = VehicleOf(id);
                if (v != null && players.Contains(s) && seat < Vehicles.SeatsOf(v.Spot.Kind))
                {
                    hp = v.Hp;
                    if (off && v.Who[seat] == s.Lid)
                    {
                        if (v.Driver == s.Lid) v.LastDriver = s.Lid;      // where it rolls to is still theirs to say (823C4D30)
                        v.Who[seat] = Vehicles.NoOne;
                        done = true;
                        if (v.Driver == Vehicles.NoOne) EmptyNow(v);
                    }
                    else if (!off && v.Who[seat] == Vehicles.NoOne && v.Hp > 0 && !vehicles.Any(o => o.Who.Contains(s.Lid)))
                    {
                        v.Who[seat] = s.Lid;
                        v.RiddenAt = DateTime.UtcNow;
                        pickRides.Remove(s);
                        v.Empty = null;
                        if (v.Driver == s.Lid) v.LastDriver = Vehicles.NoOne;
                        done = true;
                    }
                }
            }
            if (done) ToAll(o => VehicleRides.Build(o.Gid, s.Lid, id, (byte)seat, (byte)(off ? 1 : 0), 0, (ushort)hp));
            else s.Conn.Send(VehicleRides.Build(s.Gid, s.Lid, id, (byte)seat, (byte)(off ? 1 : 0), 1, (ushort)hp));      // no; the others need not hear of it
            Log.Info(s.Character.Name + (off ? " gets off" : " gets on") + " vehicle " + id.ToString("X") + (done ? "" : ": refused"));
            if (done) Melty.Pass(off ? "vehicle-off" : "vehicle-on");
        }

        void Drive(Session s, byte[] p)
        {
            uint id = VehicleDrive.Id(p);
            if (p.Length < VehicleDrive.Size) return;
            byte[] moving = VehicleDrive.Moving(p);
            float x = R.F32(moving, 0), y = R.F32(moving, 4), z = R.F32(moving, 8);
            if (!(Math.Abs(x) < FarthestPlace && Math.Abs(y) < FarthestPlace && Math.Abs(z) < FarthestPlace)) return;       // no number at all fails too
            int hp, shots; byte state;
            lock (gate)
            {
                var v = VehicleOf(id);
                if (v == null || v.Driver != s.Lid && !(v.Driver == Vehicles.NoOne && v.LastDriver == s.Lid)) return;
                v.Moving = moving;
                state = v.State = VehicleDrive.State(p);
                hp = v.Hp; shots = v.Shots;
                foreach (uint lid in v.Who.Where(w => w != Vehicles.NoOne))
                {
                    var c = players.FirstOrDefault(o => o.Lid == lid)?.Character;
                    if (c != null) { c.X = x; c.Y = y; c.Z = z; }      // whoever rides is where it is: their game sends no steps of theirs meanwhile
                }
            }
            ToAll(o => VehicleMoves.Build(o.Gid, id, moving, (ushort)hp, (ushort)shots, state));
            RaceMoved(s, x, z);      // LobbyRace.cs (added 2026-12-28)
            RideOver(s, id, x, y, z);      // what lies on the way (LobbyRidePickup.cs, added 2026-12-30)
        }

        /// <summary>A rider's game says they are off without having got off (0F04).</summary>
        void OffVehicle(Session s, uint id)
        {
            lock (gate)
            {
                var v = vehicles.FirstOrDefault(o => o.Id == id);
                int seat = v == null ? -1 : Array.IndexOf(v.Who, (uint)s.Lid);
                if (seat < 0) return;
                if (v.Driver == s.Lid) v.LastDriver = s.Lid;
                v.Who[seat] = Vehicles.NoOne;
                if (v.Driver == Vehicles.NoOne) EmptyNow(v);
            }
            ToAll(o => VehicleEmpties.Build(o.Gid, s.Lid, id, 0));
        }

        void VehicleBits(Session s, byte[] p)
        {
            uint id = VehicleFlags.Id(p);
            byte set = VehicleFlags.Set(p), clear = VehicleFlags.Clear(p);
            if (((set | clear) & OwnFlags) != 0) return;
            lock (gate)
            {
                var v = VehicleOf(id);
                if (v == null || !v.Who.Contains(s.Lid)) return;
                v.Flags = (byte)((v.Flags | set) & ~clear);
            }
            ToAll(o => VehicleFlagged.Build(o.Gid, id, set, clear, VehicleFlags.Rest(p)));
        }

        void ShotsFired(Session s, byte[] p)
        {
            uint id = VehicleShot.Id(p);
            int left;
            lock (gate)
            {
                var v = VehicleOf(id);
                if (v == null || !v.Who.Contains(s.Lid) || VehicleShot.Count(p) > Vehicles.Shots) return;
                left = v.Shots = Math.Max(0, v.Shots - VehicleShot.Count(p));
            }
            ToAll(o => ObjectDone.Build(o.Gid, id, id, ShotsLeft, (uint)left));
        }
        const uint ShotsLeft = 3;      // 1211 +34: its +38 is the shots it has left; 0, its health (823C5798, 823C4DA0)

        void BackAsked(uint id)
        {
            Vehicle v;
            lock (gate) { v = VehicleOf(id); if (v == null || v.Hp > 0 && (v.Flags & Dropped) == 0) return; }
            PutBack(v);
        }

        /// <summary>The last one has got off: after its time it goes back, if it stands elsewhere and nobody has got on since.</summary>
        void EmptyNow(Vehicle v)
        {
            var mark = v.Empty = new object();
            if (v.Spot.Returns > 0) Guarded.After(v.Spot.Returns * 1000, "a vehicle goes back", () =>
            {
                lock (gate) if (v.Empty != mark || !v.There || !v.Away) return;
                PutBack(v);
            });
        }

        /// <summary>Away and made anew where it stood. Whoever still sits on it is put on the ground by their game (822745E0).</summary>
        void PutBack(Vehicle v)
        {
            lock (gate)
            {
                if (!v.There) return;
                v.Back();
                if (players.Count == 0) return;
                v.There = false;
            }
            ToAll(o => VehicleAway.Build(o.Gid, v.Id));
            Guarded.After(VehicleAgainMs, "a vehicle stands in its place again", () =>
            {
                byte[] row;
                lock (gate) { v.There = true; row = v.Row(map.MapId); }
                ToAll(o => VehicleMade.Build(o.Gid, row));
            });
        }

        /// <summary>A player goes, by a door, by the mission's end or by losing the line: their seat is free for the others, and what they drove goes back. Called inside the lock, the player already out of the list.</summary>
        void VehicleLeft(Session s)
        {
            pickRides.Remove(s);
            foreach (var v in vehicles)
            {
                if (v.LastDriver == s.Lid) v.LastDriver = Vehicles.NoOne;
                riderShots.Remove(s);
                int seat = Array.IndexOf(v.Who, (uint)s.Lid);
                if (seat < 0) continue;
                v.Who[seat] = Vehicles.NoOne;
                foreach (var o in players) o.Conn.Send(VehicleEmpties.Build(o.Gid, s.Lid, v.Id, 0));
                var empty = v;
                if (v.Driver == Vehicles.NoOne) Guarded.After(0, "a vehicle whose rider went", () => { lock (gate) if (empty.Driver != Vehicles.NoOne) return; PutBack(empty); });
            }
        }
    }
}
