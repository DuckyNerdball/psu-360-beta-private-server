// The inventory window's own work while no server runs, asked from a script: Beside.exe <request json file> prints the answer (added 2026-12-29). Compiled against "Player Account Manager.exe", so it is that program's code.
using System; using System.IO; using System.Text;
static class Beside
{
    static int Main(string[] a)
    {
        Console.OutputEncoding = new UTF8Encoding(false);
        var s = PsuServer.Settings.Load(); var st = PsuServer.Data.Storage.Beside(s);
        var desk = new PsuServer.Data.InventoryDesk(st, Path.Combine(s.GameDir, "dev"));
        foreach (var line in File.ReadAllLines(a[0])) Console.WriteLine(desk.Ask(line));
        st.CloseBeside(); return 0;
    }
}
