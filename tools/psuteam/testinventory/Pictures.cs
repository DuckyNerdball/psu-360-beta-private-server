// The inventory windows drawn into pictures with test data, without anybody's screen (added 2026-12-29): Pictures.exe <answers folder> <out folder>. The answers are what InventoryDesk said for made-up players (cases of pictures.py).
using System; using System.Collections.Generic; using System.Drawing; using System.Drawing.Imaging; using System.IO; using System.Linq; using System.Reflection; using System.Web.Script.Serialization; using System.Windows.Forms;
using AccountManager;
static class Pictures
{
    static Dictionary<string, object> Read(string f) { return new JavaScriptSerializer { MaxJsonLength = int.MaxValue }.Deserialize<Dictionary<string, object>>(File.ReadAllText(f)); }
    static void Call(object o, string name, params object[] a) { o.GetType().GetMethods(BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public).First(m => m.Name == name && m.GetParameters().Length == a.Length && m.GetParameters().Zip(a, (p, x) => x == null || p.ParameterType.IsInstanceOfType(x)).All(x => x)).Invoke(o, a); }
    static void Shot(Form f, string to) { f.StartPosition = FormStartPosition.Manual; f.Location = new Point(-4000, -4000); f.ShowInTaskbar = false; Application.DoEvents(); using (var b = new Bitmap(f.Width, f.Height)) { f.DrawToBitmap(b, new Rectangle(0, 0, f.Width, f.Height)); b.Save(to, ImageFormat.Png); } Console.WriteLine(to + " " + f.Width + "x" + f.Height); }
    [STAThread] static void Main(string[] a)
    {
        Application.EnableVisualStyles(); string d = a[0] + "/", o = a[1] + "/"; Directory.CreateDirectory(o); var desk = new Desk(new PsuServer.Settings { DataDir = Path.GetTempPath(), ApiPort = 1 });
        using (var f = new MainForm()) { f.StartPosition = FormStartPosition.Manual; f.Location = new Point(-4000, -4000); f.Show(); for (int i = 0; i < 40; i++) { Application.DoEvents(); System.Threading.Thread.Sleep(50); } Shot(f, o + "main.png"); }
        var chars = new[] { Tuple.Create(0, "Aria", 52), Tuple.Create(1, "Brock", 12) };
        using (var f = new InventoryForm(desk, "0", "TestPlayer", chars, 0)) { Off(f); f.Show(); f.Hide(); foreach (var x in new[] { "inventory", "levels", "arts" }) { Call(f, "ShowTest", Read(d + "look.json"), Array.IndexOf(new[] { "inventory", "levels", "arts" }, x)); f.Show(); Application.DoEvents(); Shot(f, o + x + ".png"); } }
        using (var f = new GiveForm(desk, "0", 0, "Aria")) { Off(f); f.Show(); Call(f, "ShowTest", Read(d + "items.json"), "handgun", 1, 50, 5); Shot(f, o + "give.png"); }
        using (var f = new DeleteForm("Aria (TestPlayer)", Desk.L(Read(d + "look.json"), "rows").Where(x => Desk.S(x, "odd").Length > 0).Take(3).ToList())) { Off(f); f.Show(); Shot(f, o + "delete.png"); }
        using (var f = new ChangesForm(desk, "0", 0, "Aria")) { Off(f); f.Show(); Call(f, "Show", Read(d + "changes.json")); Shot(f, o + "changes.png"); }
        using (var f = new OddForm(desk, null)) { Off(f); f.Show(); Call(f, "Show", Read(d + "odd.json")); Shot(f, o + "odd.png"); }
    }
    // the windows ask as they are shown; here they are given their answers instead
    static void Off(Form f) { f.StartPosition = FormStartPosition.Manual; f.Location = new Point(-4000, -4000); var key = typeof(Form).GetField("EVENT_SHOWN", BindingFlags.Static | BindingFlags.NonPublic).GetValue(null); var ev = (System.ComponentModel.EventHandlerList)typeof(System.ComponentModel.Component).GetProperty("Events", BindingFlags.Instance | BindingFlags.NonPublic).GetValue(f, null); ev.RemoveHandler(key, ev[key]); }
}
