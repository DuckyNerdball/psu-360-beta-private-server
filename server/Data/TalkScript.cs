using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Generated;
using MagTalk_ = PsuServer.Generated.MagTalk;

namespace PsuServer.Data
{
    /// <summary>
    /// The talk event of a person you talk to (sheets/talk_npcs.json, talk_menus.json), as TSB2 words for the game's script interpreter
    /// (TQuestScript, vtable 8202CE44, runs 825A5C58: the opcodes are EGS's, the beta's own mnemonics at 82763478: 02 push, 03 push float,
    /// 12 ==, 1B drop, 1D over, 2C jump, 2D jump if zero (both: operand words from after the operand), 61 syscall, 56 wait, 00 return).
    /// 56 suspends the script (825A3A50 with wait 1) until no window is open; the script manager (822EC9A8) first pushes the pick of a closed
    /// choice window. Syscalls (table 82741710, numbered from 100, as EGS's lexer): 102 mes.fukidasi_npc, 121 mes.select_win_b,
    /// 150 player.get_my_id, 151 player.set_pos (822F67C8: pops angle in degrees, z, y, x, then the player), 158/159 player.pad_off/on, 324 npc.talk_on, 343 npc.coli_end.
    /// </summary>
    public static class TalkScript
    {
        public const int Bubble = 102, Choose = 121, MyId = 150, SetPos = 151, PadOff = 158, PadOn = 159, TalkOn = 324, TalkEnd = 343;
        const uint CallByName = 0x60;
        const string AskServer = "q.work.partyworknum_set";      // push a number, push a value: 0D04, and the server's answer is on the stack (822F74A8)
        const uint Push = 0x02, PushFloat = 0x03, Equal = 0x12, Drop = 0x1B, Over = 0x1D, Jump = 0x2C, JumpIfZero = 0x2D, Wait = 0x56, Syscall = 0x61, Return = 0x00;
        const float BubbleWidth = 0.6f, BubbleHeight = 0.3f;        // the most of the screen a bubble may take (EGS pushes 0.5, 0.25)

        /// <summary>The GUARDIANS section a counter door opens (guardians_counter.json door), or null for an ordinary counter door.</summary>
        public static string SectionOf(Zones.Door door) => door == null ? null : Counters.Guardians.FirstOrDefault(g => g.Kind == "section" && g.Door == door.Id)?.Id;

        sealed class Code
        {
            public readonly List<uint> Words = new List<uint>();
            public readonly List<KeyValuePair<int, string>> Links = new List<KeyValuePair<int, string>>();
            /// <summary>One of the game's own routines by its name, and the wait for what it leaves on the stack (added 2026-12-27; as the casino's scripts do).</summary>
            public void Call(string routine) { Words.Add(CallByName); Links.Add(new KeyValuePair<int, string>(Words.Count, routine)); Words.Add(0xFFFFFFFF); Words.Add(Wait); }
            readonly Dictionary<string, int> labels = new Dictionary<string, int>();
            readonly List<(int At, string Label)> jumps = new List<(int, string)>();
            public void Add(params uint[] w) { Words.AddRange(w); }
            public void Label(string name) { labels[name] = Words.Count; }
            public void JumpTo(uint op, string label) { Words.Add(op); jumps.Add((Words.Count, label)); Words.Add(0); }
            public List<uint> Finish()
            {
                foreach (var (at, label) in jumps) Words[at] = (uint)(labels[label] - (at + 1));
                return Words;
            }
        }

