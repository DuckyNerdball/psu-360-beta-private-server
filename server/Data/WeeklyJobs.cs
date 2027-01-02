using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>How a character's job for one person stands (added 2026-12-30). A server from before drops it with the next save.</summary>
    public sealed class JobNote
    {
        public string Job = "";      // weekly_jobs.json id
        public int Week;             // the week it was taken in, by its Monday as yyyymmdd; 0: not hired
        public int Broken;           // rocks so far
        public int Owed;             // the week whose pay waits, 0: none
        public bool Met;             // they have talked to the person once
        public int MetWeek;          // and the last week they did
    }

    /// <summary>
    /// Jobs a townsperson gives out once a week (sheets/weekly_jobs.json; added 2026-12-30: "we want her to be a weekly mission where the goal is to destroy 100 rocks ... she will give you 1 grinder +10"). A week begins on Monday
    /// at 00:00 by this PC's clock. Work that is taken counts for its week and goes with it; pay once earned waits as long as it takes, and before it is fetched there is no new job. Nothing runs by itself: every question and every
    /// rock looks at the week first, so a server that was off over a Monday knows it as well.
    /// </summary>
    public static class WeeklyJobs
    {
        /// <summary>The number under which her script asks (0D04): beside Nanoblast's E0 and Races' E1. The value: the job's number x 16 and what is asked.</summary>
        public const uint AskNumber = 0xE2;
        public const int AskState = 0, AskTake = 1, AskMet = 2, AskBroken = 3, AskLeft = 4, AskTold = 5, PerJob = 16;
        /// <summary>The server's answers to AskState and AskTake; anything else is no answer.</summary>
        public const int Offer = 1, Working = 2, Paid = 3, Full = 4, Rest = 5, PaidLate = 6, NoAnswer = -1;

        static readonly int testWeeks = int.TryParse(Environment.GetEnvironmentVariable("PSU_TEST_WEEKS"), out int w) ? w : 0;      // practice servers only (tools/weeklybot.py): so many weeks later

        public static bool On => WeeklyJobRows.On;
        public static WeeklyJobRows.Row ById(string id) => On ? WeeklyJobRows.Rows.FirstOrDefault(r => r.Id == id) : null;
        public static WeeklyJobRows.Row ByNpc(string npc) => On ? WeeklyJobRows.Rows.FirstOrDefault(r => r.Npc == npc) : null;
        /// <summary>A talking NPC who is only there for a job, while there are none.</summary>
        public static bool Away(string npc) => !On && WeeklyJobRows.Rows.Any(r => r.Npc == npc);
        /// <summary>A person of lobby_objects.json whose talk is a talking NPC's now (talk_npcs.json).</summary>
        public static bool TalksForJob(string lobbyObject) => On && WeeklyJobRows.Rows.Any(r => r.Person == lobbyObject);
        /// <summary>Something that is only ever earned: not sold, not dropped, not put into a room shop.</summary>
        public static bool IsEarned(uint code) => WeeklyJobRows.Rows.Any(r => r.PayItem == code);

        /// <summary>A day's week, by its Monday as yyyymmdd.</summary>
        public static int WeekOf(DateTime day) { var m = day.Date.AddDays(-(((int)day.DayOfWeek + 6) % 7)); return m.Year * 10000 + m.Month * 100 + m.Day; }
        public static int ThisWeek => WeekOf(DateTime.Now.AddDays(7 * testWeeks));

        /// <summary>The note of a job, looked at in this week: work of a week gone by is over. A clock put back changes nothing.</summary>
        public static JobNote NoteOf(Character c, WeeklyJobRows.Row row)
        {
            lock (c.Jobs)
            {
                var n = c.Jobs.FirstOrDefault(x => x.Job == row.Id);
                if (n == null) c.Jobs.Add(n = new JobNote { Job = row.Id });
                if (n.Week != 0 && ThisWeek > n.Week) { n.Week = 0; n.Broken = 0; }
                return n;
            }
        }

        /// <summary>One more rock. The count it makes, or 0 when it is nobody's work.</summary>
        public static int Broke(Character c, WeeklyJobRows.Row row)
        {
            lock (c.Jobs)
            {
                var n = NoteOf(c, row);
                if (n.Week == 0 || n.Broken >= row.Goal) return 0;
                if (++n.Broken == row.Goal) n.Owed = n.Week;
                return n.Broken;
            }
        }

        /// <summary>Whether the chat bubble stands above the person for this character (weekly_jobs mark).</summary>
        public static bool Marked(Character c, WeeklyJobRows.Row row)
        {
            var n = NoteOf(c, row);
            return row.Mark == "first_talk" ? !n.Met : row.Mark == "each_week" && n.MetWeek < ThisWeek;
        }

        static readonly HashSet<string> rocks = new HashSet<string>(WeeklyJobRows.Rocks.Select(r => Kind(r.Key)));
        static readonly HashSet<int> numbers = new HashSet<int>(WeeklyJobRows.Rocks.Where(r => r.Value >= 0).Select(r => r.Value));
        /// <summary>ob_bxb_sn0_gareki01 -> sn0_gareki01: the same thing has another second part in another city's maps.</summary>
        static string Kind(string name) { var p = (name ?? "").Split(new[] { '_' }, 3); return p.Length == 3 ? p[2] : ""; }

        /// <summary>Whether a breakable box looks like a rock on its map: by the name of what the map shows for it, on a server without the game's files by its number.</summary>
        public static bool IsRock(string mapFile, int model)
        {
            string name = BoxModels.NameOf(mapFile, model, out bool read);
            return read ? rocks.Contains(Kind(name)) : numbers.Contains(model);
        }

        /// <summary>What a person says of where many rocks are: each bubble names a mission, and one this server has not got is left out (weekly_jobs tips).</summary>
        public static string[] Tips(string[] pages) => pages.Where((p, i) => i >= WeeklyJobRows.TipsNeed.Length || Counters.Missions.Any(m => (m.Group ?? "").StartsWith(WeeklyJobRows.TipsNeed[i], StringComparison.Ordinal) || (m.Title ?? "").StartsWith(WeeklyJobRows.TipsNeed[i], StringComparison.Ordinal))).ToArray();
    }
}
