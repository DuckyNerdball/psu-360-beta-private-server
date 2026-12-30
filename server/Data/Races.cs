using System;
using System.Collections.Generic;
using System.Linq;

namespace PsuServer.Data
{
    /// <summary>
    /// A block that is a race course (added 2026-12-28, the user: "thats fine with me just set it up"; Panther Blitz, tools/panther_blitz.py). The course stands in the block's database row:
    /// "race": {lines: [{x, z, x2, z2}...] the first is start and lap line, the others follow in the way of travel, laps: {rank: how many}, full: {rank: seconds for all points}, wait: seconds
    /// the fence waits for a party}. A fence of the mission with opensWith "race" is the start fence. server/Servers/LobbyRace.cs runs it.
    /// Sega's, from the videos: the lines, the words, what is counted against what. Ours: how a script brings the words to the screen, and that nobody waits for another's finish.
    /// </summary>
    public static class Races
    {
        public sealed class Line { public float AX, AZ, BX, BZ; }
        public sealed class Race { public Line[] Lines; public Dictionary<string, int> Laps, Full; public int Wait, Fence = -1; }

        static readonly Dictionary<string, Race> races = new Dictionary<string, Race>();      // by place
        public static Race At(string place) { lock (races) return place != null && races.TryGetValue(place, out var r) ? r : null; }
        public static void Set(string place, Race r) { lock (races) if (r != null) races[place] = r; else races.Remove(place); }

        /// <summary>The mission file's root +0x34, bit 11: the game shows its own stopwatch, counting up, from the trial's start (0C09 phase 0) to the result (82303E38, TWindowStopWatch).</summary>
        const uint Stopwatch = 0x800;
        public static uint Options(int quest) => ZoneFiles.MapsOf(quest).Any(m => At(m.Id) != null) ? Stopwatch : 0;

        public static bool Is(Generated.Counters.Mission m) => m != null && Options(m.Quest) != 0;
        /// <summary>The result window's labels of a race; null: it is none.</summary>
        public static IEnumerable<string> Labels(Generated.Counters.Mission m) => Is(m) ? new[] { "Final Time" } : null;

        public static Race Read(Dictionary<string, object> d, Func<Dictionary<string, object>, string, float> number, int block)
        {
            if (d == null) return null;
            Dictionary<string, int> PerRank(string key) => d.TryGetValue(key, out var v) && v is Dictionary<string, object> m ? m.ToDictionary(x => x.Key, x => Convert.ToInt32(x.Value)) : new Dictionary<string, int>();
            var lines = (d.TryGetValue("lines", out var l) ? l as List<object> : null)?.OfType<Dictionary<string, object>>().Select(x => new Line { AX = number(x, "x"), AZ = number(x, "z"), BX = number(x, "x2"), BZ = number(x, "z2") }).ToArray();
            if (lines == null || lines.Length < 2) throw new Exception("block " + block + ": a race needs its lap line and one more");
            return new Race { Lines = lines, Laps = PerRank("laps"), Full = PerRank("full"), Wait = Math.Max(1, (int)number(d, "wait")) };
        }

        /// <summary>
        /// What share of the way from (px, pz) to (x, z) lies before the line, or -1: not crossed.
        /// </summary>
        public static double Crossed(Line l, double px, double pz, double x, double z)
        {
            double dx = x - px, dz = z - pz, ex = l.BX - l.AX, ez = l.BZ - l.AZ, det = dx * ez - dz * ex;
            if (Math.Abs(det) < 1e-9) return -1;
            double along = ((l.AX - px) * ez - (l.AZ - pz) * ex) / det, on = ((l.AX - px) * dz - (l.AZ - pz) * dx) / det;
            return along >= 0 && along <= 1 && on >= 0 && on <= 1 ? along : -1;
        }

        // ---- the words on the screen. Sega's race had them in the message band; the beta's mes.telop (syscall 130, 822F1838) is that band, and only a script reaches it. The server turns
        // the news flag on for one player; the game runs EVENT.unit<map>_flag250_on, which asks for the player's news (0D04) until there are none.
        public const int NewsFlag = 250;
        public const uint AskNumber = 0xE1;      // beside Nanoblast's E0
        public enum News { None, Section, Faster, Slower, Behind, FinalLap, Finish, Over, Waiting, Place }
        const int NumberBits = 13, MostNumber = (1 << NumberBits) - 1;
        /// <summary>One piece of news as the number a script can be given: what, then two times of up to 99:59.</summary>
        public static int Pack(News what, double first = 0, double second = 0) => (int)what | Clip(first) << 4 | Clip(second) << 4 + NumberBits;
        static int Clip(double seconds) => (int)Math.Max(0, Math.Min(5999, Math.Floor(seconds)));

        const uint Push = 0x02, Divide = 0x07, Mod = 0x08, ShiftRight = 0x0A, And = 0x0B, Equal = 0x12, More = 0x15, Dup = 0x1A, Drop = 0x1B, Swap = 0x1C, Over_ = 0x1D, Jump = 0x2C, JumpIfZero = 0x2D, CallAndGoOn = 0x4C, Wait = 0x56, CallByName = 0x60, Syscall = 0x61, Return = 0;
        const int Telop = 130, FramesEach = 90;
        const string N = "\uF600", White = "\uF800", Quick = "\uF806", Slow = "\uF803";