        /// <summary>The words of EVENT.coli_unit&lt;map&gt;_npc&lt;talk&gt;: greeting, the menus, then the talk ends.</summary>
        public static List<uint> Talk(Counters.TalkNpc npc, Zones.Map map, List<string> texts, out List<KeyValuePair<int, string>> links)
        {
            int Text(string s) { int i = texts.IndexOf(s); if (i < 0) { texts.Add(s); i = texts.Count - 1; } return i; }
            var c = new Code();
            void Say(string line) => Words(line, 0);
            void Words(string line, uint numbers) => c.Add(Push, numbers, Push, 0, Push, 0, Push, (uint)Text(line), PushFloat, Bits(BubbleWidth), PushFloat, Bits(BubbleHeight), Push, (uint)npc.Talk, Syscall, Bubble, Wait);
            void End(bool andReturn = true) { c.Add(Syscall, PadOn, Push, (uint)npc.Talk, Syscall, TalkEnd); if (andReturn) c.Add(Return); }
            void IntoDoor(Zones.Door door)
            {
                End(false);
                c.Add(Syscall, MyId, PushFloat, Bits(door.X), PushFloat, Bits(door.Y), PushFloat, Bits(door.Z), PushFloat, Bits(door.Ry), Syscall, SetPos, Return);
            }
            // a weekly job's person (added 2026-12-30; WeeklyJobs): the server is asked as for a nanoblast; {done} and {left} stand in the bubble as numbers, which mes.fukidasi_npc takes from the stack as mes.system_win does (822ED348: the last one first, then how many)
            var job = WeeklyJobs.ByNpc(npc.Id);
            void Ask(int what) { c.Add(Push, WeeklyJobs.AskNumber, Push, (uint)(job.Number * WeeklyJobs.PerJob + what)); c.Call(AskServer); }
            void Answer(string key)
            {
                foreach (var page in TalkEdits.ListLines(npc.Id, key))
                {
                    var asks = new[] { ("{done}", WeeklyJobs.AskBroken), ("{left}", WeeklyJobs.AskLeft) }.Where(x => page.Contains(x.Item1)).ToList();
                    string line = page.Replace("{all}", job.Goal.ToString());
                    for (int i = asks.Count - 1; i >= 0; i--) { Ask(asks[i].Item2); line = line.Replace(asks[i].Item1, ((char)(FirstNumber + i)).ToString()); }
                    Words(line, (uint)asks.Count);
                }
            }
            void Window(string question, string[] labels)
            {
                for (int i = labels.Length - 1; i >= 0; i--) c.Add(Push, (uint)Text(labels[i]));
                c.Add(Push, (uint)Text(question), Push, (uint)labels.Length, Push, 0, Syscall, Choose, Wait);
            }
            void On(int answer, string otherwise) { c.Add(Push, (uint)answer, Over, Equal); c.JumpTo(JumpIfZero, otherwise); c.Add(Drop); }
            int asked = 0;
            void Do(string does, string menu)
            {
                var p = does.Split(':');
                if (does == "leave") c.JumpTo(Jump, "end");
                else if (p[0] == "menu") c.JumpTo(Jump, "menu:" + p[1]);
                else if (p[0] == "lesson")
                {
                    foreach (var page in TalkEdits.LessonPages(npc.Id, p[1]) ?? new string[0]) Say(page);
                    c.JumpTo(Jump, "menu:" + menu);
                }
                else if (p[0] == "list")
                {
                    // the game opens a counter's window only through a counter door (8211FB60 -> 82306A28, then 0811), and no script call asks for
                    // one: the section's hidden door stands where players can't walk, and the player is put in it, which runs them through it
                    var section = Counters.Guardians.First(g => g.Kind == "section" && g.Id == p[2]);
                    var door = Zones.Doors.First(d => d.Id == section.Door);
                    foreach (var page in TalkEdits.ListLines(npc.Id, section.Id)) Say(page);
                    IntoDoor(door);
                }
                else if (does == "type-window")
                {
                    // creator 2026-11-22: 'it does not move us anywhere its just selections similar to shoping ... it will ask us are we sure': the
                    // game's own type change window (type_window.json). The window takes its own hold on the controls (the game patch) and gives it back
                    // when it closes; the talk gives its hold back as always, so a game without the patch is never left stuck (creator 2026-11-24)
                    foreach (var page in TalkEdits.ListLines(npc.Id, "type-window")) Say(page);
                    c.Add(Syscall, (uint)Counters.TypeWindowSyscall);
                    End();
                }
                else if (p[0] == "counter")
                {
                    // creator 2026-11-22 (the type clerk): any hidden counter door of the place (doors.json), as list: does for a GUARDIANS section
                    var door = Zones.Doors.First(d => d.Id == p[1] && d.Place == npc.Place);
                    foreach (var page in TalkEdits.ListLines(npc.Id, door.Id)) Say(page);
                    IntoDoor(door);
                }
                else if (p[0] == "nano")
                {
                    // which beast a nanoblast makes of them (added 2026-12-27; Nanoblast): the server is asked, nothing is reloaded, and the clerk says what it answered
                    string here = "nano" + ++asked;
                    c.Add(Push, Nanoblast.AskNumber, Push, uint.Parse(p[1]));
                    c.Call(AskServer);
                    for (int i = 0; i < Nanoblast.Says.Length; i++)
                    {
                        c.Add(Push, (uint)i + 1, Over, Equal);
                        c.JumpTo(JumpIfZero, here + ":not" + i);
                        c.Add(Drop);
                        Say(Nanoblast.Says[i]);
                        c.JumpTo(Jump, "end");
                        c.Label(here + ":not" + i);
                    }
                    c.Add(Drop);
                    Say(Nanoblast.NoAnswer);
                    c.JumpTo(Jump, "end");
                }
                else if (p[0] == "say")
                {
                    foreach (var page in SayPages(npc.Id, p[1])) Say(page);
                    c.JumpTo(Jump, "menu:" + menu);
                }
                else if (p[0] == "job" && job != null)
                {
                    string here = "job" + ++asked;
                    var ask = TalkEdits.ListLines(npc.Id, "job-ask");
                    if (ask.Length != 3) ask = new[] { "Will you do it?", "Yes", "No" };
                    Ask(WeeklyJobs.AskState);
                    On(WeeklyJobs.Offer, here + ":working");
                    Answer("job-offer");
                    Window(ask[0], new[] { ask[1], ask[2] });
                    On(0, here + ":no");
                    Ask(WeeklyJobs.AskTake);
                    On(WeeklyJobs.Working, here + ":lost");
                    Answer("job-hired");
                    Ask(WeeklyJobs.AskTold);      // the announcement, once her words are read
                    c.Add(Drop);
                    c.JumpTo(Jump, "end");
                    c.Label(here + ":no");
                    c.Add(Drop);
                    Answer("job-no");
                    c.JumpTo(Jump, "end");
                    foreach (var (answer, keys) in new[] { (WeeklyJobs.Working, new[] { "job-working" }), (WeeklyJobs.Paid, new[] { "job-done" }), (WeeklyJobs.PaidLate, new[] { "job-done", "job-late" }),
                        (WeeklyJobs.Full, new[] { "job-full" }), (WeeklyJobs.Rest, new[] { "job-rest" }) })
                    {
                        c.Label(here + ":" + (answer == WeeklyJobs.Working ? "working" : "is" + answer));
                        On(answer, here + ":" + (answer == WeeklyJobs.Working ? "is" + WeeklyJobs.Paid : answer == WeeklyJobs.Paid ? "is" + WeeklyJobs.PaidLate : answer == WeeklyJobs.PaidLate ? "is" + WeeklyJobs.Full : answer == WeeklyJobs.Full ? "is" + WeeklyJobs.Rest : "lost"));
                        foreach (var key in keys) Answer(key);
                        c.JumpTo(Jump, "end");
                    }
                    c.Label(here + ":lost");
                    c.Add(Drop);
                    Answer("job-closed");
                    c.JumpTo(Jump, "end");
                }
                else throw new InvalidOperationException("talk_menus: " + does);
            }

            c.Add(Syscall, PadOff);
            if (job != null) { Ask(WeeklyJobs.AskMet); c.Add(Drop); }      // the chat bubble above them goes
            Say(npc.Greeting);
            foreach (var m in Counters.TalkMenus.Where(m => m.Npc == npc.Id).OrderBy(m => m.Id == npc.Menu ? 0 : 1).Select(m => Told(npc.Id, m)))
            {
                c.Label("menu:" + m.Id);
                for (int i = m.Labels.Length - 1; i >= 0; i--) c.Add(Push, (uint)Text(m.Labels[i]));
                c.Add(Push, (uint)Text(m.Question), Push, (uint)m.Labels.Length, Push, 0, Syscall, Choose, Wait);
                for (int i = 0; i < m.Labels.Length; i++)
                {
                    c.Add(Push, (uint)i, Over, Equal);
                    c.JumpTo(JumpIfZero, m.Id + ":not" + i);
                    c.Add(Drop);
                    Do(m.Does[i], m.Id);
                    c.Label(m.Id + ":not" + i);
                }
                c.Add(Drop);                    // B, or no choice: back
                Do(m.Back, m.Id);
            }
            c.Label("end");
            End();
            links = c.Links;
            return c.Finish();
        }

