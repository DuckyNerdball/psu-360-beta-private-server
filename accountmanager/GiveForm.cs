using System;
using System.Collections.Generic;
using System.Drawing;
using System.Linq;
using System.Windows.Forms;

namespace AccountManager
{
    /// <summary>One item for a player, for testing (added 2026-12-29): found by name and kind, with the count, grind and element the game takes. Asks before it gives.</summary>
    public sealed class GiveForm : Form
    {
        readonly Desk desk; readonly string xuid; readonly int slot; readonly string character;
        readonly TextBox search = new TextBox { Width = 200 };
        readonly ComboBox kinds = new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList, Width = 240, MaxDropDownItems = 24 };
        readonly SortedView list = new SortedView { Dock = DockStyle.Fill, MultiSelect = false };
        readonly NumericUpDown count = new NumericUpDown { Minimum = 1, Maximum = 1, Width = 80 }, grind = new NumericUpDown { Minimum = 0, Maximum = 0, Width = 80 }, percent = new NumericUpDown { Minimum = 1, Maximum = 100, Value = 20, Width = 80 };
        readonly ComboBox element = new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList, Width = 180 };
        readonly Label chosen = new Label { AutoSize = false, Width = 270, Height = 66, Font = new Font("Segoe UI", 10.5f, FontStyle.Bold) }, countMost = Small(), grindMost = Small(), percentMost = Small();
        readonly Label status = new Label { Dock = DockStyle.Bottom, Height = 44, Padding = new Padding(8, 5, 8, 2) };
        readonly Button give = new Button { Text = "Give…", Width = 120, Height = 34, Enabled = false };
        List<Dictionary<string, object>> items = new List<Dictionary<string, object>>();
        const int MostShown = 600;

        static Label Small() => new Label { AutoSize = true, ForeColor = Color.DimGray, Margin = new Padding(3, 6, 3, 3) };

        public GiveForm(Desk desk, string xuid, int slot, string character)
        {
            this.desk = desk; this.xuid = xuid; this.slot = slot; this.character = character;
            Text = "Give an item to " + character;
            Font = new Font("Segoe UI", 9.5f);
            ClientSize = new Size(1000, 560);
            MinimumSize = new Size(800, 460);
            StartPosition = FormStartPosition.CenterParent;
            foreach (var (name, width) in new[] { ("Name", 260), ("Kind", 240), ("Rank", 55), ("In the game", 120) }) list.Columns.Add(name, width);
            var bar = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 38, Padding = new Padding(4, 3, 4, 0) };
            Label L(string t) => new Label { Text = t, AutoSize = true, Margin = new Padding(6, 7, 0, 0) };
            bar.Controls.AddRange(new Control[] { L("Search:"), search, L("Kind:"), kinds });
            var right = new FlowLayoutPanel { Dock = DockStyle.Right, Width = 296, FlowDirection = FlowDirection.TopDown, WrapContents = false, Padding = new Padding(12, 8, 6, 6), BackColor = SystemColors.Window };
            FlowLayoutPanel Line(string name, Control c, Label most) { var f = new FlowLayoutPanel { Width = 280, Height = 32, Margin = new Padding(0) }; f.Controls.Add(new Label { Text = name, Width = 66, Margin = new Padding(3, 6, 0, 0) }); f.Controls.Add(c); if (most != null) f.Controls.Add(most); return f; }
            element.Items.AddRange(new object[] { "None", "Fire", "Ice", "Lightning", "Ground", "Light", "Dark" });
            element.SelectedIndex = 0;
            right.Controls.AddRange(new Control[] { chosen, Line("Count", count, countMost), Line("Grind", grind, grindMost), Line("Element", element, null), Line("Percent", percent, percentMost), give });
            give.Margin = new Padding(4, 14, 3, 3);
            Controls.Add(list); Controls.Add(right); Controls.Add(bar); Controls.Add(status);
            search.TextChanged += (o, e) => Fill();
            kinds.SelectedIndexChanged += (o, e) => Fill();
            list.SelectedIndexChanged += (o, e) => Chosen();
            element.SelectedIndexChanged += (o, e) => percent.Enabled = element.Enabled && element.SelectedIndex > 0;
            give.Click += (o, e) => Give();
            Chosen();
            Shown += async (o, e) => { var r = await desk.AskFrom(this, status, "items"); if (!IsDisposed) { Show(r); search.Focus(); } };
        }

        internal void Show(Dictionary<string, object> r)
        {
            items = Desk.L(r, "items");
            kinds.Items.Clear();
            kinds.Items.Add("All kinds");
            kinds.Items.AddRange(items.Select(x => Desk.S(x, "kind")).Distinct().OrderBy(x => x).Cast<object>().ToArray());
            kinds.SelectedIndex = 0;
            if (!Desk.Ok(r)) status.Text = Desk.S(r, "text");
        }

        void Fill()
        {
            var words = search.Text.Trim().Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
            var found = items.Where(x => (kinds.SelectedIndex <= 0 || Desk.S(x, "kind") == (string)kinds.SelectedItem) && words.All(w => (Desk.S(x, "name") + " " + Desk.S(x, "kind")).IndexOf(w, StringComparison.CurrentCultureIgnoreCase) >= 0))
                .OrderBy(x => { string n = Desk.S(x, "name"), w = search.Text.Trim(); return w.Length == 0 ? 0 : n.Equals(w, StringComparison.CurrentCultureIgnoreCase) ? 0 : n.StartsWith(w, StringComparison.CurrentCultureIgnoreCase) ? 1 : n.IndexOf(w, StringComparison.CurrentCultureIgnoreCase) >= 0 ? 2 : 3; }).ToList();
            list.BeginUpdate();
            list.Items.Clear();
            list.Items.AddRange(found.Take(MostShown).Select(x => new ListViewItem(new[] { Desk.S(x, "name"), Desk.S(x, "kind"), InventoryForm.Ranked(x), x["source"] is bool b && b ? "obtainable" : "not obtainable" }) { Tag = x }).ToArray());
            list.EndUpdate();
            status.Text = found.Count + " items" + (found.Count > MostShown ? ", the first " + MostShown + " shown. Type a part of the name to find one." : ".") + "\nItems the game itself would refuse are not in this list. The player finds the item in their bag and puts it on themselves.";
            Chosen();
        }

        void Chosen()
        {
            var x = list.SelectedItems.Count == 0 ? null : (Dictionary<string, object>)list.SelectedItems[0].Tag;
            give.Enabled = x != null;
            chosen.Text = x == null ? "Choose an item on the left." : Desk.S(x, "name") + "\n" + Desk.S(x, "kind");
            void Limit(NumericUpDown n, int most, int least) { n.Maximum = Math.Max(least, most); n.Enabled = x != null && most > least; if (!n.Enabled) n.Value = least; }
            Limit(count, (int)Desk.N(x, "stack"), 1);
            Limit(grind, (int)Desk.N(x, "grind"), 0);
            int most1 = (int)Desk.N(x, "most");
            element.Enabled = most1 > 0;
            if (!element.Enabled) element.SelectedIndex = 0;
            string own = Desk.S(x, "ownElement");
            element.Items[0] = own.Length > 0 ? "Its own (" + own + " " + Desk.S(x, "ownPercent") + "%)" : "None";
            percent.Maximum = Math.Max(1, most1);
            percent.Enabled = element.Enabled && element.SelectedIndex > 0;
            countMost.Text = x == null ? "" : count.Enabled ? "1 to " + Desk.S(x, "stack") : "one at a time";
            grindMost.Text = x == null ? "" : grind.Enabled ? "0 to " + Desk.S(x, "grind") : "can't be ground";
            percentMost.Text = x == null ? "" : most1 > 0 ? "1 to " + most1 : "no element of its own";
        }

        async void Give()
        {
            if (list.SelectedItems.Count == 0) return;
            var x = (Dictionary<string, object>)list.SelectedItems[0].Tag;
            object[] Q(bool go) => new object[] { "xuid", xuid, "slot", slot, "code", Desk.S(x, "code"), "count", (int)count.Value, "grind", (int)grind.Value, "element", element.SelectedIndex, "percent", element.SelectedIndex > 0 ? (int)percent.Value : 0, "go", go };
            object[] first = Q(false), second = Q(true);
            var r = await desk.AskFrom(this, status, "give", first);
            if (IsDisposed) return;
            if (Desk.Ok(r))
            {
                if (MessageBox.Show(this, Desk.S(r, "text"), "Give", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) != DialogResult.Yes) { Chosen(); return; }
                r = await desk.AskFrom(this, status, "give", second);
                if (IsDisposed) return;
            }
            MessageBox.Show(this, Desk.S(r, "text"), "Give", MessageBoxButtons.OK, Desk.Ok(r) ? MessageBoxIcon.Information : MessageBoxIcon.Warning);
            Chosen();
        }

        internal void ShowTest(Dictionary<string, object> r, string words, int elementAt, int percentAt, int grindAt)
        {
            Show(r); search.Text = words; Fill();
            if (list.Items.Count > 0) list.Items[0].Selected = true;
            Chosen();
            element.SelectedIndex = elementAt; percent.Value = percentAt; grind.Value = Math.Min(grind.Maximum, grindAt);
        }
    }
}
