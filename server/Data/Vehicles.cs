using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Net;

namespace PsuServer.Data
{
    /// <summary>
    /// The beta's vehicles (added 2026-12-28, "Yes, try one"): the game has them whole, riding, steering, camera, sounds and the buttons on the palette; it waits for a server to say that one is there (S2C 1208) and to
    /// answer whoever gets on or off (LobbyVehicles.cs). In Sega's missions a block's script asks for them (numbered call 348); ours stand in the block's row in the database: "vehicles", a list of
    /// { kind, x, y, z, facing, returns }. returns: the seconds after which one nobody sits on goes back to where it stood; 0 never.
    /// A zone of a mission loads one kind of vehicle: bits of its row in the mission file, +C (823E3EE0, read by 8226DF48), so a block has one kind only. damage_rules vehicles_count 0: no vehicles.
    /// </summary>
    public static class Vehicles
    {
        public const uint FirstId = 0xEF0, NoOne = 0xFFFFFFFF;
        public const int Most = 6, Seats = 4, RowSize = 0x3C, Health = 100, Shots = 10;
        public const byte There = 1, Left = 2;      // of the row's +36
        const double TurnsADegree = 65536 / 360.0;
        public static volatile int Rule = 1;

        /// <summary>By the number the game knows them by (8226E590).</summary>
        public static readonly string[] Kinds = { "bike", "lunga", "tank", "floater", "airboard" };
        static readonly uint[] zoneBits = { 1, 2, 8, 0x10, 0x20 };
        /// <summary>How many each carries (their constructors: 8215D430, 8215E180, 8215F5C0, 8215CC58, 8215BF90).</summary>
        static readonly int[] seats = { 1, 1, 4, 1, 1 };

        public sealed class Spot { public int Kind, Returns; public float X, Y, Z, Dir; }

        static readonly Dictionary<string, List<Spot>> spots = new Dictionary<string, List<Spot>>();

        public static int SeatsOf(int kind) => seats[kind];
        public static ushort Turn(float degrees) => (ushort)(int)Math.Round(degrees * TurnsADegree);
        public static List<Spot> At(string place) { lock (spots) return Rule != 0 && spots.TryGetValue(place, out var l) ? l : new List<Spot>(); }
        public static void Set(string place, List<Spot> l) { lock (spots) if (l.Count > 0) spots[place] = l; else spots.Remove(place); }

        /// <summary>What the mission file says of a zone, so the game has the vehicle's files before one is made.</summary>
        public static uint ZoneBit(string place) => At(place).Select(v => zoneBits[v.Kind]).FirstOrDefault();

        /// <summary>A block's list as it stands in the database. A wrong row leaves the mission out, as every other wrong row does.</summary>
        public static List<Spot> Read(IEnumerable<Dictionary<string, object>> rows, Func<Dictionary<string, object>, string, float> number, int block)
        {
            var l = new List<Spot>();
            foreach (var r in rows)
            {
                string kind = r.TryGetValue("kind", out var k) ? Convert.ToString(k) : "";
                int at = Array.IndexOf(Kinds, kind);
                if (at < 0) throw new Exception("block " + block + ": no vehicle \"" + kind + "\" (" + string.Join(", ", Kinds) + ")");
                l.Add(new Spot { Kind = at, X = number(r, "x"), Y = number(r, "y"), Z = number(r, "z"), Dir = number(r, "facing"), Returns = Math.Max(0, (int)number(r, "returns")) });
            }
            if (l.Count > Most) throw new Exception("block " + block + ": " + l.Count + " vehicles, the game has room for " + Most);
            if (l.Select(v => v.Kind).Distinct().Count() > 1) throw new Exception("block " + block + ": one kind of vehicle a block, the game loads no other");
            return l;
        }

        /// <summary>One row as the game keeps it (823C4E30), little-endian on the wire (8221ACD8 turns it round). moving: 30 bytes, place, speed and turns as the driver's game sent them.</summary>
        public static byte[] Row(uint id, int kind, int map, byte[] moving, IList<uint> who, byte state, byte flags, int health, int shots)
        {
            var b = new byte[RowSize];
            W.U32(b, 0, id);
            for (int i = 0; i < Seats; i++) W.U32(b, 4 + 4 * i, who[i]);
            Buffer.BlockCopy(moving, 0, b, 0x14, moving.Length);
            W.U16(b, 0x32, (ushort)map);
            b[0x34] = (byte)kind;
            b[0x35] = state;
            b[0x36] = flags;
            W.U16(b, 0x38, (ushort)health);
            W.U16(b, 0x3A, (ushort)shots);
            return b;
        }

        /// <summary>A row with no vehicle in it (82274D28).</summary>
        public static byte[] Free()
        {
            var b = Row(NoOne, 0xFF, 0xFFFF, new byte[Moving], new[] { NoOne, NoOne, NoOne, NoOne }, 0, 0, Health, Shots);
            return b;
        }

        public const int Moving = 30;
        public static byte[] Standing(Spot s)
        {
            var b = new byte[Moving];
            W.F32(b, 0, s.X); W.F32(b, 4, s.Y); W.F32(b, 8, s.Z);
            W.U16(b, 0x1A, Turn(s.Dir));
            return b;
        }
    }
}