        const char FirstNumber = '\uF600';      // in a text: the first number of the stack, F601 the second

        /// <summary>The bubbles a say: choice says: a person's own for "say-" + key, tips only of missions this server has (added 2026-12-30).</summary>
        static string[] SayPages(string npc, string key) => "say-" + key == WeeklyJobRows.TipsKey ? WeeklyJobs.Tips(TalkEdits.ListLines(npc, "say-" + key)) : TalkEdits.ListLines(npc, "say-" + key);
        /// <summary>A window without the choices that have nothing to say.</summary>
        static Counters.TalkMenu Told(string npc, Counters.TalkMenu m)
        {
            var keep = Enumerable.Range(0, m.Does.Length).Where(i => !m.Does[i].StartsWith("say:") || SayPages(npc, m.Does[i].Substring(4)).Length > 0).ToArray();
            return keep.Length == m.Does.Length ? m : new Counters.TalkMenu { Id = m.Id, Npc = m.Npc, Question = m.Question, Back = m.Back, Labels = keep.Select(i => m.Labels[i]).ToArray(), Does = keep.Select(i => m.Does[i]).ToArray() };
        }

        /// <summary>The words of a full-game townsperson's EVENT.coli_unit&lt;map&gt;_npc&lt;talk&gt; (lobby_objects.json lines): one bubble a line, then the talk ends. Added 2026-12-21.</summary>
        public static List<uint> Lines(int talk, string[] lines, List<string> texts)
        {
            int Text(string s) { int i = texts.IndexOf(s); if (i < 0) { texts.Add(s); i = texts.Count - 1; } return i; }
            var c = new Code();
            c.Add(Syscall, PadOff);
            foreach (var line in lines)
                c.Add(Push, 0, Push, 0, Push, 0, Push, (uint)Text(line), PushFloat, Bits(BubbleWidth), PushFloat, Bits(BubbleHeight), Push, (uint)talk, Syscall, Bubble, Wait);
            c.Add(Syscall, PadOn, Push, (uint)talk, Syscall, TalkEnd, Return);
            return c.Finish();
        }

