using System;
using System.Linq;
using PsuServer.Data;
using PsuServer.Generated;

namespace PsuServer.Servers
{
    /// <summary>The weekly jobs in the game (added 2026-12-30; WeeklyJobs.cs has the rules): who broke a rock, what the person answers, the chat bubble above them.</summary>
    public sealed partial class Lobby
    {
        const int MarkAgainMs = 2000;      // the flag goes a second time, should the place not have been ready for the first

        /// <summary>
        /// A box is broken. It counts for the one who struck it; for what a computer partner or a mag breaks, for the player they go with, whose game told of the hit (s). Creatures and traps nobody laid break for no one.
        /// </summary>
        void RockBroken(Session by, Session s, Zones.Box box)
        {
            if (!WeeklyJobs.On || by == null || map.Kind != ZoneFiles.MissionKind || !WeeklyJobs.IsRock(map.File, box.Model)) return;
            bool here;
            lock (gate) here = players.Contains(by);
            var who = here ? by : s;
            var c = who.Character;
            if (c == null) return;
            foreach (var row in WeeklyJobRows.Rows)
            {
                int n = WeeklyJobs.Broke(c, row);
                if (n == 0) continue;
                storage.Save(who.Account);
                SendQuests(who, false, false);
                Log.Info("weekly job: " + c.Name + " broke " + box.Id + ", " + n + " of " + row.Goal);
                if (!row.TellAt.Contains(n)) continue;
                Say(who, row.Line.Replace("{done}", n.ToString()).Replace("{all}", row.Goal.ToString()));
                if (n == row.Goal) Say(who, row.DoneLine);
            }
        }

        bool IsHere(WeeklyJobRows.Row row) => Counters.TalkNpcs.Any(n => n.Id == row.Npc && n.Place == map.Id);
        bool JobMarked(Session s) => WeeklyJobs.On && s.Character != null && WeeklyJobRows.Rows.Any(r => IsHere(r) && WeeklyJobs.Marked(s.Character, r));

        /// <summary>Their game has loaded the place: the chat bubble above whoever has a job to give, for this player alone (tools/npc_mark_patch.py; a game without the patch shows nothing).</summary>
        public void JobMarks(Session s)
        {
            if (!JobMarked(s)) return;
            uint area = s.AreaNb;
            s.Conn.Send(ObjectStateBReply.Build(s.Lid, s.Gid, WeeklyJobRows.MarkFlag, FlagOn));
            Guarded.After(MarkAgainMs, "the chat bubble above a person", () => { if (s.Lobby == this && s.AreaNb == area && JobMarked(s)) s.Conn.Send(ObjectStateBReply.Build(s.Lid, s.Gid, WeeklyJobRows.MarkFlag, FlagOn)); });
        }

        /// <summary>What the person's script asks (0D04): how the job stands, which hands over the pay when it is due; to take it; that they are talked to; the numbers for their words.</summary>
        public int JobAnswer(Session s, int value)
        {
            var c = s.Character;
            var row = WeeklyJobs.On && value >= 0 ? WeeklyJobRows.Rows.FirstOrDefault(r => r.Number == value / WeeklyJobs.PerJob) : null;
            if (c == null || row == null || !IsHere(row)) return WeeklyJobs.NoAnswer;
            var note = WeeklyJobs.NoteOf(c, row);
            switch (value % WeeklyJobs.PerJob)
            {
                case WeeklyJobs.AskMet:
                    if (note.Met && note.MetWeek >= WeeklyJobs.ThisWeek) return 0;
                    note.Met = true;
                    note.MetWeek = WeeklyJobs.ThisWeek;
                    storage.Save(s.Account);
                    s.Conn.Send(ObjectStateBReply.Build(s.Lid, s.Gid, WeeklyJobRows.MarkFlag, FlagOff));
                    return 0;
                case WeeklyJobs.AskTold: QuestAccepted(s, row.Id); return 0;
                case WeeklyJobs.AskBroken: return note.Broken;
                case WeeklyJobs.AskLeft: return Math.Max(0, row.Goal - note.Broken);
                case WeeklyJobs.AskTake:
                    if (note.Owed != 0 || note.Week != 0) return WeeklyJobs.NoAnswer;
                    note.Broken = 0;
                    note.Week = WeeklyJobs.ThisWeek;
                    storage.Save(s.Account);
                    s.QuestsHeld = DateTime.UtcNow.AddMinutes(1);      // until she has said her words and the announcement is gone
                    Log.Info("weekly job: " + c.Name + " took " + row.Id + " for the week of " + note.Week);
                    return WeeklyJobs.Working;
                case WeeklyJobs.AskState:
                    if (note.Owed == 0) return note.Week == 0 ? WeeklyJobs.Offer : note.Broken < row.Goal ? WeeklyJobs.Working : WeeklyJobs.Rest;
                    if (!GivePay(s, row)) { Log.Info("weekly job: " + c.Name + "'s bag is full, the pay waits"); return WeeklyJobs.Full; }
                    bool late = note.Week == 0;
                    note.Owed = 0;
                    storage.Save(s.Account);
                    SendQuests(s, false, false);
                    Log.Info("weekly job: " + c.Name + " got " + row.PayName + " x" + row.PayCount + " for " + row.Id + (late ? ", late" : ""));
                    return late ? WeeklyJobs.PaidLate : WeeklyJobs.Paid;
                default: return WeeklyJobs.NoAnswer;
            }
        }

        /// <summary>The whole pay or nothing: onto the stack they have, else a place of its own.</summary>
        bool GivePay(Session s, WeeklyJobRows.Row row)
        {
            var bag = s.Character.Items.Now;
            var stack = bag.FirstOrDefault(i => (uint)i.Code == row.PayItem);
            if (bag.Length >= BagFile.MaxItems && (stack == null || stack.Count + row.PayCount > BagFile.StackMax(row.PayItem))) return false;
            for (int i = 0; i < row.PayCount; i++) if (!GivePrize(s, row.PayItem, row.PayName)) return i > 0;
            return true;
        }
    }
}
