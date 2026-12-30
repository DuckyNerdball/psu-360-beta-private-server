using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Data;
using PsuServer.Generated;

namespace PsuServer.Servers
{
    /// <summary>
    /// A race in a block (Data/Races.cs; added 2026-12-28, Panther Blitz). The start fence waits for the party, the trial starts for all at once (0C09 phase 0: the game says so itself and starts its
    /// stopwatch), each player's way over the lines is timed here from what their game says of their place, and each has their own result a moment after their own finish: nobody waits for anybody.
    /// Who leaves, is cut off or never comes is simply not in it any more. On foot counts as on a board, so nobody without one is stuck.
    /// </summary>
    public sealed partial class Lobby
    {
        const byte PhaseStarted = 0;
        const float RaceJump = 600;      // units between two words of one's place: farther is no way ridden (a warp, a board that went back)
        const int RaceLookMs = 2000, RaceStartMs = 1500, RaceResultMs = 6000, RaceNewsKept = 8;

        sealed class Racer
        {
            public Session S; public float X, Z; public DateTime At; public int Next = 1, Lap = 1; public double SectionFrom, LapFrom, Total; public bool Finished;
            public readonly List<double> Laps = new List<double>(); public readonly Dictionary<int, double> Before = new Dictionary<int, double>(); public readonly Queue<int> News = new Queue<int>();
        }
        readonly Dictionary<Session, Racer> racers = new Dictionary<Session, Racer>();      // all under gate
        DateTime raceFrom;      // when the trial started; default: not yet
        bool raceCalled, raceOver;
        readonly List<double> firstAtLap = new List<double>();      // when the first one ended lap 1, 2...
        int raceFinishers;

        Races.Race Race => Races.At(MissionLayouts.Home(map).Id);

        /// <summary>The player's game has loaded the block and stands in it.</summary>
        void RaceArrives(Session s)
        {
            var race = Race;
            if (race == null || s.Character == null) return;
            bool started, first;
            lock (gate)
            {
                if (!players.Contains(s) || racers.ContainsKey(s)) return;
                first = racers.Count == 0;
                racers[s] = new Racer { S = s, X = s.Character.X, Z = s.Character.Z, At = DateTime.UtcNow };
                started = raceFrom != default(DateTime);
                if (started) racers[s].SectionFrom = racers[s].LapFrom = 0;
            }
            if (started) { RaceClock(s); return; }      // late: the fence is open already, their time runs since the start
            Tell(s, Races.Pack(Races.News.Waiting));
            RaceReady(s);
            if (!first) return;
            Guarded.After(race.Wait * 1000, "the start fence of " + map.Name + " opens", () => StartRace("waited long enough"));
            RaceLooks();
        }

        /// <summary>Every two seconds until it starts: somebody on the way may have given up or lost the line without ever being here.</summary>
        void RaceLooks() => Guarded.After(RaceLookMs, "who is still coming to " + map.Name, () =>
        {
            Session one;
            lock (gate) { if (raceCalled) return; one = racers.Keys.FirstOrDefault(); }
            if (one == null) return;      // all gone: the next one to come looks again
            RaceReady(one);
            RaceLooks();
        });

        /// <summary>Whether everybody of the party who is on the way here has come; then the start.</summary>
        void RaceReady(Session s)
        {
            var expected = Party.Of(s).Where(o => o.Instance == s.Instance && o.Mission != null && !o.Ended).ToList();
            lock (gate)
            {
                if (raceCalled || racers.Count == 0 || expected.Any(o => !racers.ContainsKey(o))) return;
                raceCalled = true;
            }
            Guarded.After(RaceStartMs, "the race on " + map.Name + " starts", () => StartRace("all are here"));
        }

        void StartRace(string why)
        {
            var race = Race;
            List<Session> all;
            lock (gate)
            {
                if (race == null || raceFrom != default(DateTime) || racers.Count == 0) return;
                raceCalled = true;
                raceFrom = DateTime.UtcNow;
                all = racers.Keys.ToList();
            }
            if (race.Fence >= 0) SetFlag(race.Fence);
            foreach (var o in all) RaceClock(o);
            Log.Info("the race on " + map.Name + " starts with " + all.Count + ": " + why);
            Melty.Pass("race-started");
        }

        /// <summary>The trial has started, so many seconds ago: the game says "Trial start" and shows its stopwatch (82303560).</summary>
        void RaceClock(Session s) => s.Conn.Send(MissionResult.Build(s.Lid, s.Gid, PhaseStarted, 0, (uint)Math.Max(0, (DateTime.UtcNow - raceFrom).TotalSeconds), new byte[MissionResult.RewardSize]));

        static int LapsOf(Races.Race race, Session s) => race.Laps.TryGetValue(s.Mission?.Rank ?? "", out int laps) ? Math.Max(1, laps) : 1;

        public void OnFoot(Session s) { if (Race != null) RaceMoved(s, s.Character.X, s.Character.Z); }

