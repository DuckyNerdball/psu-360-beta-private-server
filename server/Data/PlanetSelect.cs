using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Generated;
using Routine = PsuServer.Data.CasinoScript.Routine;

namespace PsuServer.Data
{
    /// <summary>
    /// The spaceport's planet select screen (sheets/planet_select.json; added 2026-12-27). The screen is the game's own (TLobbyCounterManager 82394308 with xa_planet_all.nbl):
    /// a script opens it with lobby.start(colony, parum, neudaiz, moatoob) (syscall 356, 822F5678; each 0 = not listed, 1 = listed, 2 = listed and shown first), it puts the
    /// number of the picked planet (0 to 3), or -1 for Go back or B, on the script's stack (822FC2F8, 822ECA18), lobby.select_planet (358) asks again and lobby.end (357) closes it.
    /// A gate is a block door (type 27) to the PPT Spaceport, a place of its own as Sega's servers had it (quest 1104000, map 900); each player is alone there. Its script here
    /// follows Sega's cw_Lobbycounter_Main: the planet, then the place in its city (mes.select_win_custom_b), the shuttle's flight, then seq.change_quest (270, 822F75C0), which makes
    /// the game send 0807 with the number of the choice as its entry (EntryOf); GameProtocolServer.PlanetTrip answers every one of them.
    /// </summary>
    public static class PlanetSelect
    {
        public sealed class Gate { public string Id, Name, Place, First, Exit; public string[] Planets; public Zones.BlockDoor Door; public float BackX, BackY, BackZ, BackDir; }
        public sealed class Planet { public string Id, Title; public int Number, Movie; }
        public sealed class Stop { public string Id, Planet, Name, To, Gate; public int Order; }

        public const string Kind = "travel";
        /// <summary>The entry of an 0807 for Go back, and of the first choice; far from any entrance a lobby has.</summary>
        const int BackEntry = 100, FirstEntry = 101;
        const string FromGate = "from";

        /// <summary>Whether the gates open the screen: the sheet's on, or server.ini's planet_select.</summary>
        public static bool On { get; private set; }
        public static Zones.Map Port => PlanetSelectSheet.Port;

        /// <summary>Puts the gates in the exits' place, before anyone is in the game. Off: nothing changes.</summary>
        public static void Setup(bool? on)
        {
            On = on ?? PlanetSelectSheet.On;
            if (!On) { Log.Info("spaceport gates: straight to their planets (planet select off)"); return; }
            if (!ImportedMissions.MapInGame(Port.File)) { On = false; Log.Warn("spaceport gates: " + Port.File + " is not in the game's DATA, so they lead straight to their planets"); return; }
            var gates = PlanetSelectSheet.Gates.Where(g => Zones.Maps.Any(m => m.Id == g.Place && ImportedMissions.MapInGame(m.File))).ToList();
            Zones.Maps = Zones.Maps.Concat(new[] { Port }).ToArray();
            Zones.Exits = Zones.Exits.Where(e => !gates.Any(g => g.Exit == e.Id)).ToArray();
            Zones.BlockDoors = Zones.BlockDoors.Concat(gates.Select(g => g.Door)).ToArray();
            Log.Info("spaceport gates: " + gates.Count + " open the planet select screen");
        }

        /// <summary>The gate a player went through: the nearest of the place they are in.</summary>
        public static Gate GateAt(string place, float x, float z) =>
            PlanetSelectSheet.Gates.Where(g => g.Place == place).OrderBy(g => (g.Door.X - x) * (g.Door.X - x) + (g.Door.Z - z) * (g.Door.Z - z)).FirstOrDefault();

        public static Gate Default => PlanetSelectSheet.Gates[0];

        /// <summary>The places of a planet that the game's DATA has, in the window's order.</summary>
        public static List<Stop> StopsOf(string planet)
        {
            var stops = PlanetSelectSheet.Stops.Where(s => s.Planet == planet && Zones.Maps.Any(m => m.Id == s.To && ImportedMissions.MapInGame(m.File))).OrderBy(s => s.Order);
            return (PlanetSelectSheet.Places ? stops : stops.Take(1)).ToList();
        }

        static int EntryOf(Stop s) => FirstEntry + Array.IndexOf(PlanetSelectSheet.Stops, s);

        /// <summary>The place an 0807 from the spaceport asks for; null: back to where they came from.</summary>
        public static Stop StopOf(int entry) => entry >= FirstEntry && entry - FirstEntry < PlanetSelectSheet.Stops.Length ? PlanetSelectSheet.Stops[entry - FirstEntry] : null;

        /// <summary>The gate in front of which a stop is, for somebody who came in by from; null: the place's own arrival point.</summary>
        public static Gate ArrivalOf(Stop stop, Gate from)
        {
            if (stop.Gate == null) return null;
            if (stop.Gate != FromGate) return PlanetSelectSheet.Gates.First(g => g.Id == stop.Gate);
            return from.Place == stop.To ? from : PlanetSelectSheet.Gates.First(g => g.Place == stop.To && g.First == from.Id);
        }

        /// <summary>The planets a gate lists; one none of whose places is in the game's DATA is left out.</summary>
        public static List<Planet> PlanetsOf(Gate gate) => PlanetSelectSheet.Planets.Where(p => gate.Planets.Contains(p.Id) && StopsOf(p.Id).Count > 0).ToList();

