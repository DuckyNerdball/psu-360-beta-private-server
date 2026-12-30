// The details the server sends for every weapon and shield, without an element of its own and with one (added 2026-12-29): "<code> <element> <percent> <FullDetail's 0x18 bytes> <the bag slot's>", for tools/item_element_test.py
using System; using System.Linq; using System.Reflection; using PsuServer.Data; using PsuServer.Generated;
class Details
{
    static void Main()
    {
        const BindingFlags F = BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
        var full = typeof(BagFile).GetMethod("FullDetail", F); var one = typeof(BagFile).GetMethods(F).First(m => m.Name == "DetailData" && m.GetParameters().Length == 2);
        Func<byte[], int, string> hex = (b, at) => BitConverter.ToString(b, at, 0x18).Replace("-", "").ToLower();
        foreach (var row in Zones.ItemDetails.Where(d => d.Code >> 24 == 1 || d.Code >> 24 == 2))
            for (int e = 0; e <= 6; e++)
                foreach (int percent in e == 0 ? new[] { 0 } : new[] { 5, 20, 30, 40, 49, 60, 80, 100 })
                {
                    var thing = new BagItem { Code = row.Code, Type = (int)(row.Code >> 24), Count = 1, Element = e, ElementPercent = percent };
                    Console.WriteLine(row.Code.ToString("x8") + " " + e + " " + percent + " " + hex((byte[])full.Invoke(null, new object[] { row.Code, "x", e, percent }), 0x30) + " " + hex((byte[])one.Invoke(null, new object[] { row.Code, thing }), 0));
                }
    }
}
