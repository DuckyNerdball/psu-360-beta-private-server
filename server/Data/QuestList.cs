using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Data
{
    /// <summary>
    /// The list of active quests at the right of the screen (sheets/quest_list.json; added 2026-12-30: "display to the right kinda like a minecraft discplay that's see through hud ... showing current active quests"). For says what
    /// stands in it for a character, Message lays it out: a see-through rectangle, a heading, a line a quest. The game's part is tools/quest_list_patch.py: it keeps what it was sent and draws it with its other signs.
    /// Another quest joins by a row in the sheet's quests and a line in For.
    /// </summary>
    public static class QuestList
    {
        public const int MostLines = 5;
        const int MostRects = 4, MostTexts = 11, Letters = 36, Start = 0x48, HeadWords = 4, RectWords = 5, TextWords = 3 + Letters / 2, Pad = 8;
        const float Square = 8;      // the white square's own size (icon 331)
        static readonly byte[] NoName = new byte[WorkNumberAnswer.NameSize];

        /// <summary>A line: what, and at its right end how far; Done in the colour of what is finished.</summary>
        public sealed class Line { public string Words = "", Number = ""; public bool Done; }

        /// <summary>What is active for them now, at most five lines.</summary>
        public static List<Line> For(Character c)
        {
            var l = new List<Line>();
            if (!QuestListRows.On || c == null || c.QuestsHidden) return l;
            foreach (var q in QuestListRows.Quests)
            {
                var job = WeeklyJobs.ById(q.Id);
                if (job == null) continue;
                var n = WeeklyJobs.NoteOf(c, job);
                if (n.Owed != 0) { l.Add(new Line { Words = q.Done, Done = true }); l.Add(new Line { Words = q.Next, Done = true }); }
                else if (n.Week != 0 && n.Broken < job.Goal) l.Add(new Line { Words = q.Words, Number = n.Broken + "/" + job.Goal });
            }
            return l.Take(MostLines).ToList();
        }

        public static QuestListRows.Quest Row(string id) => QuestListRows.On ? QuestListRows.Quests.FirstOrDefault(q => q.Id == id) : null;

        /// <summary>The list as the patch takes it: 0D04 of our own kind, from +48 on big-endian words. No lines: nothing is drawn.</summary>
        public static byte[] Message(ushort lid, uint gid, List<Line> lines, bool slides)
        {
            var w = new List<uint>();
            int rects = 0, texts = 0;
            void F(double f) { var b = BitConverter.GetBytes((float)f); w.Add(BitConverter.ToUInt32(b, 0)); }
            void Rect(double x, double y, double wide, double high, uint colour) { F(x); F(y); F(wide / Square); F(high / Square); w.Add(colour); rects++; }
            void Text(double x, double y, uint colour, string t)
            {
                F(x); F(y); w.Add(colour);
                t = (t.Length < Letters ? t : t.Substring(0, Letters - 1)).PadRight(Letters, '\0');
                for (int i = 0; i < Letters; i += 2) w.Add((uint)t[i] << 16 | t[i + 1]);
                texts++;
            }
            if (lines.Count > 0)
            {
                double left = QuestListRows.Right - QuestListRows.Wide, top = QuestListRows.Top, line = QuestListRows.Step, first = top + Pad + line + Pad;
                Rect(left, top, QuestListRows.Wide, first - top + line * lines.Count + Pad - 2, QuestListRows.PanelColour);
                Rect(left + Pad, first - Pad / 2, QuestListRows.Wide - 2 * Pad, 1, QuestListRows.RuleColour);
                Text(left + Pad, top + Pad - 2, QuestListRows.HeadingColour, QuestListRows.Heading);
                for (int i = 0; i < lines.Count; i++)
                {
                    double y = first + line * i;
                    Text(left + Pad, y, lines[i].Done ? QuestListRows.DoneColour : QuestListRows.TextColour, lines[i].Words);
                    if (lines[i].Number.Length > 0) Text(QuestListRows.Right - Pad - Casino.WidthOf(lines[i].Number), y, lines[i].Done ? QuestListRows.DoneColour : QuestListRows.NumberColour, lines[i].Number);
                }
            }
            if (rects > MostRects || texts > MostTexts) throw new InvalidOperationException("quest list: " + rects + " rectangles, " + texts + " texts");
            var head = WorkNumberAnswer.Build(lid, gid, NoName, QuestListRows.Kind, 0, 0, 0, 0, uint.MaxValue);
            var p = new byte[Start + 4 * (HeadWords + w.Count)];
            Array.Copy(head, p, head.Length);
            W.U32(p, 0, (uint)p.Length);
            float way = slides && lines.Count > 0 ? (float)QuestListRows.Slide : 0;
            var all = new List<uint> { (uint)(HeadWords + w.Count), BitConverter.ToUInt32(BitConverter.GetBytes(way), 0), (uint)rects, (uint)texts };
            all.AddRange(w);
            for (int i = 0; i < all.Count; i++) W.U32Be(p, Start + 4 * i, all[i]);
            return p;
        }
    }
}
