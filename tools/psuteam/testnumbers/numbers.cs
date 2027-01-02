// The ways an item comes to a player, each asked for a weapon past the last number the game knows and for one it knows (added 2026-12-30). Built and run against a server's exe by numbers.sh; it starts no server.
using System; using System.Collections.Generic; using System.Linq; using System.Reflection; using PsuServer; using PsuServer.Data; using PsuServer.Generated; using PsuServer.Servers;
static class Numbers {
  static int bad; static void Ok(string what, bool yes) { Console.WriteLine((yes ? "ok   " : "BAD  ") + what); if (!yes) bad++; }
  const BindingFlags Any = BindingFlags.Static | BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
  static object Call(Type t, string name, object on, params object[] a) { var m = t.GetMethods(Any).First(x => x.Name == name && x.GetParameters().Length == a.Length && x.GetParameters().Zip(a, (p, v) => v == null || p.ParameterType.IsByRef || p.ParameterType.IsInstanceOfType(v)).All(y => y)); return m.Invoke(on, a); }
  static Character New() { return new Character { Name = "NUMBERS", Xuid = "feedfacecafe9998", Meseta = 1000000 }; }
  static void Main(string[] a) {
    if (a.Length > 0) typeof(UnusedWeaponRows).GetField("LastNumber").SetValue(null, 31);      // the guard off, on purpose: what is refused now must be reported
    const uint High = 0x01010E03, Good = 0x01010D03, Top = 0x011B1A00; var s = Settings.Load(); var storage = new Storage(s);
    foreach (var code in new[] { High, Top, 0x01091F00u }) Ok(code.ToString("x8") + " is too high", WeaponNumbers.TooHigh(code));
    foreach (var code in new[] { Good, 0x010C0002u, 0x011A0B00u, 0x0D0A5000u, 0x02011E00u, 0x03001F00u }) Ok(code.ToString("x8") + " is not", !WeaponNumbers.TooHigh(code));
    foreach (var code in new[] { High, Good }) { bool want = code == Good; string w = want ? "given: " : "refused: "; BagItem into;
      var c = New(); Ok(w + "a reward, a gift of a mission (BagFile.Add)", BagFile.Add(c, 5, code, "x", 1, out into) == want && c.Items.Count == (want ? 1 : 0));
      Ok(w + "asked first (BagFile.Fits)", BagFile.Fits(New(), code, 1) == want);
      c = New(); Ok(w + "loot from the floor (BagFile.AddThing)", BagFile.AddThing(c, 5, code, "x", 1, null, out into) == want);
      c = New(); Ok("comes back: a weapon a player had put down", BagFile.AddThing(c, 5, code, "x", 1, new BagItem { Code = code, Count = 1, Type = 1, Grind = 3 }, out into) && c.Items[0].Grind == 3);
      c = New(); Ok(w + "bought, a casino prize (Lobby.AddAsShopDoes)", (bool)Call(typeof(Lobby), "AddAsShopDoes", null, c, 5u, code, "x", 1, null) == want && c.Items.Count == (want ? 1 : 0));
      Ok(w + "another player's shop (Storage.Fits)", (bool)Call(typeof(Storage), "Fits", null, New(), new BagItem { Code = code, Count = 1, Type = 1 }, 1) == want);
      var not = (string)Call(typeof(InventoryDesk), "NotOffered", null, new Shops.CatalogItem { Code = code, Name = "x" }); Ok(w + "the account manager's gifts" + (not == null ? "" : " (" + not + ")"), (not != null && not.Contains("number")) == !want);
      var r = Synthesis.Recipes.First(x => x.Outputs.Length > 0 && x.Product >> 24 == 1); uint was = r.Product, first = r.Outputs[0].Product; r.Product = r.Outputs[0].Product = code; var block = new byte[24]; for (int i = 0; i < 4; i++) block[4 + i] = (byte)(r.Board >> 24 - 8 * i);
      Ok(w + "a board that makes it (Lobby.RecipeOf)", Call(typeof(Lobby), "RecipeOf", null, block) != null == want); r.Product = was; r.Outputs[0].Product = first;
      var shop = Shops.Rows.First(x => Shops.Items.Any(i => i.Counter == x.Id)); var item = Shops.Items.First(i => i.Counter == shop.Id); uint old = item.Code; item.Code = code; Ok(w + "a counter's list (Storage.ShopItems)", storage.ShopItems(shop).Any(i => i.Code == code) == want); item.Code = old; }
    var mine = New(); mine.Items.Add(new BagItem { Id = 7, Code = High, Count = 1, Type = 1, Name = "held" }); BagItem more; BagFile.Add(mine, 8, High, "x", 1, out more); Ok("what lies in a bag already stays, no second one comes", mine.Items.Count == 1 && mine.Items[0].Code == High);
    // what the shop says to a whip's buyer (server/Data/WhipHint.cs): only to a type that can't hold it, only a type the clerk gives this character now, 80 letters a line at most
    foreach (var t in new[] { Tuple.Create(0, 0x010C0002u, 2, "Hunter, Vi Dorre"), Tuple.Create(1, 0x010C0102u, 2, "Ranger, Vi Budd"), Tuple.Create(2, 0x010C0202u, 2, "Force, Vi Gudde"), Tuple.Create(6, 0x010C0502u, 2, "Fortefighter, Vi Bapp"), Tuple.Create(5, 0x010C0002u, 0, "Wartecher, Vi Dorre"), Tuple.Create(0, 0x01090000u, 0, "Hunter, a saber"), Tuple.Create(0, 0x01010703u, 0, "Hunter, a sword"), Tuple.Create(0, 0x03001F00u, 0, "Hunter, not a weapon") }) { int job = t.Item1, want = t.Item3; uint code = t.Item2; string what = t.Item4;
      var c = New(); c.Block = Convert.ToBase64String(new byte[0x114]); BagFile.ChangeType(c, job); var said = WhipHint.For(c, code); Ok("the shop to a " + what + ": " + (said.Length == 0 ? "nothing" : string.Join(" / ", said)), BagFile.JobOf(c) == job && said.Length == want && said.All(l => l.Length <= 80 && (l.Contains("Wartecher") || l.Contains("1000 Meseta")))); }
    Console.WriteLine(bad == 0 ? "all as they should be" : bad + " wrong"); Environment.Exit(bad == 0 ? 0 : 1); } }
