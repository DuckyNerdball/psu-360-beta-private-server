// The narrow moments the rush meets too seldom, each by itself (added 2026-12-27): one thread changes a player as their own packets do, another looks at them as other players' packets do. Printed: how often the look failed; each
// of those ended a connection. Built and run against a server's exe by races.sh; it starts no server.
using System; using System.Collections.Generic; using System.IO; using System.Linq; using System.Threading; using PsuServer; using PsuServer.Data; using PsuServer.Servers;
static class Races {
  static void Run(string what, int times, Action change, Action look) {
    int bad = 0; string how = ""; bool stop = false; var t = new Thread(() => { while (!Volatile.Read(ref stop)) change(); }); t.Start();
    for (int i = 0; i < times; i++) try { look(); } catch (Exception e) { bad++; how = e.GetType().Name; }
    Volatile.Write(ref stop, true); t.Join(); Console.WriteLine((bad == 0 ? "ok   " : "BAD  ") + what + ": " + bad + " of " + times + " looks failed" + (bad > 0 ? " (" + how + ")" : "")); }
  static void Main(string[] a) {
    var s = Settings.Load(); var storage = new Storage(s); 
    var acc = new Account { Xuid = "feedfacecafe9999" }; var c = new Character { Name = "RACE", Xuid = acc.Xuid }; acc.Characters.Add(c); c.Arts.Add(new KnownArt { Code = 85197056, Name = "a handgun's bullet" }); var first = c.Arts.First();
    Run("another player's arts, while they learn one", 200000, () => { var k = new KnownArt { Code = first.Code, Name = "x" }; c.Arts.Add(k); c.Arts.Remove(k); }, () => BagFile.Known(c));
    var gun = new BagItem { Id = 5, Code = 0x01140000, Type = 1, Count = 1, Name = "Handgun", Equipped = 1 }; c.Items.Add(gun);
    Run("another player's weapon, while they link an art to it", 200000, () => { BagFile.SetTechnic(c, gun, 0, 0); BagFile.SetTechnic(c, gun, 0, 99); gun.Technics.Count.ToString(); }, () => BagFile.ArtOn(c, gun));
    Run("another player's bag, while it changes, as the others' games are shown it", 20000, () => { var i = new BagItem { Id = 9, Code = 0x01090000, Type = 1, Count = 1, Name = "Saber" }; c.Items.Add(i); c.Items.Remove(i); }, () => BagFile.Ids(c));
    // as Lobby.SendRemoteBag makes it: with own: false from 0.6.464 on; an older server has no such word (added 2026-12-27). A whole character: the practice account's
    var make = typeof(BagFile).GetMethods().First(m => m.Name == "Data" && m.GetParameters()[0].ParameterType == typeof(Character)); bool asks = make.GetParameters().Length > 1; Func<Character, bool, byte[]> data = (x, own) => (byte[])make.Invoke(null, asks ? new object[] { x, own } : new object[] { x });
    var w = new System.Web.Script.Serialization.JavaScriptSerializer { MaxJsonLength = int.MaxValue }.Deserialize<Account>(File.ReadAllText(Environment.GetEnvironmentVariable("PSU_TESTER"))).Characters.First();
    var mine = data(w, true); var theirs = data(w, false); Console.WriteLine((mine.SequenceEqual(theirs) && theirs[0] == w.Items.Count && theirs[0] > 0 ? "ok   " : "BAD  ") + "the bag somebody arriving is shown is the owner's own, byte for byte (" + theirs[0] + " things, " + mine.Length + " bytes)");
    Run("another player's bag, as somebody arriving is shown it, while it changes", 5000, () => { var i = new BagItem { Id = 9, Code = 0x01090000, Type = 1, Count = 1, Name = "Saber" }; w.Items.Add(i); w.Items.Remove(i); }, () => data(w, false));
    int n = 0; Run("a save on another's thread, while the player walks through the places", 20000, () => { var k = "p" + (n++ % 50); c.Spots[k] = new Spot(); c.Spots.Remove("p" + ((n + 25) % 50)); Thread.Sleep(n % 4 == 0 ? 1 : 0); }, () => storage.Save(acc));
    var one = new Session(); var two = new Session(); var party = new Party(); party.Add(one); party.Add(two);
    Run("another's party, while it ends", 3000000, () => { one.Party = party; one.Party = null; }, () => Party.Of(one));
    Environment.Exit(0); } }
