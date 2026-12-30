using System;
using System.Collections.Generic;
using System.Drawing;
using System.Linq;
using System.Windows.Forms;

namespace AccountManager
{
    /// <summary>
    /// What one player's characters carry (added 2026-12-29): the bag, the storage, the shop, the palette, the Meseta and the MAG. Only looking, until Give, Delete or Changes is pressed. InventoryDesk.cs does the work.
    /// </summary>
    public sealed class InventoryForm : Form
    {
        readonly Desk desk;
        readonly string xuid, player;
        readonly ComboBox characters = new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList, Width = 330 };
        readonly ComboBox places = new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList, Width = 110 };
        readonly TextBox search = new TextBox { Width = 170 };
        readonly CheckBox onlyOdd = new CheckBox { Text = "Only odd ones", AutoSize = true, Margin = new Padding(8, 6, 3, 3) };
        readonly SortedView list = new SortedView { Dock = DockStyle.Fill };
        readonly Label about = new Label { Dock = DockStyle.Fill, Padding = new Padding(8, 6, 6, 4) };
        readonly Label status = new Label { Dock = DockStyle.Bottom, Height = 28, Padding = new Padding(8, 5, 8, 2), AutoEllipsis = true };
        readonly Button give = MakeButton("Give an item…"), delete = MakeButton("Delete chosen…"), changes = MakeButton("Changes…"), refresh = MakeButton("Refresh");
        readonly TabControl pages = new TabControl { Dock = DockStyle.Fill };      // things, levels and stats, photon arts (added 2026-12-29)
        readonly LevelsPage levels = new LevelsPage { Dock = DockStyle.Fill };
        readonly ArtsPage arts = new ArtsPage { Dock = DockStyle.Fill };
        readonly CheckBox byItself = new CheckBox { Text = "Refresh by itself", AutoSize = true, Margin = new Padding(8, 6, 3, 3) };
        readonly Timer clock = new Timer { Interval = 5000 };
        List<Dictionary<string, object>> rows = new List<Dictionary<string, object>>();
        bool filling, asking, busy;

        public static Button MakeButton(string text) => new Button { Text = text, AutoSize = true, Height = 28, Margin = new Padding(3, 2, 3, 2) };
        sealed class Pick { public int Slot; public string Text; public override string ToString() => Text; }

        public InventoryForm(Desk desk, string xuid, string player, IEnumerable<Tuple<int, string, int>> chars, int? slot)
        {
            this.desk = desk; this.xuid = xuid; this.player = player;
            Text = "Inventory of " + player;
            Font = new Font("Segoe UI", 9.5f);
            ClientSize = new Size(1220, 630);
            MinimumSize = new Size(900, 480);
            StartPosition = FormStartPosition.CenterParent;
            foreach (var c in chars.OrderBy(c => c.Item1)) characters.Items.Add(new Pick { Slot = c.Item1, Text = c.Item2 + "  (level " + c.Item3 + ", slot " + (c.Item1 + 1) + ")" });
            places.Items.AddRange(new object[] { "Everywhere", "Bag", "Storage", "Shop" });
            places.SelectedIndex = 0;
            foreach (var (name, width) in new[] { ("Name", 150), ("Where", 62), ("Kind", 142), ("Count", 48), ("In use", 84), ("Palette", 56), ("Grind", 46), ("Element", 98), ("PP", 74), ("Rank", 46), ("Looks odd", 146), ("Note", 260) }) list.Columns.Add(name, width);
            list.MultiSelect = true;

            var bar = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 38, Padding = new Padding(4, 3, 4, 0), WrapContents = false };
            Label L(string t) => new Label { Text = t, AutoSize = true, Margin = new Padding(6, 7, 0, 0) };
            bar.Controls.AddRange(new Control[] { L("Character:"), characters, refresh, byItself, give, delete, changes });
            var find = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 34, Padding = new Padding(0, 2, 0, 0), WrapContents = false };
            find.Controls.AddRange(new Control[] { L("Search:"), search, L("Show:"), places, onlyOdd });
            var right = new Panel { Dock = DockStyle.Right, Width = 262, BackColor = SystemColors.Window, BorderStyle = BorderStyle.FixedSingle, AutoScroll = true };
            right.Controls.Add(about);
            foreach (var (name, page) in new (string, Control)[] { ("Things", list), ("Levels and stats", levels), ("Photon arts", arts) }) { var t = new TabPage(name); t.Controls.Add(page); if (page == list) t.Controls.Add(find); pages.TabPages.Add(t); }
            Controls.Add(pages);
            Controls.Add(right);
            Controls.Add(bar);
            Controls.Add(status);
            delete.Enabled = false;

            characters.SelectedIndexChanged += (o, e) => { if (!filling) Reload(); };
            search.TextChanged += (o, e) => Fill();
            places.SelectedIndexChanged += (o, e) => Fill();
            onlyOdd.CheckedChanged += (o, e) => Fill();
            list.SelectedIndexChanged += (o, e) => { delete.Enabled = list.SelectedItems.Count > 0; delete.Text = list.SelectedItems.Count > 1 ? "Delete " + list.SelectedItems.Count + " chosen…" : "Delete chosen…"; };
            refresh.Click += (o, e) => Reload();
            give.Click += (o, e) => { if (characters.SelectedItem is Pick p) { using (var f = new GiveForm(desk, xuid, p.Slot, p.Text.Split(new[] { "  (" }, StringSplitOptions.None)[0])) f.ShowDialog(this); Reload(); } };
            changes.Click += (o, e) => { if (characters.SelectedItem is Pick p) { using (var f = new ChangesForm(desk, xuid, p.Slot, p.Text.Split(new[] { "  (" }, StringSplitOptions.None)[0])) f.ShowDialog(this); Reload(); } };
            delete.Click += (o, e) => DeleteChosen();
            filling = true;
            characters.SelectedItem = characters.Items.Cast<Pick>().FirstOrDefault(p => slot == null || p.Slot == slot.Value) ?? characters.Items.Cast<Pick>().FirstOrDefault();
            filling = false;
            Shown += (o, e) => Reload();
            byItself.CheckedChanged += (o, e) => clock.Enabled = byItself.Checked;
            clock.Tick += (o, e) => LookAgain();
            FormClosed += (o, e) => clock.Dispose();
        }

        /// <summary>The newest numbers of somebody who plays, without the window waiting: nothing is locked, what is marked stays marked, and one question at a time. Not while something is about to be deleted.</summary>
        async void LookAgain()
        {
            if (asking || busy || !(characters.SelectedItem is Pick p) || ActiveForm != this) return;
            asking = true;
            try
            {
                var r = await System.Threading.Tasks.Task.Run(() => desk.Ask("look", "xuid", xuid, "slot", p.Slot));
                if (!IsDisposed && !busy && byItself.Checked && Desk.Ok(r) && characters.SelectedItem == p && ActiveForm == this) Show(r);
            }
            finally { asking = false; }
        }

        async void Reload()
        {
            if (!(characters.SelectedItem is Pick p)) { status.Text = "This player has no characters."; give.Enabled = changes.Enabled = false; return; }
            var r = await desk.AskFrom(this, status, "look", "xuid", xuid, "slot", p.Slot);
            if (IsDisposed) return;
            Show(r);
        }

        void Show(Dictionary<string, object> r)
        {
            delete.Enabled = false;
            if (!Desk.Ok(r)) { rows = new List<Dictionary<string, object>>(); about.Text = ""; Fill(); status.Text = Desk.S(r, "text"); return; }
            rows = Desk.L(r, "rows");
            var c = (Dictionary<string, object>)r["character"];
            var mag = (Dictionary<string, object>)r["mag"];
            var palette = ((System.Collections.IEnumerable)r["palette"]).Cast<object>().Select(x => ((System.Collections.IEnumerable)x).Cast<object>().Select(Convert.ToString).ToArray()).ToList();
            int bag = rows.Count(x => Desk.S(x, "where") == "bag");
            var t = new List<string> { Desk.S(c, "name"), "Level " + Desk.S(c, "level") + ", " + Desk.S(c, "type"), (c["playing"] is bool on && on ? "In the game: " : "") + Up(Desk.S(c, "place")), "Meseta: " + Desk.N(c, "meseta").ToString("N0"),
                "Bag: " + bag + " of " + Desk.S(c, "bagHolds") + " places", "Storage: " + Desk.S(c, "stored") + " of " + Desk.S(c, "storageHolds") + " places", "", "Palette (weapons | items)" };
            t.AddRange(palette.Select((x, i) => (i + 1) + ".  " + x[0] + "  |  " + x[1]));
            t.Add("");
            t.Add("MAG (partner machine)" + (Desk.S(mag, "name").Length > 0 ? ": " + Desk.S(mag, "name") : ""));
            t.Add("Level " + Desk.S(mag, "level") + ", form " + Desk.S(mag, "form") + (mag["partner"] is bool f && f ? ", fights beside them" : ""));
            t.AddRange(Desk.L(mag, "stats").Select(x => "   " + Desk.S(x, "name") + " " + Desk.S(x, "level") + "  (+" + Desk.S(x, "points") + " of 100)"));
            t.Add("Meseta in it: " + Desk.N(mag, "meseta").ToString("N0"));
            t.Add("Fed last: " + (Desk.S(mag, "fed").Length > 0 ? Desk.S(mag, "fed") : "not noted yet"));
            t.Add("It is " + Desk.S(c, "name") + "'s own and stays in their room" + (mag["card"] is bool card && card ? "; they hold its partner card." : "."));
            var hand = rows.Where(x => Desk.S(x, "kind").StartsWith("Mags")).ToList();
            t.Add("");
            t.Add(hand.Count == 0 ? "No MAGs for the hand (T-Mag, R-Mag)." : "MAGs for the hand (T-Mag, R-Mag):");
            t.AddRange(hand.Select(x => "   " + Desk.S(x, "name") + ", " + (Desk.S(x, "use").Length > 0 ? Desk.S(x, "use") : Desk.S(x, "where"))));
            about.Text = string.Join("\n", t);
            int high = TextRenderer.MeasureText(about.Text, about.Font, new Size(236, 10000), TextFormatFlags.WordBreak).Height + 16;
            about.Dock = DockStyle.Top; about.Height = high;
            Fill();
            levels.Show(r);
            arts.Show(r);
        }

        static string Up(string s) => s.Length == 0 ? s : char.ToUpper(s[0]) + s.Substring(1);

        /// <summary>A weapon's rank, with its stars where the game's tables have them (many old weapons have none noted).</summary>
        internal static string Ranked(Dictionary<string, object> x) => Desk.S(x, "rank") + (Desk.N(x, "stars") > 1 ? " " + Desk.S(x, "stars") + "★" : "");

        internal static ListViewItem Item(Dictionary<string, object> x, params string[] before)
        {
            string percent = Desk.S(x, "percent"), odd = Desk.S(x, "odd");
            var i = new ListViewItem(before.Concat(new[] { Desk.S(x, "name"), Up(Desk.S(x, "where") == "unknown" ? "storage" : Desk.S(x, "where")), Desk.S(x, "kind"), Desk.S(x, "count"), Up(Desk.S(x, "use")), Desk.S(x, "palette"), Desk.N(x, "grind") != 0 ? "+" + Desk.S(x, "grind") : "",
                Desk.S(x, "element").Length > 0 ? Desk.S(x, "element") + " " + percent + "%" : "", Desk.N(x, "ppFull") > 0 ? Desk.S(x, "pp") + " / " + Desk.S(x, "ppFull") : "", Ranked(x), odd,
                string.Join("; ", new[] { Desk.S(x, "arts").Length > 0 ? "with " + Desk.S(x, "arts") : "", Desk.N(x, "artLevel") > 1 ? "art level " + Desk.S(x, "artLevel") : "", Desk.S(x, "note") }.Where(n => n.Length > 0)) }).ToArray()) { Tag = x };
            if (odd.Length > 0) { i.BackColor = Color.FromArgb(255, 243, 205); i.ToolTipText = odd; }
            return i;
        }

        void Fill()
        {
            var words = search.Text.Trim().Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
            string where = places.SelectedIndex <= 0 ? "" : ((string)places.SelectedItem).ToLowerInvariant();
            var shown = rows.Where(x => (!onlyOdd.Checked || Desk.S(x, "odd").Length > 0) && (where.Length == 0 || Desk.S(x, "where") == where || where == "storage" && (Desk.S(x, "where") == "unknown" || Desk.S(x, "where") == "set aside")))
                .Where(x => words.All(w => (Desk.S(x, "name") + " " + Desk.S(x, "kind") + " " + Desk.S(x, "element")).IndexOf(w, StringComparison.CurrentCultureIgnoreCase) >= 0)).ToList();
            string Key(Dictionary<string, object> x) => Desk.S(x, "where") + Desk.S(x, "key") + Desk.S(x, "code") + (Desk.S(x, "where") == "bag" ? "" : Desk.S(x, "mark"));
            var marked = new HashSet<string>(list.SelectedItems.Cast<ListViewItem>().Select(i => Key((Dictionary<string, object>)i.Tag)));
            int at = list.TopItem?.Index ?? 0;
            list.BeginUpdate();
            list.Items.Clear();
            list.Items.AddRange(shown.Select(x => Item(x)).ToArray());
            foreach (ListViewItem i in list.Items) if (marked.Contains(Key((Dictionary<string, object>)i.Tag))) i.Selected = true;
            list.EndUpdate();
            if (at > 0 && at < list.Items.Count) try { list.TopItem = list.Items[at]; } catch (NullReferenceException) { }      // Windows' own list has no top line while it isn't drawn
            delete.Enabled = list.SelectedItems.Count > 0;
            int odd = rows.Count(x => Desk.S(x, "odd").Length > 0);
            status.Text = shown.Count + " of " + rows.Count + " things shown" + (odd > 0 ? ", " + odd + " look" + (odd == 1 ? "s" : "") + " odd (that can also be an old or converted item)" : "") + ".";
        }

        async void DeleteChosen()
        {
            if (!(characters.SelectedItem is Pick p) || list.SelectedItems.Count == 0) return;
            busy = true;
            try { await DeleteAsk(p); }
            finally { busy = false; }
        }

        async System.Threading.Tasks.Task DeleteAsk(Pick p)
        {
            using (var f = new DeleteForm(player, list.SelectedItems.Cast<ListViewItem>().Select(i => (Dictionary<string, object>)i.Tag).ToList()))
            {
                if (f.ShowDialog(this) != DialogResult.OK) return;
                var r = await desk.AskFrom(this, status, "delete", "xuid", xuid, "slot", p.Slot, "picks", f.Picks, "reason", f.Reason, "go", false);
                if (IsDisposed) return;
                if (!Desk.Ok(r)) { MessageBox.Show(this, Desk.S(r, "text"), "Delete", MessageBoxButtons.OK, MessageBoxIcon.Information); Reload(); return; }
                if (MessageBox.Show(this, Desk.S(r, "text"), "Delete", MessageBoxButtons.YesNo, MessageBoxIcon.Warning, MessageBoxDefaultButton.Button2) != DialogResult.Yes) return;
                r = await desk.AskFrom(this, status, "delete", "xuid", xuid, "slot", p.Slot, "picks", f.Picks, "reason", f.Reason, "go", true);
                if (IsDisposed) return;
                MessageBox.Show(this, Desk.S(r, "text"), "Delete", MessageBoxButtons.OK, Desk.Ok(r) ? MessageBoxIcon.Information : MessageBoxIcon.Warning);
                Reload();
            }
        }

        /// <summary>For the test pictures (tools/psuteam/testinventory): the window with an answer that is already there.</summary>
        internal void ShowTest(Dictionary<string, object> r, int page) { Show(r); pages.SelectedIndex = page; }
    }

    /// <summary>How many of each chosen thing go, and why. Added 2026-12-29.</summary>
    public sealed class DeleteForm : Form
    {
        readonly List<Dictionary<string, object>> things;
        readonly List<NumericUpDown> counts = new List<NumericUpDown>();
        readonly TextBox reason = new TextBox { Dock = DockStyle.Fill, MaxLength = 200 };
        public string Reason => reason.Text.Trim();
        public List<Dictionary<string, object>> Picks => things.Select((x, i) => { var d = new Dictionary<string, object>(); foreach (var k in new[] { "where", "key", "code", "name", "mark", "no" }) if (x.TryGetValue(k, out var v)) d[k] = v; d["delete"] = (int)counts[i].Value; return d; }).ToList();

        public DeleteForm(string player, List<Dictionary<string, object>> things)
        {
            this.things = things;
            Text = "Delete from " + player;
            Font = new Font("Segoe UI", 9.5f);
            FormBorderStyle = FormBorderStyle.FixedDialog; MaximizeBox = MinimizeBox = false;
            StartPosition = FormStartPosition.CenterParent;
            var table = new TableLayoutPanel { Dock = DockStyle.Top, AutoSize = true, ColumnCount = 3, Padding = new Padding(8) };
            var scroll = new Panel { Dock = DockStyle.Fill, AutoScroll = true };
            scroll.Controls.Add(table);
            table.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100)); table.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 90)); table.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 70));
            foreach (var x in things)
            {
                int has = (int)Math.Max(1, Desk.N(x, "count"));
                var n = new NumericUpDown { Minimum = 1, Maximum = has, Value = has, Dock = DockStyle.Fill, Enabled = has > 1 && Desk.S(x, "where") != "unknown" };
                counts.Add(n);
                table.Controls.Add(new Label { Text = Desk.S(x, "name") + (Desk.N(x, "grind") > 0 ? " +" + Desk.S(x, "grind") : "") + (Desk.S(x, "element").Length > 0 ? " (" + Desk.S(x, "element") + " " + Desk.S(x, "percent") + "%)" : ""), AutoSize = true, Margin = new Padding(3, 6, 3, 3) });
                table.Controls.Add(n);
                table.Controls.Add(new Label { Text = "of " + has, AutoSize = true, Margin = new Padding(3, 6, 3, 3) });
            }
            var foot = new TableLayoutPanel { Dock = DockStyle.Bottom, Height = 84, ColumnCount = 2, Padding = new Padding(8, 4, 8, 6) };
            foot.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 130)); foot.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
            foot.Controls.Add(new Label { Text = "Why (if you like):", AutoSize = true, Margin = new Padding(3, 6, 3, 3) }); foot.Controls.Add(reason);
            var buttons = new FlowLayoutPanel { Dock = DockStyle.Fill, FlowDirection = FlowDirection.RightToLeft };
            var ok = new Button { Text = "Delete…", DialogResult = DialogResult.OK, Height = 30, Width = 100, BackColor = Color.FromArgb(200, 60, 50), ForeColor = Color.White, FlatStyle = FlatStyle.Flat };
            var no = new Button { Text = "Cancel", DialogResult = DialogResult.Cancel, Height = 30, Width = 90 };
            buttons.Controls.Add(ok); buttons.Controls.Add(no);
            foot.Controls.Add(new Label()); foot.Controls.Add(buttons);
            Controls.Add(scroll); Controls.Add(foot);
            ClientSize = new Size(560, Math.Min(500, 116 + 34 * Math.Max(2, things.Count)));
            CancelButton = no; AcceptButton = no;
        }
    }

    /// <summary>What was given and deleted, and the way back. Added 2026-12-29.</summary>
    public sealed class ChangesForm : Form
    {
        readonly Desk desk; readonly string xuid; readonly int slot;
        readonly SortedView list = new SortedView { Dock = DockStyle.Fill, MultiSelect = false };
        readonly Label status = new Label { Dock = DockStyle.Bottom, Height = 28, Padding = new Padding(8, 5, 8, 2) };
        readonly Button back = InventoryForm.MakeButton("Put back…");

        public ChangesForm(Desk desk, string xuid, int slot, string character)
        {
            this.desk = desk; this.xuid = xuid; this.slot = slot;
            Text = "Given to and deleted from " + character;
            Font = new Font("Segoe UI", 9.5f);
            ClientSize = new Size(960, 420);
            StartPosition = FormStartPosition.CenterParent;
            foreach (var (name, width) in new[] { ("When", 135), ("What", 75), ("Item", 210), ("Count", 50), ("Grind", 50), ("Element", 95), ("Where", 75), ("Why", 160), ("Since then", 90) }) list.Columns.Add(name, width);
            var bar = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 38, Padding = new Padding(4, 3, 4, 0) };
            bar.Controls.Add(back);
            back.Enabled = false;
            Controls.Add(list); Controls.Add(bar); Controls.Add(status);
            list.SelectedIndexChanged += (o, e) => { string can = list.SelectedItems.Count == 0 ? "" : Desk.S((Dictionary<string, object>)list.SelectedItems[0].Tag, "can"); back.Enabled = can.Length > 0; back.Text = (can.Length > 0 ? can : "Put back") + "…"; };
            back.Click += (o, e) => Undo();
            Shown += (o, e) => Reload();
        }

        async void Reload()
        {
            var r = await desk.AskFrom(this, status, "changes", "xuid", xuid, "slot", slot);
            if (!IsDisposed) Show(r);
        }

        internal void Show(Dictionary<string, object> r)
        {
            list.Items.Clear();
            foreach (var x in Desk.L(r, "changes"))
                list.Items.Add(new ListViewItem(new[] { Desk.S(x, "when"), Desk.S(x, "kind") == "gave" ? "Given" : "Deleted", Desk.S(x, "name"), Desk.S(x, "count"), Desk.N(x, "grind") > 0 ? "+" + Desk.S(x, "grind") : "", Desk.S(x, "element").Length > 0 ? Desk.S(x, "element") + " " + Desk.S(x, "percent") + "%" : "",
                    Desk.S(x, "where") == "unknown" ? "storage" : Desk.S(x, "where"), Desk.S(x, "reason"), Desk.S(x, "undone") }) { Tag = x, ForeColor = Desk.S(x, "undone").Length > 0 ? Color.DimGray : SystemColors.WindowText });
            back.Enabled = false;
            status.Text = Desk.Ok(r) ? list.Items.Count == 0 ? "Nothing was given or deleted here yet." : list.Items.Count + " change(s). A deleted item can be put back at any time; the last gift can be taken back while it lies in the bag unchanged." : Desk.S(r, "text");
        }

        async void Undo()
        {
            if (list.SelectedItems.Count == 0) return;
            long no = Desk.N((Dictionary<string, object>)list.SelectedItems[0].Tag, "no");
            var r = await desk.AskFrom(this, status, "undo", "no", no, "go", false);
            if (IsDisposed) return;
            if (Desk.Ok(r))
            {
                if (MessageBox.Show(this, Desk.S(r, "text"), Text, MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) != DialogResult.Yes) return;
                r = await desk.AskFrom(this, status, "undo", "no", no, "go", true);
                if (IsDisposed) return;
            }
            MessageBox.Show(this, Desk.S(r, "text"), Text, MessageBoxButtons.OK, Desk.Ok(r) ? MessageBoxIcon.Information : MessageBoxIcon.Warning);
            Reload();
        }
    }

    /// <summary>Everything that looks odd, over all players (added 2026-12-29). It only shows.</summary>
    public sealed class OddForm : Form
    {
        readonly Desk desk;
        readonly SortedView list = new SortedView { Dock = DockStyle.Fill, MultiSelect = false };
        readonly Label status = new Label { Dock = DockStyle.Bottom, Height = 44, Padding = new Padding(8, 5, 8, 2) };

        public OddForm(Desk desk, Action<string, int> open)
        {
            this.desk = desk;
            Text = "Things that look odd, all players";
            Font = new Font("Segoe UI", 9.5f);
            ClientSize = new Size(1220, 560);
            StartPosition = FormStartPosition.CenterParent;
            foreach (var (name, width) in new[] { ("Player", 104), ("Character", 88), ("Name", 134), ("Where", 66), ("Kind", 134), ("Count", 46), ("In use", 78), ("Palette", 54), ("Grind", 46), ("Element", 90), ("PP", 70), ("Rank", 44), ("Looks odd", 246), ("Note", 150) }) list.Columns.Add(name, width);
            Controls.Add(list); Controls.Add(status);
            list.DoubleClick += (o, e) => { if (list.SelectedItems.Count > 0) { var x = (Dictionary<string, object>)list.SelectedItems[0].Tag; open(Desk.S(x, "xuid"), (int)Desk.N(x, "slot")); } };
            Shown += async (o, e) => { var r = await desk.AskFrom(this, status, "odd"); if (!IsDisposed) Show(r); };
        }

        internal void Show(Dictionary<string, object> r)
        {
            list.Items.Clear();
            foreach (var x in Desk.L(r, "rows")) list.Items.Add(InventoryForm.Item(x, Desk.S(x, "player"), Desk.S(x, "character")));
            status.Text = Desk.S(r, "text") + (Desk.Ok(r) ? "\nThis is only a hint: an old item, or one of ours that was converted, can look odd too. A double click opens the player's inventory." : "");
        }
    }
}
