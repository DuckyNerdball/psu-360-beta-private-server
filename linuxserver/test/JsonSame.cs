using System; using System.Collections; using System.Collections.Generic; using System.IO; using System.Linq; using System.Reflection; using System.Security.Cryptography; using System.Text;
/// <summary>JsonSame.exe server.exe out.txt [folder or file ...]: what a server program's JavaScriptSerializer makes of made-up values and of real files, a line each. The Windows and the Linux server's lists must be the same. It only reads. Added 2026-12-31.</summary>
static class JsonSame
{
    public enum Kind { None, Two = 2 }
    public sealed class Thing { public int A = 1; public long? L; public string S = "x"; public double D = 0.1; public float F = 1.5f; public decimal M = 1.10m; public Kind K = Kind.Two; public DateTime At = new DateTime(2026, 12, 31, 1, 2, 3, 456, DateTimeKind.Utc); public int[] N = { 1, 2 }; public List<string> T = new List<string> { "a", null }; public Dictionary<string, Thing> Sub = new Dictionary<string, Thing>(); public object O; public bool B { get; set; } = true; public string OnlyRead => "r"; public byte Y = 200; public Guid G; public List<long> Big = new List<long> { 5000000000 }; public string[] Holes = new string[3]; }
    static object js; static Type jt;
    // .NET itself writes a type's fields in an order that can change while it runs, so typed values are compared with their names sorted
    static string Sorted(object o) => o is IDictionary<string, object> d ? "{" + string.Join(",", d.OrderBy(k => k.Key, StringComparer.Ordinal).Select(k => Write(k.Key) + ":" + Sorted(k.Value))) + "}" : o is object[] a ? "[" + string.Join(",", a.Select(Sorted)) + "]" : Write(o);
    static string TryT(Func<object> f) { string s = Try(f); return s == "refused" ? s : Sorted(Read(s, null)); }
    static string Try(Func<object> f) { try { return Write(f()); } catch (Exception) { return "refused"; } }
    static string Write(object o) => (string)Call("Serialize", new[] { typeof(object) }, o);
    static object Call(string name, Type[] sig, params object[] a) { try { return jt.GetMethod(name, sig).Invoke(js, a); } catch (TargetInvocationException e) { throw e.InnerException; } }
    static object Read(string s, Type t) => t == null ? Call("DeserializeObject", new[] { typeof(string) }, s) : Call("Deserialize", new[] { typeof(string), typeof(Type) }, s, t);
    static string Short(string s) { using (var h = SHA256.Create()) return s.Length + " " + string.Concat(h.ComputeHash(Encoding.UTF8.GetBytes(s)).Take(12).Select(b => b.ToString("x2"))); }
    static int Main(string[] args)
    {
        var asm = Assembly.LoadFrom(Path.GetFullPath(args[0])); const string N = "System.Web.Script.Serialization.JavaScriptSerializer";
        jt = asm.GetType(N) ?? Assembly.Load("System.Web.Extensions, Version=4.0.0.0, Culture=neutral, PublicKeyToken=31bf3856ad364e35").GetType(N, true);
        js = Activator.CreateInstance(jt); jt.GetProperty("MaxJsonLength").SetValue(js, int.MaxValue, null); Console.WriteLine(jt.Assembly.GetName().Name);
        var o = new List<string>();
        o.Add("chars " + Short(Write(new string(Enumerable.Range(0, 0x3000).Select(i => (char)i).ToArray()))));
        o.Add("thing " + Write(new Thing { Sub = { ["in"] = new Thing { L = 7, O = new object[] { 1, "b", 2.5m } } } }));
        foreach (var v in new object[] { null, 1, -1L, 1.0, 0.1, 1e30, 1e-7, 1.5f, 1.10m, 'c', '\0', true, "a/b<'&>\"\\", new DateTime(1970, 1, 1, 0, 0, 0, DateTimeKind.Utc), DateTime.MinValue, new int[0], new Hashtable { ["k"] = 1 }, Kind.Two, Guid.Empty, new Uri("http://a.b/c d"), new Dictionary<int, int> { [1] = 2 }, (byte)3, ulong.MaxValue }) o.Add("write " + (v?.GetType().Name ?? "null") + " " + Try(() => v));
        foreach (var s in new[] { "", " ", "null", "true", "1", "-0", "1.0", "1.50", "1e3", "12345678901", "123456789012345678901234567890", "\"a\\u0041\\n\\/\"", "'q'", "[1,2,]", "[1 2]", "[]", "{}", "{\"a\":1,\"a\":2}", "{a:1}", "{\"a\":[1,{\"b\":null}]}", "{\"a\"}", "{,}", "{\"a\":1,}", "[", "{", "\"x", "nope", "1 2", "\"\\/Date(1735600000000)\\/\"", "\"\\/Date(-5)\\/\"", "\"/Date(5)/\"", "\"\\/Date(5+0100)\\/\"", "\"\\/Date(x)\\/\"", "[[[[1]]]]", "\"\\q\"", ".5", "+5", "0x10", "[null]", "{\"__type\":\"x\",\"a\":1}" })
        {
            o.Add("read " + s + " -> " + Try(() => Read(s, null)));
            foreach (var t in new[] { typeof(Thing), typeof(int), typeof(string), typeof(double), typeof(List<int>), typeof(int[]), typeof(Dictionary<string, object>), typeof(Dictionary<string, double>), typeof(long?), typeof(DateTime), typeof(bool), typeof(object), typeof(IEnumerable<string>), typeof(ArrayList) }) o.Add("  as " + t.Name + " " + TryT(() => Read(s, t)));
        }
        foreach (var s in new[] { "{\"a\":5,\"l\":9,\"S\":3,\"d\":2,\"F\":2.5,\"M\":3,\"K\":2,\"N\":[3,4],\"T\":[1,\"z\"],\"b\":false,\"Y\":7,\"nope\":[1],\"O\":[1,[2]],\"Big\":[1,6000000000],\"OnlyRead\":\"w\"}", "{\"K\":\"Two\",\"At\":\"\\/Date(1735600000123)\\/\",\"L\":null,\"T\":null,\"Sub\":{\"x\":{\"A\":4}}}", "{\"A\":null}", "{\"A\":1.5}", "{\"A\":\"12\"}", "{\"D\":\"1.5\",\"M\":1e2}", "{\"Y\":300}", "{\"N\":{\"a\":1}}", "{\"Sub\":[1]}", "{\"L\":12345678901}", "{\"A\":12345678901}", "{\"At\":\"2026-12-31\"}" }) o.Add("thing " + s + " -> " + TryT(() => Read(s, typeof(Thing))));
        var account = asm.GetType("PsuServer.Data.Account", true); int files = 0, players = 0;
        foreach (var f in args.Skip(2).SelectMany(a => Directory.Exists(a) ? Directory.GetFiles(a, "*.json", SearchOption.AllDirectories).OrderBy(x => x.Replace('\\', '/'), StringComparer.Ordinal).ToArray() : new[] { a }))
        {
            string text = File.ReadAllText(f), row = Path.GetFileName(f) + " " + Short(text); files++;
            row += " | " + Short(Try(() => Read(text, null)));
            if (text.Contains("\"Characters\":[")) { players++; string once = Try(() => Read(text, account)); row += " | account " + (once == "refused" ? once : Short(Sorted(Read(once, null)))) + " again " + Short(TryT(() => Read(once, account))); }
            o.Add(row);
        }
        File.WriteAllLines(args[1], o); Console.WriteLine(o.Count + " lines, " + files + " files, " + players + " of them accounts"); return 0;
    }
}