        const uint Push = 0x02, PushFloat = 0x03, Equal = 0x12, Copy = 0x1A, Drop = 0x1B, Jump = 0x2C, JumpIfZero = 0x2D, Call = 0x4C, Frame = 0x55, Wait = 0x56, Syscall = 0x61, Return = 0x00;
        const uint PlayerDisable = 137, PlayerEnable = 138, SelectCustom = 124, PlayRtm = 242, FadeOut = 233, PlayerOff = 263, PlayerOn = 264, ChangeQuest = 270, Start = 356, End = 357, Again = 358;
        /// <summary>The second window's place and size as Sega's scripts give them (cw_LC_Select_Holtes: 0.08, 0.25, 217, 1, 0.08, 0.32).</summary>
        static readonly float[] Window = { 0.08f, 0.25f, 0.08f, 0.32f };
        const uint WindowWidth = 217, WindowLine = 1;
        const uint EndWait = 15;      // frames between the pick and the screen's end, as Sega's script

        sealed class Code
        {
            readonly Routine r = new Routine { Words = new List<uint>() };
            readonly Dictionary<string, int> labels = new Dictionary<string, int>();
            readonly List<KeyValuePair<int, string>> jumps = new List<KeyValuePair<int, string>>();
            public void Add(params uint[] w) => r.Words.AddRange(w);
            public void Sys(uint call) => Add(Syscall, call);
            public void Label(string name) => labels[name] = r.Words.Count;
            public void To(uint op, string label) { Add(op); jumps.Add(new KeyValuePair<int, string>(r.Words.Count, label)); Add(0); }
            public void ByName(string routine) { Add(Call); r.Links.Add(new KeyValuePair<int, string>(r.Words.Count, routine)); Add(0xFFFFFFFF); }
            /// <summary>The value on the stack is n: it goes, and on to label; else it stays for the next question.</summary>
            public void If(int n, string label) { string next = "after" + r.Words.Count; Add(Copy, Push, (uint)n, Equal); To(JumpIfZero, next); Add(Drop); To(Jump, label); Label(next); }
            public Routine Finish() { foreach (var j in jumps) r.Words[j.Key] = (uint)(labels[j.Value] - (j.Key + 1)); return r; }
        }

        public static Zones.Map MapOf(string id) => Zones.Maps.First(m => m.Id == id);

        static uint Bits(float f) => BitConverter.ToUInt32(BitConverter.GetBytes(f), 0);

        /// <summary>EVENT.entr_unit0900 for somebody who came through gate, without its last return; its lines go into texts.</summary>
        public static Routine Script(Gate gate, List<string> texts)
        {
            uint Text(string t) { int i = texts.IndexOf(t); if (i < 0) { texts.Add(t); i = texts.Count - 1; } return (uint)i; }
            var c = new Code();
            var planets = PlanetsOf(gate);
            c.Sys(TalkScript.PadOff); c.Sys(PlayerOff); c.Sys(PlayerDisable);
            for (int n = 0; n < 4; n++) { var p = planets.FirstOrDefault(x => x.Number == n); c.Add(Push, p == null ? 0u : p.Id == gate.First ? 2u : 1u); }
            c.Sys(Start); c.Add(Wait);
            c.Label("picked");
            foreach (var p in planets) c.If(p.Number, p.Id);
            c.Add(Drop);
            Leave(c, MapOf(gate.Place), BackEntry, 0);
            foreach (var p in planets)
            {
                var stops = StopsOf(p.Id);
                c.Label(p.Id);
                if (stops.Count > 1 || PlanetSelectSheet.Places)      // in the order the game takes them off: how many, the title, the lines from the first
                {
                    c.Add(Push, Text(PlanetSelectSheet.Cancel));
                    foreach (var s in Enumerable.Reverse(stops)) c.Add(Push, Text(s.Name));
                    c.Add(Push, Text(p.Title), Push, (uint)stops.Count + 1, Push, 0, PushFloat, Bits(Window[0]), PushFloat, Bits(Window[1]), Push, WindowWidth, Push, WindowLine, PushFloat, Bits(Window[2]), PushFloat, Bits(Window[3]));
                    c.Sys(SelectCustom); c.Add(Wait);
                    for (int i = 0; i < stops.Count; i++) c.If(i, stops[i].Id);
                    c.Add(Drop); c.Sys(Again); c.Add(Wait); c.To(Jump, "picked");
                }
                foreach (var s in stops)
                {
                    c.Label(s.Id);
                    bool flies = PlanetSelectSheet.Movies && p.Movie > 0 && gate.First != "colony" && ZoneFiles.SceneInGame(p.Movie);      // only from the Colony, as Sega's cw_Lobbycounter_Play_RTM
                    Leave(c, MapOf(s.To), EntryOf(s), flies ? p.Movie : 0);
                }
            }
            c.Label("gone");
            c.Add(Push, 0); c.Sys(FadeOut); c.Sys(PlayerEnable); c.Sys(PlayerOn); c.Sys(TalkScript.PadOn);
            return c.Finish();
        }

        /// <summary>The screen closes, the shuttle flies, and the game asks for the place, again every frame until it could ask (822F75C0 puts 0 when a trip is already on its way).</summary>
        static void Leave(Code c, Zones.Map to, int entry, int movie)
        {
            c.Add(Push, EndWait); c.ByName(ZoneFiles.WaitRoutine);
            c.Sys(End);
            if (movie > 0) { c.Add(Push, 0); c.Sys(FadeOut); c.Add(Push, (uint)movie, Push, 1); c.Sys(PlayRtm); c.Add(Wait); }
            c.Label("ask" + entry);
            c.Add(Push, (uint)to.Quest, Push, (uint)to.Zone, Push, (uint)to.MapId, Push, (uint)entry); c.Sys(ChangeQuest);
            c.To(JumpIfZero, "again" + entry);
            c.To(Jump, "gone");
            c.Label("again" + entry); c.Add(Frame); c.To(Jump, "ask" + entry);
        }
    }
}