        static string Clock(int at) => string.Concat((char)(0xF600 + at), (char)(0xF601 + at), ":", (char)(0xF602 + at), (char)(0xF603 + at));
        static readonly Dictionary<News, (string Text, int Times)> Words = new Dictionary<News, (string, int)>
        {
            { News.Section, (Clock(0) + "[" + Clock(4) + "]", 2) },
            { News.Faster, (Clock(0) + "[" + Quick + "-" + Clock(4) + White + "]", 2) },
            { News.Slower, (Clock(0) + "[" + Slow + "+" + Clock(4) + White + "]", 2) },
            { News.Behind, ("Time difference from 1st place |" + Clock(0), 1) },
            { News.FinalLap, ("FINAL LAP!", 0) },
            { News.Finish, ("FINISH!", 0) },
            { News.Over, ("The race is now over.", 0) },
            { News.Waiting, ("Awaiting arrival of all party", 0) },
            { News.Place, ("#" + (char)0xF604 + " " + Clock(0), 1) },      // the place is the second number
        };

        public static string EventName(int map) => "EVENT.unit" + map.ToString("0000") + "_flag" + NewsFlag.ToString("000") + "_on";

        /// <summary>The news routine: ask, take the number apart into digits (the last first, the number itself always on top), show the words, wait, ask again.</summary>
        public static CasinoScript.Routine Script(List<string> texts, string askServer, string waitFrames)
        {
            var w = new List<uint>(); var links = new List<KeyValuePair<int, string>>(); var labels = new Dictionary<string, int>(); var jumps = new List<(int, string)>();
            void Num(int n) { w.Add(Push); w.Add((uint)n); }
            void To(uint op, string label) { w.Add(op); jumps.Add((w.Count, label)); w.Add(0); }
            void Digit(int shift, int first, int divide, int mod) { w.Add(Dup); Num(shift); w.Add(ShiftRight); Num(MostNumber); w.Add(And); if (first > 0) { Num(first); w.Add(Mod); } Num(divide); w.Add(Divide); Num(mod); w.Add(Mod); w.Add(Swap); }
            void Time(int shift) { Digit(shift, 60, 1, 10); Digit(shift, 60, 10, 10); Digit(shift, 0, 60, 10); Digit(shift, 0, 600, 10); }
            labels["ask"] = 0;
            Num((int)AskNumber); Num(0); w.Add(CallByName); links.Add(new KeyValuePair<int, string>(w.Count, askServer)); w.Add(0xFFFFFFFF); w.Add(Wait);
            w.Add(Dup); Num(0); w.Add(More); To(JumpIfZero, "end");
            foreach (var kv in Words)
            {
                string next = "not" + kv.Key;
                w.Add(Dup); Num(15); w.Add(And); Num((int)kv.Key); w.Add(Equal); To(JumpIfZero, next);
                int at = texts.IndexOf(kv.Value.Text); if (at < 0) { at = texts.Count; texts.Add(kv.Value.Text); }
                int numbers = kv.Value.Times * 4;
                if (kv.Key == News.Place) { Digit(4 + NumberBits, 0, 1, 10); numbers++; }
                if (kv.Value.Times == 2) Time(4 + NumberBits);
                if (kv.Value.Times >= 1) Time(4);
                w.Add(Drop);
                Num(numbers); Num(0); Num(0); Num(at); Num(0); w.Add(Syscall); w.Add(Telop);      // how many numbers, floats and texts, the text (822ED348), and 0 as the band's own messages have it
                Num(FramesEach); w.Add(CallAndGoOn); links.Add(new KeyValuePair<int, string>(w.Count, waitFrames)); w.Add(0xFFFFFFFF);
                To(Jump, "ask");
                labels[next] = w.Count;
            }
            labels["end"] = w.Count;
            w.Add(Drop); w.Add(Return);
            foreach (var (at, label) in jumps) w[at] = (uint)(labels[label] - (at + 1));
            return new CasinoScript.Routine { Words = w, Links = links };
        }

        /// <summary>
        /// A finished race's rating, by Sega's own rule for a time (823E4DC0): 1000 points, 10 less for each second over the time, as the video's 930 for 1:07 says (a minute for one lap), and its
        /// usual ranks (up to 399 C, 699 B, 999 A). The time for three laps is ours: three minutes.
        /// </summary>
        public static Loot.Score Rate(Race r, string rank, double seconds)
        {
            const int Most = 1000, Each = -10;
            int full = r.Full.TryGetValue(rank ?? "", out int f) ? f : 60 * Math.Max(1, r.Laps.TryGetValue(rank ?? "", out int laps) ? laps : 1);
            var line = new MissionTimes.Line { Kind = "time", Most = Most, Least = 0, Each = Each };
            int points = MissionTimes.Points(line, full, (int)seconds);
            string letter = points <= 399 ? "C" : points <= 699 ? "B" : points <= 999 ? "A" : "S";
            return new Loot.Score { Lines = { new Loot.ScoreLine { Label = "Final Time", Mode = 0, Total = full, Count = (int)seconds, Points = points } }, Party = points, TimePercent = 100, Individual = points,
                Rank = Generated.Zones.RankTimes.FirstOrDefault(x => x.Rank == letter) ?? Generated.Zones.RankTimes.Last() };
        }
    }
}
