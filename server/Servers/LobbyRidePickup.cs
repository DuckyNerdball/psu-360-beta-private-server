using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Data;
using PsuServer.Generated;

namespace PsuServer.Servers
{
    /// <summary>
    /// Riding over things picks them up (added 2026-12-30: "while on hoverboard, make it where when you ride over items on the ground it just automatically picks them up"; sheets/ride_pickup.json). Drive calls RideOver with every
    /// place the driver's game sends: at full speed two of them lie far apart, so the line between them counts. Taking is the button's own way (Take, PickUp): the first gets it, and it goes from everybody's floor.
    /// </summary>
    public sealed partial class Lobby
    {
        sealed class PickRide
        {
            public uint Vehicle; public float X, Y, Z;
            public int Bag;      // what the bag was like when these did not fit: they are tried again only once it has changed
            public readonly HashSet<uint> TooMuch = new HashSet<uint>();
            public readonly HashSet<uint> Told = new HashSet<uint>();      // the kinds a line was said for on this ride, WholeBag for a full bag
        }
        const uint WholeBag = 0;
        readonly Dictionary<Session, PickRide> pickRides = new Dictionary<Session, PickRide>();

        void RideOver(Session s, uint vehicle, float x, float y, float z)
        {
            if (!RidePickup.On || s.Character == null) return;
            List<Ground> near;
            PickRide r;
            int bag = 17;
            var items = s.Character.Items.Now;
            foreach (var i in items) bag = unchecked((bag * 31 + (int)i.Id) * 31 + i.Count);
            lock (gate)
            {
                var v = VehicleOf(vehicle);
                if (v == null || !v.Who.Contains(s.Lid) || !RidePickup.Kinds.Contains(Vehicles.Kinds[v.Spot.Kind])) { pickRides.Remove(s); return; }      // it still rolls after they got off, or it is another kind
                float fx = x, fy = y, fz = z;
                if (!pickRides.TryGetValue(s, out r) || r.Vehicle != vehicle) pickRides[s] = r = new PickRide { Vehicle = vehicle, Bag = bag };
                else if (Apart(r.X, r.Y, r.Z, x, y, z) <= RidePickup.Jump * RidePickup.Jump) { fx = r.X; fy = r.Y; fz = r.Z; }
                r.X = x; r.Y = y; r.Z = z;
                if (ground.Count == 0) return;
                if (r.Bag != bag) { r.Bag = bag; r.TooMuch.Clear(); if (items.Length < BagFile.MaxItems) r.Told.Remove(WholeBag); }
                double reach = RidePickup.Metres * Systems.SmUnitsPerMeter;
                near = ground.Values.Where(g => g.By != s && !r.TooMuch.Contains(g.Id)).Select(g => (g, Far: FromLine(g, fx, fy, fz, x, y, z))).Where(g => g.Far <= reach * reach).OrderBy(g => g.Far).Select(g => g.g).ToList();
            }
            foreach (var g in near)
            {
                uint kind = s.Character.Items.Count >= BagFile.MaxItems ? WholeBag : g.Code;
                if (Take(s, g.Id, !r.Told.Contains(kind)) != false) continue;      // theirs now, or somebody was quicker
                r.TooMuch.Add(g.Id);
                r.Told.Add(kind);
            }
        }

        static double Apart(float ax, float ay, float az, float bx, float by, float bz) { double x = bx - ax, y = by - ay, z = bz - az; return x * x + y * y + z * z; }

        /// <summary>How far a thing lies from the way from one place to the next, squared.</summary>
        static double FromLine(Ground g, float ax, float ay, float az, float bx, float by, float bz)
        {
            double dx = bx - ax, dy = by - ay, dz = bz - az, whole = dx * dx + dy * dy + dz * dz;
            double part = whole <= 0 ? 0 : Math.Max(0, Math.Min(1, ((g.X - ax) * dx + (g.Y - ay) * dy + (g.Z - az) * dz) / whole));
            double x = ax + part * dx - g.X, y = ay + part * dy - g.Y, z = az + part * dz - g.Z;
            return x * x + y * y + z * z;
        }
    }
}
