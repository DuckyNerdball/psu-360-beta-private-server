using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// How each mission is rated at its end, its own time with it, as Sega's quest file says (sheets/mission_times.json, made by tools/mission_times.py; added 2026-12-27).
    /// The game's own program does the same offline (823E4E58; points 823E4DC0, rank 823E3EA8, the share of the time a player was there 823E4968). A mission without a row,
    /// one made by a player, keeps the one rule for all (Loot.ScoreFor), and so does every mission with the sheet's on: false. Clad 6's have the PSP disc's (InfinityRanks).
    /// </summary>
    public static class MissionTimes
    {
        public sealed class Line { public string Label, Kind; public int Most, Least, Each; public int[] Of; }
        /// <summary>From, To: the blocks that start and stop the clock, from 1. Fight: the first blow starts it, not the arrival. Flag: the story script's flag that does, 0 none. OurSeconds: where Sega's rating has no time.</summary>
        public sealed class Row { public string Mission; public bool Sega, NoTime, Fight; public int From, To, Flag, OurSeconds; public int[] Bands; public Line[] Lines; }

        static readonly Dictionary<string, Row> Rows = MissionTimeRows.Rows.GroupBy(r => r.Mission).ToDictionary(g => g.Key, g => g.First());
        static readonly string[] Letters = { "C", "B", "A", "S" };

        public static Row Of(Counters.Mission m) => MissionTimeRows.On && m?.Group != null && Rows.TryGetValue(m.Group, out var r) ? r : null;

        /// <summary>The lines a mission is rated by. SEED cores to purify count only where the mission has as many flowers as Sega's; until then the knockouts stand for them.</summary>
        static List<Line> Lines(Row r, int flowers)
        {
            var lines = r.Lines.Select(l => l.Kind != "purified" || flowers >= l.Of[0] ? l : new Line { Label = "Party incapacitations", Kind = "incapacitated", Most = l.Most, Least = -600, Each = -300, Of = new[] { 0 } }).ToList();
            if (r.NoTime && MissionTimeRows.OurTimes) lines.Add(new Line { Label = "Clear Time", Kind = "time", Most = 0, Least = -600, Each = -1, Of = new[] { r.OurSeconds } });      // ours: a point off for each second over
            return lines;
        }

        /// <summary>The SEED flowers in a mission's blocks (MissionSets).</summary>
        public static int Flowers(int quest) => ZoneFiles.MapsOf(quest).Sum(m => MissionSets.At(m.Id)?.Objects.Count(o => o.Type == Servers.Lobby.SeedFlower) ?? 0);

        /// <summary>The result window's labels for a mission; null: mission_score's.</summary>
        public static IEnumerable<string> Labels(Counters.Mission m) => Of(m) is Row r ? Lines(r, Flowers(m.Quest)).Select(l => l.Label) : null;

        /// <summary>The time to beat for full points at a rank, in seconds; 0: none.</summary>
        public static int Target(Row r, int rank)
        {
            var l = Lines(r, 0).FirstOrDefault(x => x.Kind == "time" || x.Kind == "left");
            return l == null ? 0 : l.Kind == "left" ? At(l, rank) - Window(l, rank) : At(l, rank);
        }

        static int At(Line l, int rank) => l.Of[Math.Max(0, Math.Min(rank, l.Of.Length - 1))];
        static int Window(Line l, int rank) => At(l, rank) * Math.Max(l.Each, 1) / 100;

        /// <summary>
        /// A line's points: most - (of - done) x each, never under the fewest or over the most (823E4DC0). A time limit gives full points while each percent of it is left, then
        /// less, down to the fewest as it runs out; that case is Portable 2 Infinity's (08809014): the beta's program does not know it and would pay for being slow.
        /// </summary>
        public static int Points(Line l, int of, int done)
        {
            int points = l.Most - (of - done) * l.Each, window = of * Math.Max(l.Each, 1) / 100;
            if (l.Kind == "left" && window > 0) points = l.Least + (l.Most - l.Least) * (of - done) / window;
            return Math.Max(l.Least, Math.Min(l.Most, points));
        }

        /// <summary>The rating of one player. rank: the mission's, 0 C to 4 S2. seconds: what the clock says. there: how long of it this player was in the mission.</summary>
        public static Loot.Score Rate(Row r, int rank, double seconds, double there, int defeated, int creatures, int knockouts, int purified, int flowers)
        {
            var s = new Loot.Score();
            foreach (var l in Lines(r, flowers))
            {
                int of = At(l, rank), done = l.Kind == "defeated" ? defeated : l.Kind == "purified" ? purified : l.Kind == "incapacitated" ? knockouts : (int)Math.Max(0, seconds);
                if (l.Kind == "defeated") { of = of > 0 ? Math.Min(of, creatures) : creatures; done = Math.Min(done, of); }      // ours may hold fewer than Sega's: nobody loses points for creatures that aren't there
                s.Lines.Add(new Loot.ScoreLine { Label = l.Label, Mode = l.Kind == "time" ? 0 : l.Kind == "left" ? 1 : l.Kind == "defeated" ? 2 : l.Kind == "purified" ? 6 : 3, Total = of, Count = done, Points = Points(l, of, done) });
            }
            s.Party = Math.Max(0, s.Lines.Sum(l => l.Points));      // the window counts up to it
            s.TimePercent = seconds <= 0 || seconds - there <= MissionTimeRows.LateSeconds ? 100 : (int)Math.Max(0, Math.Min(100, there / seconds * 100));
            s.Individual = s.Party * s.TimePercent / 100;
            int at = 0;
            while (at < 3 && s.Individual > r.Bands[at]) at++;
            s.Rank = Zones.RankTimes.FirstOrDefault(x => x.Rank == Letters[at]) ?? Zones.RankTimes.Last();
            return s;
        }
    }
}
