using System;
using System.Collections.Generic;
using System.Drawing;
using System.Linq;
using System.Windows.Forms;

namespace AccountManager
{
    /// <summary>A character's levels and stats, only to look at (added 2026-12-29). The numbers come from the server's own rules (server/Data/StatsView.cs).</summary>
    public sealed class LevelsPage : UserControl
    {
        readonly SortedView facts = View(DockStyle.Left, ("About the character", 178), ("", 190)), types = View(DockStyle.Fill, ("Type", 118), ("Level", 74), ("Points", 72), ("Next level at", 92), ("Missing", 72)),
            stats = View(DockStyle.Fill, ("Stat", 60), ("Now", 72), ("Race and level", 104), ("Type level", 82), ("Weapon", 78), ("Line shield", 88), ("Units", 62), ("What it is", 348)),
            hits = View(DockStyle.Fill, ("In the hand", 200), ("ATP in a hit", 96), ("ATA in a hit", 96), ("With", 330));
        readonly Label worn = new Label { Dock = DockStyle.Top, Height = 24, Padding = new Padding(6, 5, 6, 0), AutoEllipsis = true };
        static readonly Color OddColor = Color.FromArgb(255, 243, 205);

        static SortedView View(DockStyle dock, params (string, int)[] columns)
        {
            var v = new SortedView { Dock = dock, MultiSelect = false };
            foreach (var (name, width) in columns) v.Columns.Add(name, width);
            return v;
        }

        public LevelsPage()
        {
            facts.Width = 374;
            facts.ListViewItemSorter = null;
            var top = new Panel { Dock = DockStyle.Top, Height = 226 };
            top.Controls.Add(types); top.Controls.Add(facts);
            var low = new Panel { Dock = DockStyle.Bottom, Height = 76 };
            low.Controls.Add(hits);
            var middle = new Panel { Dock = DockStyle.Fill };
            middle.Controls.Add(stats); middle.Controls.Add(worn);
            Controls.Add(middle); Controls.Add(low); Controls.Add(top);
        }

        static string Big(long n) => n.ToString("N0");