        /// <summary>A player's place as their game says it, on a board or on foot.</summary>
        void RaceMoved(Session s, float x, float z)
        {
            var race = Race;
            if (race == null) return;
            var said = new List<string>();
            bool finished = false, last = false;
            lock (gate)
            {
                if (!racers.TryGetValue(s, out var r)) return;
                var now = DateTime.UtcNow;
                float px = r.X, pz = r.Z;
                var before = r.At;
                r.X = x; r.Z = z; r.At = now;
                if (raceFrom == default(DateTime) || r.Finished || Math.Abs(x - px) + Math.Abs(z - pz) > RaceJump) return;
                double part = Races.Crossed(race.Lines[r.Next % race.Lines.Length], px, pz, x, z);
                if (part < 0) return;
                double t = Math.Max(0, (before - raceFrom).TotalSeconds + part * (now - before).TotalSeconds), took = t - r.SectionFrom;
                int section = r.Next % race.Lines.Length, laps = LapsOf(race, s);
                r.SectionFrom = t;
                // a section against one's own of the lap before, as Sega's
                bool known = r.Before.TryGetValue(section, out double old);
                int apart = known ? (int)took - (int)old : 0;
                r.Before[section] = took;
                var word = Races.Pack(apart < 0 ? Races.News.Faster : apart > 0 ? Races.News.Slower : Races.News.Section, took, Math.Abs(apart));
                r.Next = section + 1;
                if (section != 0) { Tell(r, word); goto told; }
                // the lap line
                r.Laps.Add(t - r.LapFrom);
                r.LapFrom = t;
                int lap = r.Laps.Count;
                if (firstAtLap.Count < lap) firstAtLap.Add(t);
                string lapTime = Clocked(r.Laps[lap - 1]);
                if (lap >= laps)
                {
                    r.Finished = finished = true;
                    r.Total = t;
                    int place = ++raceFinishers;
                    Tell(r, Races.Pack(Races.News.Finish));
                    Tell(r, word);
                    foreach (var o in racers.Values) if (racers.Count > 1) Tell(o, Races.Pack(Races.News.Place, t, place));
                    said.Add("#" + place + " " + s.Character.Name + " " + Clocked(t) + (laps > 1 ? " (" + string.Join(", ", r.Laps.Select(Clocked)) + ")" : ""));
                }
                else
                {
                    r.Lap = lap + 1;
                    if (r.Lap == laps) Tell(r, Races.Pack(Races.News.FinalLap));
                    double behind = t - firstAtLap[lap - 1];
                    if (behind >= 1) Tell(r, Races.Pack(Races.News.Behind, behind));
                    Tell(r, word);
                    Log.Info(s.Character.Name + " ends lap " + lap + "/" + laps + " in " + lapTime);
                }
                last = finished && racers.Values.All(o => o.Finished);
                told:;
            }
            if (!finished) return;
            foreach (var line in said) { foreach (var o in Players) Say(o, line); Log.Info("race on " + map.Name + ": " + line); }
            Guarded.After(RaceResultMs, "the race's result", () => { lock (s) RaceResult(s); });
            if (last) RaceEnds();
            Melty.Pass("race-finished");
        }

        /// <summary>All who are here have finished.</summary>
        void RaceEnds()
        {
            lock (gate)
            {
                if (raceOver || racers.Count == 0 || racers.Values.Any(o => !o.Finished)) return;
                raceOver = true;
                if (raceFinishers > 1) foreach (var o in racers.Values) Tell(o, Races.Pack(Races.News.Over));
            }
        }

        /// <summary>One player's result window, rated by Sega's rule for a time. No points, no Meseta, no things: the prizes come later.</summary>
        void RaceResult(Session s)
        {
            var race = Race;
            double total;
            lock (gate)
            {
                if (race == null || !players.Contains(s) || !racers.TryGetValue(s, out var r) || !r.Finished) return;
                total = r.Total;
            }
            if (s.Character == null) return;
            var score = Races.Rate(race, s.Mission?.Rank, total);
            var same = BagFile.ProgressOf(s.Character);
            s.Conn.Send(MissionResult.Build(s.Lid, s.Gid, PhaseCleared, HasReward, (uint)total, RewardBlock(score, 0, same, same)));
            Log.Info(s.Character.Name + " raced " + s.Mission?.Group + " in " + Clocked(total) + ": " + score.Party + " points, rank " + score.Rank.Rank);
        }

        /// <summary>A player goes. Called inside the lock, the player already out of the list.</summary>
        void RaceLeft(Session s)
        {
            if (!racers.Remove(s) || Race == null) return;
            var left = racers.Keys.FirstOrDefault();
            if (left != null) Guarded.After(0, "a race after somebody left", () => { if (raceFrom == default(DateTime)) RaceReady(left); else RaceEnds(); });
        }

        // ---- news: kept per player until their game's script asks (Races.Script)
        void Tell(Session s, int news) { lock (gate) if (racers.TryGetValue(s, out var r)) Tell(r, news); }
        void Tell(Racer r, int news)
        {
            if (r.News.Count >= RaceNewsKept) r.News.Dequeue();
            r.News.Enqueue(news);
            r.S.Conn.Send(ObjectStateBReply.Build(r.S.Lid, r.S.Gid, Races.NewsFlag, FlagOff));      // off and on for this player alone: their game runs the news routine
            r.S.Conn.Send(ObjectStateBReply.Build(r.S.Lid, r.S.Gid, Races.NewsFlag, FlagOn));
        }

        /// <summary>The script asks: the next piece of news, 0 for none.</summary>
        public int RaceNews(Session s) { lock (gate) return racers.TryGetValue(s, out var r) && r.News.Count > 0 ? r.News.Dequeue() : 0; }
    }
}
