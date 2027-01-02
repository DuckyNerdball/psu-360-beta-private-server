// A server with dice that can be set (added 2026-12-29): starts the server in the exe beside it as its own --server does, and listens on 127.0.0.1:<port> (UDP) for "<seed>": from then on every place's dice fall as that seed says. So two versions of the
// server can be given the same blows and the same dice, and their answers compared byte for byte (samebot.py). usage: Seeded.exe <port>
using System; using System.Collections; using System.IO; using System.Net; using System.Net.Sockets; using System.Reflection; using System.Text;
static class Seeded {
  class Fixed : Random { readonly object one = new object(); Random r = new Random(1); public void Set(int seed) { lock (one) r = new Random(seed); }
    public override int Next() { lock (one) return r.Next(); } public override int Next(int b) { lock (one) return r.Next(b); } public override int Next(int a, int b) { lock (one) return r.Next(a, b); } public override double NextDouble() { lock (one) return r.NextDouble(); } }
  const BindingFlags All = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
  static object Call(Type t, string name, object on, params object[] a) { foreach (var m in t.GetMethods(All)) if (m.Name == name && m.GetParameters().Length == a.Length) return m.Invoke(on, a); throw new Exception("no " + name); }
  static object Get(object o, string name) { var t = o.GetType(); var f = t.GetField(name, All); return f != null ? f.GetValue(o) : t.GetProperty(name, All).GetValue(o); }
  static void Main(string[] a) {
    var exe = Assembly.LoadFrom(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "PSUPrivateServer.exe")); var settingsType = exe.GetType("PsuServer.Settings"); var s = Call(settingsType, "Load", null, (object)new[] { "--server" }); var dir = (string)Get(s, "DataDir");
    Call(exe.GetType("PsuServer.Log"), "Open", null, Path.Combine(dir, "server.log")); Call(exe.GetType("PsuServer.Melty"), "Init", null, dir);
    var host = Activator.CreateInstance(exe.GetType("PsuServer.ServerHost"), s); Call(host.GetType(), "Start", host); var game = Get(host, "game"); var field = exe.GetType("PsuServer.Servers.Lobby").GetField("dice", All); var dice = new Fixed();
    var udp = new UdpClient(new IPEndPoint(IPAddress.Loopback, int.Parse(a[0]))); Console.WriteLine("ready");
    while (true) { var from = new IPEndPoint(IPAddress.Any, 0); int seed = int.Parse(Encoding.ASCII.GetString(udp.Receive(ref from))), n = 0;
      var places = (IDictionary)Get(game, "lobbies"); lock (places) foreach (var l in places.Values) { if (field.GetValue(l) != dice) field.SetValue(l, dice); n++; }
      dice.Set(seed); var r = Encoding.ASCII.GetBytes(n.ToString()); udp.Send(r, r.Length, from); } } }