        public const int SystemWindow = 111;        // mes.system_win (822F1BB0): pops the text and its three counts (822ED348), a window in the middle, no speaker
        public const int MagTalkEnd = 355;          // no pops: 822F5670 -> 822206F8 sets bit 1 of talk object kind 5 id 0, which TMyRoom2D waits for (8234EFE0 in 82365240) before it clears its +0x88 'talking' and lets the mag be used again (0.6.214)

        /// <summary>
        /// The words of Your Room's EVENT.p_robo, what the game runs when Talk is picked in the mag's menu (82372428 case 0 -> 823075F8, name from 82307570;
        /// added 2026-11-27: 'There should be tutorials text'): the greeting, then the topics of sheets/mag_talk.json in a choice window; a topic's pages
        /// show one system window each, then the choices come back; leave_label or B ends it with MagTalkEnd (without it the room stays 'talking' and the
        /// interaction hangs, seen on 0.6.213: 'when I hit on thats all it crashes /hangs the interaction'). The mag is no TObjNpc, so no bubble and no npc.coli_end.
        /// </summary>
        public static List<uint> MagTalk(List<string> texts)
        {
            int Text(string s) { int i = texts.IndexOf(s); if (i < 0) { texts.Add(s); i = texts.Count - 1; } return i; }
            var c = new Code();
            void Say(string page) => c.Add(Push, 0, Push, 0, Push, 0, Push, (uint)Text(page), Syscall, SystemWindow, Wait);
            var topics = MagTalk_.Topics;
            c.Add(Syscall, PadOff);
            Say(MagTalk_.Greeting);
            c.Label("menu");
            c.Add(Push, (uint)Text(MagTalk_.LeaveLabel));
            for (int i = topics.Length - 1; i >= 0; i--) c.Add(Push, (uint)Text(topics[i].Label));
            c.Add(Push, (uint)Text(MagTalk_.Question), Push, (uint)topics.Length + 1, Push, 0, Syscall, Choose, Wait);
            for (int i = 0; i < topics.Length; i++)
            {
                c.Add(Push, (uint)i, Over, Equal);
                c.JumpTo(JumpIfZero, "not" + i);
                c.Add(Drop);
                foreach (var page in topics[i].Pages) Say(page);
                c.JumpTo(Jump, "menu");
                c.Label("not" + i);
            }
            c.Add(Drop);                        // That's all, B, or no choice
            c.Add(Syscall, PadOn, Syscall, MagTalkEnd, Return);
            return c.Finish();
        }

        /// <summary>
        /// The words of Your Room's EVENT.p_robo_talk, what the game runs when Help is picked on the Vision phone (823810A0 -> 82307660, name from 82307570):
        /// one window a page (sheets/vision_phone.json help), ended as the mag's talk is, or the phone stays busy (82365240). Added 2026-12-24.
        /// </summary>
        public static List<uint> PhoneHelp(List<string> texts)
        {
            int Text(string s) { int i = texts.IndexOf(s); if (i < 0) { texts.Add(s); i = texts.Count - 1; } return i; }
            var c = new Code();
            c.Add(Syscall, PadOff);
            foreach (var page in Generated.VisionPhoneSheet.Help) c.Add(Push, 0, Push, 0, Push, 0, Push, (uint)Text(page), Syscall, SystemWindow, Wait);
            c.Add(Syscall, PadOn, Syscall, MagTalkEnd, Return);
            return c.Finish();
        }

        static uint Bits(float f) => BitConverter.ToUInt32(BitConverter.GetBytes(f), 0);
    }
}