        public void Show(Dictionary<string, object> look)
        {
            var s = look.TryGetValue("stats", out var v) ? v as Dictionary<string, object> : null;
            var c = look.TryGetValue("character", out var w) ? w as Dictionary<string, object> : null;
            var odd = Desk.L(look, "oddNumbers");
            foreach (var list in new[] { facts, types, stats, hits }) { list.BeginUpdate(); list.Items.Clear(); }
            if (s != null && s.Count > 0)
            {
                void Fact(string name, string value, string tip, string about = null)
                {
                    var i = new ListViewItem(new[] { name, value }) { ToolTipText = tip };
                    var why = odd.Where(o => about != null && Desk.S(o, "name").StartsWith(about)).Select(o => Desk.S(o, "odd")).ToList();
                    if (why.Count > 0) { i.BackColor = OddColor; i.ToolTipText = "Looks odd: " + string.Join(" ", why); i.SubItems[1].Text += "  (looks odd)"; }
                    facts.Items.Add(i);
                }
                bool top = Desk.N(s, "level") >= Desk.N(s, "topLevel");
                Fact("Level", Desk.S(s, "level") + " of " + Desk.S(s, "topLevel"), "The level by the EXP; it raises every stat.", "Level");
                Fact("EXP", Big(Desk.N(s, "exp")), "All the experience gained so far. This level began at " + Big(Desk.N(s, "began")) + ".", "Level");
                Fact("Missing to the next level", top ? "nothing, it is the last" : Big(Desk.N(s, "missing")) + " EXP", top ? "" : "The next level comes at " + Big(Desk.N(s, "next")) + " EXP.");
                Fact("Type", Desk.S(s, "type") + ", level " + Desk.S(s, "typeLevel"), "What they play now. A type's level comes from the points missions give.", "Race");
                Fact("Race and sex", Desk.S(s, "race") + ", " + Desk.S(s, "sex"), "Both change how much each level gives.", "Race");
                Fact("Meseta", Big(Desk.N(c, "meseta")), "The money they carry.", "Meseta");
                Fact("Place", Desk.S(c, "playing") == "True" ? Desk.S(c, "place") : Desk.S(s, "place"), Desk.S(c, "playing") == "True" ? "Where they are now." : "Where they were when they left.");
                Fact("Last in the game", Desk.S(s, "lastLogin"), "When the account was last saved in the game.");
                Fact("Made", Desk.S(s, "created"), "When the character was made.");
                foreach (var o in odd.Where(o => !new[] { "Level", "Race", "Meseta" }.Any(k => Desk.S(o, "name").StartsWith(k)) || Desk.S(o, "name") == "Meseta in the MAG")) facts.Items.Add(new ListViewItem(new[] { Desk.S(o, "name"), "looks odd" }) { BackColor = OddColor, ToolTipText = Desk.S(o, "odd") });
                foreach (var t in Desk.L(s, "types"))
                {
                    long next = Desk.N(t, "next"), points = Desk.N(t, "points");
                    var i = new ListViewItem(new[] { Desk.S(t, "name"), Desk.S(t, "level") + " of " + Desk.S(t, "top"), Big(points), next > 0 ? Big(next) : "", next > 0 ? Big(next - points) : "the last" });
                    if (Desk.S(t, "now") == "True") { i.Font = new Font(Font, FontStyle.Bold); i.ToolTipText = "The type they play now."; }
                    var why = odd.Where(o => Desk.S(o, "name") == Desk.S(t, "name") + " points").Select(o => Desk.S(o, "odd")).FirstOrDefault();
                    if (why != null) { i.BackColor = OddColor; i.ToolTipText = "Looks odd: " + why; }
                    types.Items.Add(i);
                }
                string Part(long n) => n == 0 ? "" : n > 0 ? "+" + n : n.ToString();
                foreach (var x in Desk.L(s, "stats"))
                    stats.Items.Add(new ListViewItem(new[] { Desk.S(x, "name"), Desk.S(x, "total"), Desk.S(x, "base"), Part(Desk.N(x, "typeLevel")), Part(Desk.N(x, "weapon")), Part(Desk.N(x, "line")), Part(Desk.N(x, "units")), Desk.S(x, "words") }) { ToolTipText = Desk.S(x, "name") + ": " + Desk.S(x, "words") });
                foreach (var x in Desk.L(s, "hits"))
                {
                    bool casts = Desk.S(x, "technics") == "True";
                    hits.Items.Add(new ListViewItem(new[] { Desk.S(x, "weapon"), casts ? "" : Desk.S(x, "atp"), casts ? "" : Desk.S(x, "ata"), casts ? "TECHNICs hit with the TP above" : Desk.S(x, "art").Length > 0 ? "its bullet " + Desk.S(x, "art") : Desk.S(x, "gun") == "True" ? "a plain shot" : "a plain blow" })
                        { ToolTipText = "What the server reckons a hit of it with. A gun's bullet raises its ATP and lowers its ATA." });
                }
                worn.Text = "Worn: " + string.Join(";  ", new[] { Desk.S(s, "weapon").Length > 0 ? "weapon " + Desk.S(s, "weapon") : "no weapon", Desk.S(s, "line").Length > 0 ? "line shield " + Desk.S(s, "line") : "no line shield", Desk.S(s, "units").Length > 0 ? "units " + Desk.S(s, "units") : "no units" });
            }
            else worn.Text = "";
            foreach (var list in new[] { facts, types, stats, hits }) list.EndUpdate();
        }
    }

    /// <summary>The photon arts a character knows (added 2026-12-29).</summary>
    public sealed class ArtsPage : UserControl
    {
        readonly SortedView list = new SortedView { Dock = DockStyle.Fill, MultiSelect = false };
        public ArtsPage()
        {
            foreach (var (name, width) in new[] { ("Photon art", 230), ("Kind", 90), ("Level", 60), ("Highest", 66), ("Of this level", 90), ("Works at", 74), ("Looks odd", 260) }) list.Columns.Add(name, width);
            Controls.Add(list);
        }
        public void Show(Dictionary<string, object> look)
        {
            list.BeginUpdate();
            list.Items.Clear();
            foreach (var x in Desk.L(look, "arts"))
                list.Items.Add(new ListViewItem(new[] { Desk.S(x, "name"), Desk.S(x, "kind"), Desk.S(x, "level"), Desk.S(x, "most"), Desk.S(x, "percent") + "%", Desk.S(x, "counts"), Desk.S(x, "odd") }) { BackColor = Desk.S(x, "odd").Length > 0 ? Color.FromArgb(255, 243, 205) : SystemColors.Window,
                    ToolTipText = Desk.N(x, "counts") < Desk.N(x, "level") ? "Their type now can only use it at level " + Desk.S(x, "counts") + "; the learned level stays." : "" });
            list.EndUpdate();
        }
    }
}
