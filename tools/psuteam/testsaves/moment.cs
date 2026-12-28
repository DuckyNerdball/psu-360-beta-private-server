// Is a save of one moment? (added 2026-12-27) One thread pays 1 Meseta for an item and gives it back, on and on, saving after each, as a player's own messages do (their session locked for each); another saves the same account,
// as another player's kill does. Meseta + items is always the same number, except between the paying and the item. Printed: how many looks at the file on the disk found something else. moment.sh runs it for both orders; no
// server is started.
using System; using System.IO; using System.Linq; using System.Text.RegularExpressions; using System.Threading; using PsuServer; using PsuServer.Data; using PsuServer.Servers;
static class Moment { static void Main(string[] a) {
  var s = Settings.Load(); var storage = new Storage(s); var acc = new Account { Xuid = "feedfacecafe9998" }; var c = new Character { Name = "MOMENT", Xuid = acc.Xuid, Meseta = 1000 }; acc.Characters.Add(c); var turn = new Session { Account = acc };
  var field = typeof(Account).GetField("Turn"); if (field != null) field.SetValue(acc, turn);      // a server before 0.6.470 has none
  for (int i = 0; i < 40; i++) c.Items.Add(new BagItem { Id = 100 + i, Code = 0x01090000, Type = 1, Count = 1, Name = "Saber" }); long sum = c.Meseta + c.Items.Count; bool stop = false; int trades = 0, others = 0; int pause = int.Parse(a[0]);
  var own = new Thread(() => { while (!Volatile.Read(ref stop)) { lock (turn) { c.Meseta--; c.Items.Add(new BagItem { Id = 999, Code = 0x01090000, Type = 1, Count = 1, Name = "Saber" }); storage.Save(acc); } Thread.Sleep(pause); lock (turn) { c.Items.RemoveAt(c.Items.Count - 1); c.Meseta++; storage.Save(acc); } Thread.Sleep(pause); trades += 2; } });
  var other = new Thread(() => { while (!Volatile.Read(ref stop)) { storage.Save(acc); others++; Thread.Sleep(pause); } }); own.Start(); other.Start();
  string p = Path.Combine(s.DataDir, "accounts", acc.Xuid + ".json"); Thread.Sleep(5000); var end = DateTime.UtcNow.AddSeconds(double.Parse(a[1])); long looks = 0, torn = 0;
  while (DateTime.UtcNow < end) { string t; try { using (var f = new StreamReader(new FileStream(p, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))) t = f.ReadToEnd(); } catch (IOException) { continue; } catch (UnauthorizedAccessException) { continue; }
    var m = Regex.Match(t, "\"Meseta\":(\\d+)"); if (!m.Success) continue; looks++; if (long.Parse(m.Groups[1].Value) + Regex.Matches(t, "\"Name\":\"Saber\"").Count != sum) torn++; }
  Volatile.Write(ref stop, true); own.Join(); other.Join(); Console.WriteLine((torn == 0 ? "ok   " : "BAD  ") + "save_threads " + s.SaveThreads + ": " + trades + " trades, " + others + " saves asked for by the other thread; of " + looks + " looks at the file " + torn + " met half a trade"); Environment.Exit(0); } }
