using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using PsuServer;
using PsuServer.Data;
using PsuServer.Generated;

namespace AccountManager
{
    /// <summary>
    /// Who answers the inventory windows (added 2026-12-29): the server while it runs on this PC (psu/inventory, with a proof made from its own key file), else the same code here on the saves (InventoryDesk). Asked anew each time:
    /// a server that was started meanwhile has the players' data from then on.
    /// </summary>
    public sealed class Desk
    {
        public readonly Settings Settings;
        Storage own;
        InventoryDesk ownDesk;

        public Desk(Settings settings) { Settings = settings; }

        public bool ServerRuns()
        {
            try { using (var c = new TcpClient()) return c.ConnectAsync("127.0.0.1", Settings.ApiPort).Wait(700) && c.Connected; }
            catch (Exception e) when (e is AggregateException || e is SocketException) { return false; }
        }

        static JavaScriptSerializer Json() => new JavaScriptSerializer { MaxJsonLength = int.MaxValue };
        static Dictionary<string, object> No(string text) => new Dictionary<string, object> { { "ok", false }, { "text", text } };

        public Dictionary<string, object> Ask(string what, params object[] more)
        {
            var q = new Dictionary<string, object> { { "what", what } };
            for (int i = 0; i + 1 < more.Length; i += 2) q[(string)more[i]] = more[i + 1];
            string ask = Json().Serialize(q);
            try
            {
                string answer;
                if (ServerRuns()) { Drop(); answer = AskServer(ask); }
                else
                {
                    if (ServerStarts()) return No("The server is starting at this moment. Wait until it is up, then try again.");
                    if (own == null)
                    {
                        own = Storage.Beside(Settings);
                        string game = Directory.Exists(Settings.GameDir ?? "") ? Settings.GameDir : Settings.DataDir;
                        ownDesk = new InventoryDesk(own, Path.Combine(game, "dev"));
                    }
                    answer = ownDesk.Ask(ask);
                }
                var d = Json().Deserialize<Dictionary<string, object>>(answer);
                if (d == null || !d.ContainsKey("ok")) return No("The running server is an older version that doesn't know the inventory window. Close the server (Game Launcher), then try again.");
                if (d["ok"] is bool ok && !ok) Drop();      // read anew after anything that didn't work
                return d;
            }
            catch (Exception e) { Drop(); return No("It didn't work: " + (e.InnerException ?? e).Message); }
        }

        void Drop() { own?.CloseBeside(); own = null; ownDesk = null; }

        /// <summary>A server that has written its first lines but doesn't answer yet reads and moves the saves: nothing is changed beside it.</summary>
        bool ServerStarts()
        {
            string p = Path.Combine(Settings.DataDir, "server.log");
            try
            {
                if (!File.Exists(p) || (DateTime.Now - File.GetLastWriteTime(p)).TotalMinutes > 5) return false;
                using (new FileStream(p, FileMode.Open, FileAccess.Write, FileShare.None)) return false;      // nobody holds its log: it has ended
            }
            catch (IOException) { return true; }
            catch (UnauthorizedAccessException) { return false; }
        }

        string AskServer(string ask)
        {
            string at = Storage.Now(), key = Path.Combine(Settings.DataDir, Systems.SaveKeyFile);
            if (!File.Exists(key)) throw new IOException("the server's key file is missing (" + key + ")");
            var bytes = Encoding.UTF8.GetBytes(Json().Serialize(new Dictionary<string, object> { { "ask", ask }, { "at", at }, { "proof", Storage.Proof(File.ReadAllBytes(key), ask + "\n" + at) } }));
            var req = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:" + Settings.ApiPort + "/psu/inventory");
            req.Method = "POST"; req.ContentType = "application/json"; req.ContentLength = bytes.Length; req.Timeout = req.ReadWriteTimeout = 300000; req.Proxy = null;
            using (var s = req.GetRequestStream()) s.Write(bytes, 0, bytes.Length);
            using (var r = req.GetResponse()) using (var sr = new StreamReader(r.GetResponseStream(), Encoding.UTF8)) return sr.ReadToEnd();
        }

        /// <summary>The question put while a window shows that it waits: a change can take some seconds when the player is in the middle of something.</summary>
        public async Task<Dictionary<string, object>> AskFrom(Form form, Label status, string what, params object[] more)
        {
            string was = status?.Text;
            form.UseWaitCursor = true;
            foreach (Control c in form.Controls) c.Enabled = false;
            if (status != null) { status.Enabled = true; status.Text = "One moment…"; }
            try { return await Task.Run(() => Ask(what, more)); }
            finally
            {
                if (!form.IsDisposed) { form.UseWaitCursor = false; foreach (Control c in form.Controls) c.Enabled = true; if (status != null) status.Text = was; }
            }
        }

        public static string S(Dictionary<string, object> d, string k) => d != null && d.TryGetValue(k, out var v) && v != null ? Convert.ToString(v) : "";
        public static long N(Dictionary<string, object> d, string k) => d != null && d.TryGetValue(k, out var v) && v != null ? Convert.ToInt64(v) : 0;
        public static bool Ok(Dictionary<string, object> d) => d != null && d.TryGetValue("ok", out var v) && v is bool b && b;
        public static List<Dictionary<string, object>> L(Dictionary<string, object> d, string k) => d != null && d.TryGetValue(k, out var v) && v is System.Collections.IEnumerable e && !(v is string) ? e.OfType<Dictionary<string, object>>().ToList() : new List<Dictionary<string, object>>();
    }

    /// <summary>A list whose columns sort by a click, numbers as numbers.</summary>
    public sealed class SortedView : ListView
    {
        int by = -1; bool down;
        public SortedView()
        {
            View = View.Details; FullRowSelect = true; HideSelection = false; DoubleBuffered = true; ShowItemToolTips = true;
            ColumnClick += (o, e) => { down = by == e.Column && !down; by = e.Column; ListViewItemSorter = new Order { By = by, Down = down }; Sort(); };
        }
        sealed class Order : System.Collections.IComparer
        {
            public int By; public bool Down;
            public int Compare(object x, object y)
            {
                string a = Text(x), b = Text(y);
                if (a.Length == 0 != (b.Length == 0)) return a.Length == 0 ? 1 : -1;      // what is empty always stands last
                int r = double.TryParse(a.TrimStart('+').Split(' ', '%', '/')[0], out double n) && double.TryParse(b.TrimStart('+').Split(' ', '%', '/')[0], out double m) ? n.CompareTo(m) : string.Compare(a, b, StringComparison.CurrentCultureIgnoreCase);
                return Down ? -r : r;
            }
            string Text(object o) { var i = (ListViewItem)o; return By < i.SubItems.Count ? i.SubItems[By].Text : ""; }
        }
    }
}
