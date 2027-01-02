using System;
using System.Linq;
using PsuServer.Data;
using PsuServer.Generated;

namespace PsuServer.Servers
{
    /// <summary>
    /// The list of active quests on the screen (added 2026-12-30; QuestList.cs). It goes out once when a place has been loaded, for the game may have been elsewhere meanwhile, and otherwise only when something in it is another: no clock runs
    /// but the one for Monday. The announcement is SEGA's own message for a server's words (S2C 0228, 8220B568), kind 0: the window the game has for 'You have invited ... to join your party.', which goes by itself after three seconds.
    /// </summary>
    public sealed partial class Lobby
    {
        const uint AnnounceStays = 2;      // how much it matters: 2 is what the game takes at least for a server's words (8220B568), a lesser message waits for none
        const int AfterTalkMs = 350, MondaySlackMs = 5000;

        /// <summary>Their game has loaded the place: the list as it is, or none.</summary>
        public void QuestsArrive(Session s)
        {
            if (!QuestListRows.On || s.Character == null) return;
            s.QuestsHeld = default(DateTime);
            SendQuests(s, false, true);
            // the week ends while they stand somewhere: what is over goes from the list by itself
            var monday = DateTime.Today.AddDays(7 - ((int)DateTime.Today.DayOfWeek + 6) % 7);
            if (s.QuestsMonday == monday) return;
            s.QuestsMonday = monday;
            Guarded.After((int)Math.Min(int.MaxValue, (monday - DateTime.Now).TotalMilliseconds + MondaySlackMs), "a new week for the quests", () => s.Lobby?.SendQuests(s, false, false));
        }

        /// <summary>Something counted, was taken or paid: the list again, if it is another now.</summary>
        void SendQuests(Session s, bool slides, bool anyway)
        {
            if (!QuestListRows.On || s.Character == null || DateTime.UtcNow < s.QuestsHeld) return;      // held: the announcement comes first
            var lines = QuestList.For(s.Character);
            string now = string.Join("\n", lines.Select(l => l.Words + "\t" + l.Number));
            if (!anyway && now == s.QuestsShown) return;
            bool first = string.IsNullOrEmpty(s.QuestsShown);
            s.QuestsShown = now;
            s.Conn.Send(QuestList.Message(s.Lid, s.Gid, lines, slides || first && !anyway));
        }

        /// <summary>A quest is taken and the talk is over: the game's own announcement, and when that is gone, the list.</summary>
        void QuestAccepted(Session s, string id)
        {
            var row = QuestList.Row(id);
            if (row == null) return;
            uint area = s.AreaNb;
            s.QuestsHeld = DateTime.UtcNow.AddMilliseconds(AfterTalkMs + QuestListRows.AnnounceMs);
            Guarded.After(AfterTalkMs, "a quest's announcement", () => s.Conn.Send(Announcement.Build(s.Lid, s.Gid, QuestListRows.AnnounceKind, AnnounceStays, row.Accepted)));
            Guarded.After(AfterTalkMs + QuestListRows.AnnounceMs + 50, "the list of quests", () => { if (s.Lobby == this && s.AreaNb == area) SendQuests(s, true, false); });
        }

        /// <summary>The player's own switch, "/quests" in the chat; kept with the character.</summary>
        public void HideQuests(Session s)
        {
            if (!QuestListRows.On || s.Character == null) return;
            s.Character.QuestsHidden = !s.Character.QuestsHidden;
            storage.Save(s.Account);
            Say(s, s.Character.QuestsHidden ? "Your quest list is hidden. Write /quests to see it again." : "Your quest list is shown again.");
            s.QuestsHeld = default(DateTime);
            SendQuests(s, true, true);
        }
    }
}
