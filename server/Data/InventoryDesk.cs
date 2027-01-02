using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading;
using System.Web.Script.Serialization;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Data
{
    /// <summary>The game of a player who is in it now, for a change of their bag that they didn't ask for themselves (added 2026-12-29; LobbyInventory.cs). Only used while that player's messages wait.</summary>
    public interface ILivePlayer
    {
        string Place { get; }
        /// <summary>Why their game can't be told of a change at this moment, null when it can.</summary>
        string Between { get; }
        /// <summary>Why this can't be taken from them at this moment, null when it can.</summary>
        string Busy(BagItem item);
        bool InOwnRoom { get; }
        void Got(BagItem into, int count, byte rows);
        void PutAway(BagItem item);
        void OffPalette(BagItem item);
        void Lost(long id, int count);
    }

    /// <summary>
    /// The Player Account Manager's inventory window, the part that reads and changes (added 2026-12-29: "make a inventory manager to look at each players inventory and mags and make it where we can manually give a player an
    /// item if need be for testing", "Make it where we can delete a players items in case if somehow they hacked in the item or gliched a item"). The same code runs in the server while that is on (route psu/inventory, this PC
    /// only) and in the window's own program while it isn't. Rules:
    /// a player in the game is changed only on their own turn, like a pick-up, and their game is told with the messages it knows;
    /// before every change the account is kept (item-changes\backups) and a line goes into item-changes\changes.jsonl, before anything is taken away, with the whole thing in it, so that it can be put back any time;
    /// a given thing only lies in the bag: not in the hand, not worn, on no palette place (BagItem.OffPalette, as for a bought one). The player puts it on;
    /// a thing to delete is first put away, then taken off the palette and saved, and only then deleted. When it can't be put away now nothing is deleted.
    /// </summary>
    public sealed class InventoryDesk
    {
        readonly Storage storage;
        /// <summary>Holds an account while work looks at it or changes it. In the server: the session's own account on its player's turn, else the saved one; the function says which character their game plays now.</summary>
        readonly Action<string, Action<Account, bool, Func<Character, ILivePlayer>>> with;
        readonly string devDir;
        readonly bool serverRuns;

        const int WaitSeconds = 12, RetryMs = 300, SettleMs = 600, MostReason = 200;
        const int GunMostPercent = 50, ShieldMostPercent = 100, MostGrind = 10;
        const int StackAt = 0, ShotKindAt = 0xA, TechKind = 3, ElementAt = 8, PercentAt = 9, FirstGun = 14, LastGun = 23, NeedAt = 0xA, NeedStatAt = 0x12, LineClassesAt = 0xE;
        const int Rows = 6, ListBytes = 0x18;
        const string Bag = "bag", Stored = "storage", Shop = "shop", Aside = "set aside", Unknown = "unknown";

        public InventoryDesk(Storage storage, string devDir, Action<string, Action<Account, bool, Func<Character, ILivePlayer>>> with = null)
        {
            this.storage = storage;
            this.devDir = devDir;
            serverRuns = with != null;
            this.with = with ?? ((xuid, work) => storage.Away(xuid, a => work(a, false, c => null)));
        }

        static JavaScriptSerializer Json() => new JavaScriptSerializer { MaxJsonLength = int.MaxValue };
        static string Str(IDictionary<string, object> d, string k) => d != null && d.TryGetValue(k, out var v) && v != null ? Convert.ToString(v) : "";
        static long Num(IDictionary<string, object> d, string k) { try { return d != null && d.TryGetValue(k, out var v) && v != null ? Convert.ToInt64(v) : 0; } catch (Exception e) when (e is FormatException || e is OverflowException || e is InvalidCastException) { return 0; } }
        static bool Yes(IDictionary<string, object> d, string k) => d != null && d.TryGetValue(k, out var v) && v is bool b && b;
        static Dictionary<string, object> Answer(bool ok, string text) => new Dictionary<string, object> { { "ok", ok }, { "text", text } };

        /// <summary>One request, as JSON text, and its answer, as JSON text.</summary>
        public string Ask(string body)
        {
            Dictionary<string, object> r;
            try
            {
                var q = Json().Deserialize<Dictionary<string, object>>(body);
                switch (Str(q, "what"))
                {
                    case "look": r = Look(Str(q, "xuid"), (int)Num(q, "slot")); break;
                    case "odd": r = OddOnes(); break;
                    case "items": r = Items(); break;
                    case "give": r = Give(q); break;
                    case "delete": r = Delete(q); break;
                    case "changes": r = Changes(Str(q, "xuid"), Num(q, "slot")); break;
                    case "undo": r = Undo(Num(q, "no"), Yes(q, "go")); break;
                    default: r = Answer(false, "The server doesn't know this request."); break;
                }
            }
            catch (Exception e) when (!(e is ThreadAbortException))
            {
                Log.Warn("inventory manager: " + e.ToString().Replace("\r\n", " | "));
                r = Answer(false, "It didn't work: " + e.Message);
            }
            return Json().Serialize(r);
        }

        // ---- looking

        /// <summary>A copy of the account, taken while it was held; its mags' part comes from MongoDB afterwards, so nobody waits for that.</summary>
        Account Copy(string xuid, out int playedSlot, out string place, out bool online)
        {
            Account copy = null;
            int slot = -1;
            string where = "";
            bool on = false;
            with(xuid, (a, playing, game) =>
            {
                if (a == null) return;
                copy = storage.CopyToRead(a);
                on = playing;
                foreach (var c in a.Characters) if (game(c) is ILivePlayer g) { slot = c.Slot; where = g.Place; }
            });
            playedSlot = slot; place = where; online = on;
            return copy;
        }

        Dictionary<string, object> Look(string xuid, int slot)
        {
            var a = Copy(xuid, out int played, out string place, out bool online);
            var c = a?.InSlot(slot);
            if (c == null) return Answer(false, "There is no such character any more.");
            var shop = storage.FillMag(c);
            var given = Log1(xuid, slot);
            var r = Answer(true, "");
            r["character"] = new Dictionary<string, object> { { "name", c.Name }, { "slot", c.Slot }, { "level", BagFile.ShownLevel(c) }, { "type", TypeName(c) }, { "meseta", c.Meseta }, { "stored", c.MagStored.Count + Storage.Unnamed(c).Count }, { "storageHolds", MagActs.Capacity },
                { "bagHolds", BagFile.MaxItems }, { "online", online }, { "playing", played == slot }, { "place", played == slot ? place : online ? "in the game with another character" : "not in the game" } };
            r["palette"] = Palette(c);
            r["rows"] = RowsOf(a, c, shop, given).Cast<object>().ToList();
            r["mag"] = Mag(xuid, c);
            r["stats"] = StatsView.Of(c, a.LastLogin);      // StatsView.cs (added 2026-12-29)
            r["arts"] = StatsView.Arts(c);
            r["oddNumbers"] = StatsView.Odd(c).Cast<object>().ToList();
            return r;
        }

        static string TypeName(Character c) { int job = c.Block.Length > 0 ? BagFile.JobOf(c) : 0; return job < BagFile.JobNames.Length ? BagFile.JobNames[job] : "type " + job; }

        static uint At(byte[] palette, int list, int row) => palette == null || palette.Length < ListBytes * 3 ? 0xFFFFFFFF : R.U32(palette, list * ListBytes + row * 4);
        static uint CodeAt(byte[] palette, int row) => palette == null || palette.Length < ListBytes * 3 ? 0 : R.U32Be(palette, ListBytes * 2 + row * 4);
        static byte[] PaletteOf(Character c) { try { return c.Palette.Length > 0 ? Convert.FromBase64String(c.Palette) : null; } catch (FormatException) { return null; } }

        /// <summary>The palette places a thing stands on: which of the six rows of the right hand's, the left hand's and the items' list, one bit a row.</summary>
        static int[] PlacesOf(Character c, BagItem item)
        {
            var p = PaletteOf(c);
            var on = new int[3];
            for (int row = 0; row < Rows; row++)
            {
                for (int list = 0; list < 2; list++) if (At(p, list, row) == (uint)item.Id && item.Type == BagFile.WeaponType) on[list] |= 1 << row;
                if (item.Type != BagFile.WeaponType && item.Code != 0 && CodeAt(p, row) == (uint)item.Code) on[2] |= 1 << row;
            }
            return on;
        }
        static bool OnPalette(Character c, BagItem item) => PlacesOf(c, item).Any(x => x != 0);
        /// <summary>Whether a palette place would point at nothing without it: the weapon's own, or an item's when it is the bag's only one of its kind.</summary>
        static bool LeavesPlace(Character c, BagItem item) => OnPalette(c, item) && (item.Type == BagFile.WeaponType || !c.Items.Any(i => i != item && i.Code == item.Code));
        static string Places(int bits) => string.Join(", ", Enumerable.Range(0, Rows).Where(r => (bits >> r & 1) != 0).Select(r => r + 1));

        static List<object> Palette(Character c)
        {
            var p = PaletteOf(c);
            string Name(uint id) => c.Items.FirstOrDefault(i => (uint)i.Id == id) is BagItem i1 ? i1.Name + (i1.Grind > 0 ? " +" + i1.Grind : "") : "";
            var lines = new List<object>();
            for (int row = 0; row < Rows; row++)
            {
                var hands = new[] { Name(At(p, 0, row)), Name(At(p, 1, row)) }.Where(x => x.Length > 0).ToList();
                var item = c.Items.FirstOrDefault(i => CodeAt(p, row) != 0 && (uint)i.Code == CodeAt(p, row));
                lines.Add(new[] { hands.Count > 0 ? string.Join(" and ", hands) : "(empty)", item?.Name ?? "(empty)" });
            }
            return lines;
        }

        static string ElementName(int number) => number == 0 ? "" : Zones.ElementNames.TryGetValue(number, out var n) ? n : "element " + number;

        /// <summary>The element a thing has now and its percent: its own, else the one all of its kind have.</summary>
        static (int Element, int Percent) ElementOf(BagItem i)
        {
            uint code = (uint)i.Code;
            if (i.Element > 0) return (i.Element, i.ElementPercent + (i.Grind > 0 ? i.CritElement : 0));
            if (BagFile.DetailOf(code) == null || code >> 24 != BagFile.WeaponType && code >> 24 != BagFile.LineType || BagFile.TailByte(code, ElementAt) == 0) return (0, 0);
            return (BagFile.TailByte(code, ElementAt), BagFile.TailByte(code, PercentAt) + (i.Grind > 0 ? i.CritElement : 0));
        }

        static string Ranks(uint code) { int r = BagFile.DetailOf(code) == null ? 0 : code >> 24 == BagFile.WeaponType ? BagFile.Rank(code) : 0; return r > 0 && r < 5 ? " CBAS"[r].ToString() : ""; }

        Dictionary<string, object> Row(Character c, BagItem i, string where, long key, string odd, string note)
        {
            uint code = (uint)i.Code;
            var listed = Storage.Listed(code);
            var e = ElementOf(i);
            bool weapon = code >> 24 == BagFile.WeaponType && BagFile.DetailOf(code) != null;
            var on = where == Bag ? PlacesOf(c, i) : new int[3];
            var linked = new List<string>();
            if (weapon && where == Bag && i.Technics.Count > 0) linked = i.Technics.Select(v => v > 0xFFFF ? BagFile.ArtOf((uint)v)?.Name : null).Where(x => x != null).ToList();
            return new Dictionary<string, object> {
                { "where", where }, { "key", key }, { "code", code.ToString("x8") }, { "name", i.Name.Length > 0 ? i.Name : listed?.Name ?? "" }, { "kind", listed?.Folder ?? "not in the item list" }, { "count", i.Count },
                { "use", (i.Equipped != 0 && where == Bag ? weapon ? "in the hand" : "worn" : "") }, { "palette", Places(on[0] | on[1] | on[2]) },
                { "grind", i.Grind }, { "element", ElementName(e.Element) }, { "percent", e.Percent }, { "pp", weapon ? BagFile.PpLeft(i) : 0 }, { "ppFull", weapon ? BagFile.PpFull(i) : 0 },
                { "stars", weapon ? BagFile.Stars(code) + 1 : 0 }, { "rank", Ranks(code) }, { "arts", string.Join(", ", linked) }, { "artLevel", i.ArtLevel }, { "mark", Mark(i) }, { "odd", odd }, { "note", note } };
        }

        /// <summary>What makes one thing another than its neighbour, to find it again where things have no number (the storage).</summary>
        static string Mark(BagItem i) => string.Join(",", new object[] { (uint)i.Code, i.Count, i.Grind, i.GrindLimit, i.CritAtp, i.CritElement, i.Element, i.ElementPercent, i.PpUsed, i.Disc, i.ArtLevel, string.Join("/", i.Technics ?? new List<int>()) }) + (string.IsNullOrEmpty(i.DiscCode) ? "" : "," + i.DiscCode);

        List<Dictionary<string, object>> RowsOf(Account a, Character c, RoomShop shop, List<Dictionary<string, object>> log)
        {
            var rows = new List<Dictionary<string, object>>();
            var gifts = log.Where(x => Str(x, "kind") == "gave" && !Undone(log, x)).ToList();
            string Note(BagItem i, string where) => gifts.LastOrDefault(g => Str(g, "code") == ((uint)i.Code).ToString("x8") && (where != Bag || !(g["into"] is Dictionary<string, object> into) || Num(into, "id") == i.Id || Num(into, "id") == 0)) is Dictionary<string, object> gift
                ? "given with this window on " + Str(gift, "when").Split(' ')[0] : "";
            var bag = c.Items.Now;
            foreach (var i in bag) { string note = Note(i, Bag); rows.Add(Row(c, i, Bag, i.Id, Odd(c, i, bag, note.Length > 0), note)); }
            var stored = c.MagStored.Now;
            for (int n = 0; n < stored.Length; n++) { string note = Note(stored[n], Stored); rows.Add(Row(c, stored[n], Stored, n, Odd(c, stored[n], null, note.Length > 0), note)); }
            foreach (var d in Storage.Unnamed(c))
                rows.Add(new Dictionary<string, object> { { "where", Unknown }, { "key", 0 }, { "code", Str(d, "item") }, { "name", Str(d, "name").Trim() }, { "kind", "not in the item list" }, { "count", Math.Max(1, (int)Num(d, "count")) }, { "use", "" }, { "palette", "" }, { "grind", (int)Num(d, "grind") },
                    { "element", ElementName((int)Num(d, "element")) }, { "percent", (int)Num(d, "elementPercent") }, { "pp", 0 }, { "ppFull", 0 }, { "stars", 0 }, { "rank", "" }, { "arts", "" }, { "artLevel", 0 }, { "mark", "" }, { "odd", "The server doesn't know this item." }, { "note", "lies in the storage, the player doesn't see it" } });
            for (int place = 0; place < RoomShop.Places; place++)
                if (shop.At(place) is ShopSlot s) { var row = Row(c, s.Item, Shop, place, Odd(c, s.Item, null, false), "for sale at " + s.Price + " Meseta" + (c.RoomShop ? "" : ", the shop is closed")); row["no"] = s.No; rows.Add(row); }
            foreach (var i in c.Aside.Now) rows.Add(Row(c, i, Aside, i.Id, Odd(c, i, null, false), "kept back by the server until it knows the item or the bag has room"));
            return rows;
        }

        Dictionary<string, object> Mag(string xuid, Character c)
        {
            var names = new[] { "Striking", "Ranged", "TECHNIC", "Armor", "Combat" };
            return new Dictionary<string, object> { { "name", c.MagName }, { "form", c.MagForm }, { "partner", Storage.MagIsPartner(c) }, { "level", Storage.MagLevel(c) }, { "meseta", c.MagMeseta }, { "fed", storage.LastFeed(xuid, c) }, { "card", c.MagCardHeld },
                { "stats", names.Select((n, i) => (object)new Dictionary<string, object> { { "name", n }, { "level", (i < c.MagStats.Count ? c.MagStats[i] : 0) / 100 }, { "points", (i < c.MagStats.Count ? c.MagStats[i] : 0) % 100 } }).ToList() } };
        }

        // ---- what can't be right by the server's own rules. It only marks: an old or converted thing of our own can look odd as well.

        static bool Gun(uint code) { int family = MagTypes.ShootsAs(code); return code >> 24 == BagFile.WeaponType && family >= FirstGun && family <= LastGun; }
        static bool Strikes(uint code) => code >> 24 == BagFile.WeaponType && BagFile.DetailOf(code) != null && BagFile.TailByte(code, ShotKindAt) == 0 && !Gun(code);
        static bool Technic(uint code) => code >> 24 == BagFile.WeaponType && BagFile.DetailOf(code) != null && BagFile.TailByte(code, ShotKindAt) == TechKind;

        /// <summary>The guns whose own element counts (sheets/element_drops.json guns kinds): rifle, shotgun, longbow, laser cannon, twin handguns, handgun, crossbow, machinegun; no launcher, no cards and no MAG.</summary>
        static readonly int[] ElementGuns = { 14, 15, 16, 18, 19, 20, 21, 23 };
        static readonly HashSet<uint> Mags = new HashSet<uint>(MagTypeRows.All.SelectMany(m => new[] { m.Code, m.Old }));
        static HashSet<uint> made;
        /// <summary>What the synthesis can give an element, the R-Mags among it: right with one, whatever its kind.</summary>
        static bool MadeWithOne(uint code) => (made ?? (made = new HashSet<uint>(Synthesis.Recipes.SelectMany(r => r.Outputs).Where(o => o.Element > 0).Select(o => o.Product & 0xFFFFFF00)))).Contains(code & 0xFFFFFF00);
        static int SynthesisMost() => Synthesis.ElementRows.SelectMany(r => r.Percents).DefaultIfEmpty(0).Max();

        /// <summary>The most percent of an element a thing of this kind can have of its own; 0: none. Striking weapons as the synthesis rolls it (synthesis.json element_rows), guns 50, line shields 100.</summary>
        public static int MostPercent(uint code) => Gun(code) ? Array.IndexOf(ElementGuns, (int)(code >> 16 & 0xFF)) >= 0 && !Mags.Contains(code) ? GunMostPercent : 0 : Strikes(code) ? SynthesisMost() : code >> 24 == BagFile.LineType ? ShieldMostPercent : 0;

        string Odd(Character c, BagItem i, BagItem[] bag, bool given)
        {
            uint code = (uint)i.Code;
            var why = new List<string>();
            bool weapon = code >> 24 == BagFile.WeaponType;
            if (Storage.Listed(code) == null && !BagFile.IsFixed(code) && code != InfinityDiscRows.Item) return "There is no such item in the item list.";
            int most = BagFile.StackMax(code);
            if (i.Count < 1) why.Add("a count of " + i.Count);
            else if (i.Count > most) why.Add(i.Count + " in one place, at most " + most + " fit");
            if (i.Grind != 0 && !weapon) why.Add("ground, but it is no weapon");
            else if (i.Grind < 0 || i.Grind > Math.Max(BagFile.MaxGrind(i), 0)) why.Add("ground to +" + i.Grind + ", it can only have +" + BagFile.MaxGrind(i));
            if (i.Element < 0 || i.Element > 6) why.Add("an element that doesn't exist");
            else if (i.Element > 0)
            {
                int kind = Math.Max(MostPercent(code), MadeWithOne(code) ? SynthesisMost() : 0), top = kind + (weapon ? i.CritElement : 0);
                if (kind == 0) why.Add("an element, which this kind never has");
                else if (i.ElementPercent > top || i.ElementPercent < 1) why.Add(i.ElementPercent + "% element, this kind has 1 to " + top + "%");
            }
            if (bag != null && bag.Count(x => x.Id == i.Id) > 1) why.Add("two things in the bag have the same number");
            if (bag != null && i.Equipped != 0 && c.Block.Length > 0)
            {
                int job = BagFile.JobOf(c);
                bool may = weapon ? BagFile.CanWield(code, job) : code >> 24 != BagFile.LineType || BagFile.DetailOf(code) == null || (R.U16(BagFile.DetailData(code), LineClassesAt) >> job & 1) != 0;
                if (!may) why.Add((weapon ? "in the hand of a " : "worn by a ") + TypeName(c) + ", who can't use it");
            }
            if (!given && !Obtainable(code)) why.Add("nothing in the game gives it: no shop, drop, reward or synthesis");
            return why.Count == 0 ? "" : char.ToUpperInvariant(why[0][0]) + string.Join("; ", why).Substring(1) + ".";
        }

        static readonly object sourcesGate = new object();
        static HashSet<uint> sources;
        static DateTime sourcesOf;

        /// <summary>Whether anything gives this item, by the list the server writes at every start (dev/All Items.json: shops, drops, rewards, starting bags), the creatures' own lists beside it, the synthesis, the clear items, the casino and the arts' discs. Without that list everything counts as obtainable.</summary>
        bool Obtainable(uint code)
        {
            string p = Path.Combine(devDir, "All Items.json");
            lock (sourcesGate)
            {
                try
                {
                    var at = File.Exists(p) ? File.GetLastWriteTimeUtc(p) : default(DateTime);
                    if (at == default(DateTime)) return true;
                    if (sources == null || at != sourcesOf)
                    {
                        var s = new HashSet<uint>();
                        foreach (var o in (IEnumerable)Json().DeserializeObject(File.ReadAllText(p)))
                            if (o is Dictionary<string, object> d && d.TryGetValue("usedIn", out var u) && u is ICollection used && used.Count > 0 && uint.TryParse(Str(d, "item"), System.Globalization.NumberStyles.HexNumber, null, out uint c)) s.Add(c & 0xFFFFFF00);
                        foreach (var r in Synthesis.Recipes) { s.Add(r.Product & 0xFFFFFF00); foreach (var x in r.Outputs) s.Add(x.Product & 0xFFFFFF00); foreach (var m in r.Materials) { s.Add(m.Item & 0xFFFFFF00); foreach (var x in m.Choices) s.Add(x & 0xFFFFFF00); } }
                        foreach (var x in ClearItemRows.Rows.SelectMany(r => r.Given).SelectMany(g => g)) s.Add(x.Code & 0xFFFFFF00);
                        foreach (var x in UnusedWeaponRows.Drops.Select(d => d.Code).Concat(AotiWeaponRows.Drops.Select(d => d.Code)).Concat(UnitSourceRows.Drops.Select(d => d.Code)).Concat(PspiArtRows.Drops.Select(d => d.Code))) s.Add(x & 0xFFFFFF00);      // dropped by the server's own lists, which All Items.json doesn't name
                        foreach (var x in CasinoRules.Prizes) s.Add(x.Code & 0xFFFFFF00);
                        foreach (var x in Zones.PhotonArts) s.Add(x.Disk & 0xFFFFFF00);
                        foreach (var x in Zones.Starter) s.Add(x.Code & 0xFFFFFF00);
                        foreach (var x in Zones.ClassPicks.SelectMany(k => k.Items)) s.Add(x & 0xFFFFFF00);
                        foreach (var x in Loot.RewardRows()) s.Add(x.Code & 0xFFFFFF00);
                        s.Add(InfinityDiscRows.Item & 0xFFFFFF00);
                        s.Add(Systems.FixedItem & 0xFFFFFF00);
                        sources = s; sourcesOf = at;
                    }
                }
                catch (Exception e) when (e is IOException || e is ArgumentException || e is InvalidOperationException || e is UnauthorizedAccessException) { return true; }      // being written at this moment
                return sources.Contains(code & 0xFFFFFF00);
            }
        }

        /// <summary>Everything that looks odd on this server, player by player. Simulated players are left out.</summary>
        Dictionary<string, object> OddOnes()
        {
            var found = new List<object>();
            int accounts = 0, characters = 0, things = 0, numbers = 0;
            foreach (var id in storage.AccountIds().Where(x => !Storage.IsSim(x)).Distinct(StringComparer.OrdinalIgnoreCase))
            {
                var a = Copy(id, out _, out _, out _);
                if (a == null) continue;
                accounts++;
                foreach (var c in a.Characters)
                {
                    characters++;
                    var rows = RowsOf(a, c, storage.FillMag(c), Log1(id, c.Slot));
                    things += rows.Count;
                    foreach (var n in StatsView.Odd(c)) { n["where"] = "numbers"; n["kind"] = "Level, points, Meseta"; numbers++; rows.Add(n); }
                    foreach (var r in rows.Where(r => Str(r, "odd").Length > 0)) { r["xuid"] = a.Xuid; r["player"] = a.Gamertag; r["slot"] = c.Slot; r["character"] = c.Name; found.Add(r); }
                }
            }
            var answer = Answer(true, (found.Count - numbers) + " of " + things + " things and " + numbers + " number" + (numbers == 1 ? "" : "s") + " of levels, points or Meseta look odd (" + characters + " characters of " + accounts + " players).");
            answer["rows"] = found;
            return answer;
        }

        // ---- what can be given

        /// <summary>Why this item is not offered, null when it is: what the game's own check of an item would refuse (823DF680), what has no name, and what everybody holds already.</summary>
        static string NotOffered(Shops.CatalogItem i)
        {
            if (i == null) return "it isn't in the item list";
            if (BagFile.IsFixed(i.Code)) return "everybody has it already";
            if (MagTypes.Gone(i.Code)) return "it goes by another number now";
            if (WeaponNumbers.TooHigh(i.Code)) return "the game has no place for a weapon with this number yet";      // added 2026-12-30
            if (i.Name.Length == 0 || i.Name == "Un-named item") return "it has no name";
            uint type = i.Code >> 24;
            if (type == BagFile.MesetaCategory) return "it is Meseta";
            if (BagFile.DetailOf(i.Code) == null) return "the game has no numbers for it";
            if (type == BagFile.WeaponType && BagFile.PpFull(i.Code) == 0 && !Strikes(i.Code)) return "it has no PP";
            if (type == BagFile.ConsumableType && BagFile.TailByte(i.Code, StackAt) == 0 && BagFile.TailByte(i.Code, StackAt + 1) == 0 && BagFile.StackMax(i.Code) <= 1) return "the game itself refuses it";
            return null;
        }

        Dictionary<string, object> Items()
        {
            var r = Answer(true, "");
            r["items"] = Storage.Everything().Where(i => NotOffered(i) == null).Select(i =>
            {
                var own = ElementOf(new BagItem { Code = i.Code });
                bool weapon = i.Code >> 24 == BagFile.WeaponType;
                return (object)new Dictionary<string, object> { { "code", i.Code.ToString("x8") }, { "name", i.Name }, { "kind", i.Folder }, { "stack", BagFile.StackMax(i.Code) }, { "grind", weapon ? Math.Min(MostGrind, BagFile.MaxGrind(i.Code)) : 0 },
                    { "most", MostPercent(i.Code) }, { "ownElement", ElementName(own.Element) }, { "ownPercent", own.Percent }, { "stars", weapon ? BagFile.Stars(i.Code) + 1 : 0 }, { "rank", Ranks(i.Code) }, { "source", Obtainable(i.Code) } };
            }).ToList();
            return r;
        }

        // ---- one step at a time, on the account as it is at that moment

        enum Then { Done, Wait, Again, No }
        sealed class Step { public Then Then; public string Text = ""; public static Step Done(string t = "") => new Step { Text = t }; public static Step Wait(string t) => new Step { Then = Then.Wait, Text = t }; public static Step Again(string t = "") => new Step { Then = Then.Again, Text = t }; public static Step No(string t) => new Step { Then = Then.No, Text = t }; }
        sealed class Held { public Account A; public Character C; public ILivePlayer Game; public bool Playing; }

        /// <summary>A step is tried until it is done or refused; one that has to wait for the player (a fight, a loading screen) for some seconds, and nobody is held in between.</summary>
        Step Work(string xuid, int slot, Func<Held, Step> step)
        {
            var until = DateTime.UtcNow.AddSeconds(WaitSeconds);
            while (true)
            {
                Step r = null;
                bool game = false;
                with(xuid, (a, playing, live) =>
                {
                    var c = a?.InSlot(slot);
                    if (c == null) { r = Step.No("There is no such character any more."); return; }
                    var h = new Held { A = a, C = c, Playing = playing, Game = playing ? live(c) : null };
                    game = h.Game != null;
                    r = h.Game?.Between is string late ? Step.Wait(late) : step(h);
                });
                if (r == null) return Step.No("The account can't be reached.");
                if (r.Then == Then.Done || r.Then == Then.No) return r;
                if (DateTime.UtcNow > until) return Step.No(r.Text);
                if (r.Then == Then.Wait || game) Thread.Sleep(r.Then == Then.Wait ? RetryMs : SettleMs);      // after putting away: the game has done it before the next step begins
            }
        }

        /// <summary>The change into the saves now: a player in the game on their own turn (the file at once, MongoDB beside it), anybody else into both.</summary>
        string Save(Held h) => h.Playing ? storage.SaveToFile(h.A) ? null : "the file on the disk couldn't be written yet, the server tries again" : storage.WriteAway(h.A);

        string Ready() => storage.Answers() ? null : "The database (MongoDB) isn't answering, so nothing can be changed now: the change would be lost. Start MongoDB" + (serverRuns ? "" : " (or the server)") + " and try again.";

        static string Player(Account a) => a.Gamertag.Length > 0 && a.Gamertag != a.Xuid ? a.Gamertag : a.Xuid;
        static string Whose(Held h) => h.C.Name + " (" + Player(h.A) + ")";

        static string Words(BagItem i, int count) => count + " " + i.Name + (i.Grind > 0 ? " +" + i.Grind : "") + (i.Element > 0 ? " (" + ElementName(i.Element) + " " + i.ElementPercent + "%)" : "");

        // ---- giving

        /// <summary>Into the bag as a shop puts it there, which is how the game's own bag does it (Lobby.AddAsShopDoes): onto the first stack when it fits, else a place of its own. False: no room.</summary>
        static bool ToBag(Character c, BagItem thing, int count, bool go, out BagItem into)
        {
            uint code = (uint)thing.Code;
            int limit = BagFile.StackMax(code);
            into = null;
            if (count > limit || count < 1) return false;
            var first = limit > 1 ? c.Items.FirstOrDefault(i => i.Code == thing.Code) : null;
            if (first != null && first.Count + count <= limit) { into = first; if (go) first.Count += count; return true; }
            if (first != null && !BagFile.NewStack(code)) return false;
            if (c.Items.Count >= BagFile.MaxItems - BagFile.Lent(c)) return false;
            into = thing.Copy(count);
            if (!go) return true;
            into.Id = BagFile.NewId(c);
            c.Items.Add(into);
            BagFile.KeepOffPalette(c, into);      // only in the bag: the player puts it on
            return true;
        }

        /// <summary>Into the storage as the player stores it (Lobby.MagStore). False: it is full.</summary>
        bool ToStorage(Character c, BagItem thing, int count, bool go)
        {
            var stored = storage.MagItems(c);
            int limit = BagFile.StackMax((uint)thing.Code);
            var onto = limit <= 1 ? null : stored.FirstOrDefault(x => x.Code == thing.Code && x.Count + count <= limit);
            if (onto == null && stored.Count + Storage.Unnamed(c).Count >= MagActs.Capacity) return false;
            if (!go) return true;
            if (onto != null) onto.Count += count; else stored.Add(thing.Copy(count));
            storage.SaveMagItems(c, stored);
            return true;
        }

        Dictionary<string, object> Give(Dictionary<string, object> q)
        {
            if (Ready() is string down) return Answer(false, down);
            if (!uint.TryParse(Str(q, "code"), System.Globalization.NumberStyles.HexNumber, null, out uint code)) return Answer(false, "No item was chosen.");
            var listed = Storage.Listed(code);
            if (NotOffered(listed) is string not) return Answer(false, "This item can't be given: " + not + ".");
            int count = (int)Num(q, "count"), grind = (int)Num(q, "grind"), element = (int)Num(q, "element"), percent = (int)Num(q, "percent"), stack = BagFile.StackMax(code);
            if (count < 1 || count > stack) return Answer(false, stack == 1 ? listed.Name + " can only be given one at a time." : "At most " + stack + " " + listed.Name + " fit in one place, so that many can be given at once.");
            int top = code >> 24 == BagFile.WeaponType ? Math.Min(MostGrind, BagFile.MaxGrind(code)) : 0, most = MostPercent(code);
            if (grind < 0 || grind > top) return Answer(false, top == 0 ? listed.Name + " can't be ground." : listed.Name + " can be ground to at most +" + top + ".");
            if (element < 0 || element > 6) return Answer(false, "There is no such element.");
            if (element > 0 && most == 0) return Answer(false, listed.Name + " can't have an element of its own.");
            if (element > 0 && (percent < 1 || percent > most)) return Answer(false, "The element of " + listed.Name + " can have 1 to " + most + " percent.");
            var thing = new BagItem { Code = code, Name = listed.Name, Type = (int)(code >> 24), Count = count, Grind = grind, Element = element, ElementPercent = element > 0 ? percent : 0 };
            bool go = Yes(q, "go");
            string xuid = Str(q, "xuid");
            int slot = (int)Num(q, "slot");
            Dictionary<string, object> answer = null;
            var done = Work(xuid, slot, h =>
            {
                bool bag = ToBag(h.C, thing, count, false, out _);
                if (!bag && !storage.MagSettled(h.C)) return Step.Wait("Their bag has no room and their storage can't be used just now.");
                if (!bag && !ToStorage(h.C, thing, count, false)) return Step.No("Nothing was given: neither the bag nor the storage of " + h.C.Name + " has room for it.");
                string seen = bag ? h.Game != null ? "They are in the game and have it in their bag at once." : h.Playing ? "They are in the game with another character and find it when they play this one." : "They aren't in the game and find it in their bag when they come in."
                    : "Their bag has no room for it, so it goes into their storage. " + (h.Game != null ? h.Game.InOwnRoom ? "They see it there when they come into their room the next time." : "They see it there when they come into their room." : "They find it there when they come in.");
                if (!go) { answer = Answer(true, "Give " + Words(thing, count) + " to " + Whose(h) + "?\n\n" + seen + (bag ? " It only lies there; they put it on themselves." : "")); return Step.Done(); }
                string backup = storage.KeepBefore(h.A, h.C, h.Playing);
                var line = Line("gave", h, thing, count, bag ? Bag : Stored);
                line["backup"] = Path.GetFileName(backup);
                line["alike"] = h.C.Items.Count(i => Same(i, thing) && Untouched(h.C, i));
                Write(line);
                BagItem into = null;
                if (bag) ToBag(h.C, thing, count, true, out into); else ToStorage(h.C, thing, count, true);
                string missing = Save(h);
                if (missing != null && !h.Playing)
                {
                    if (bag) TakeAgain(h.C, into, count);
                    Write(Note("not done", line, missing));
                    return Step.No("Nothing was given: " + missing + ".");
                }
                if (bag) { h.Game?.Got(into, count, 0); Write(Note("into", line, "", new Dictionary<string, object> { { "id", into.Id }, { "count", into.Count } })); }
                Log.Info("inventory manager: gave " + Whose(h) + " " + Words(thing, count) + ", into the " + (bag ? Bag : Stored) + (h.Game != null ? ", in the game in " + h.Game.Place : ""));
                answer = Answer(true, "Given: " + Words(thing, count) + " to " + Whose(h) + ". " + seen + (missing != null ? " (" + missing + ")" : ""));
                return Step.Done();
            });
            return done.Then == Then.Done ? answer : Answer(false, done.Text.StartsWith("Nothing") || !go ? done.Text : "Nothing was given. " + done.Text);
        }

        static void TakeAgain(Character c, BagItem into, int count) { if (into.Count > count) into.Count -= count; else c.Items.Remove(into); }

        /// <summary>The same kind of thing, whatever its number: what makes it worth something is alike.</summary>
        static bool Same(BagItem a, BagItem b) => a.Code == b.Code && a.Grind == b.Grind && a.GrindLimit == b.GrindLimit && a.CritAtp == b.CritAtp && a.CritElement == b.CritElement && a.Element == b.Element && a.ElementPercent == b.ElementPercent && a.Disc == b.Disc && (a.DiscCode ?? "") == (b.DiscCode ?? "") && a.ArtLevel == b.ArtLevel;
        /// <summary>Lies in the bag as it came: not worn, on no palette place, full, nothing linked.</summary>
        static bool Untouched(Character c, BagItem i) => i.Equipped == 0 && i.PpUsed == 0 && i.Technics.All(t => t == 0) && !OnPalette(c, i);

        // ---- deleting

        Dictionary<string, object> Delete(Dictionary<string, object> q)
        {
            if (Ready() is string down) return Answer(false, down);
            string xuid = Str(q, "xuid"), reason = Str(q, "reason").Trim();
            if (reason.Length > MostReason) reason = reason.Substring(0, MostReason);
            int slot = (int)Num(q, "slot");
            bool go = Yes(q, "go");
            var picks = (q.TryGetValue("picks", out var p) && p is IEnumerable list ? list.OfType<Dictionary<string, object>>() : new Dictionary<string, object>[0]).ToList();
            const int MostPicks = 20;
            if (picks.Count == 0) return Answer(false, "Nothing was chosen.");
            if (picks.Count > MostPicks) return Answer(false, "At most " + MostPicks + " things can be deleted at once.");
            string who = "";
            var words = new List<string>();
            foreach (var pick in picks)      // all of it looked at first: one that can't go is said before anything is asked
            {
                string one = "";
                var r = Work(xuid, slot, h => { who = Whose(h); return Find(h, pick, out var item, out _, out string why) ? Step.Done(one = Words(item, (int)Num(pick, "delete")) + (Str(pick, "where") == Bag ? "" : ", in the " + (Str(pick, "where") == Unknown ? Stored : Str(pick, "where")))) : Step.No(why); });
                if (r.Then != Then.Done) return Answer(false, "Nothing was deleted. " + r.Text);
                words.Add(one);
            }
            if (!go) return Answer(true, "Delete this from " + who + "?\n\n  " + string.Join("\n  ", words) + "\n\nA copy is kept, and it can be put back at any time under Changes. What they have in the hand or on the palette is put away first.");
            var said = new List<string>();
            bool all = true;
            string backup = null;
            for (int n = 0; n < picks.Count; n++)
            {
                var r = DeleteOne(xuid, slot, picks[n], reason, ref backup);
                if (r.Then != Then.Done) all = false;
                said.Add((r.Then == Then.Done ? "Deleted: " + words[n] + "." : "Not deleted: " + words[n] + ".") + (r.Text.Length > 0 ? " " + r.Text : ""));
            }
            return Answer(all, string.Join("\n", said));
        }

        /// <summary>The thing a row of the window meant, as it is now. In the storage things have no numbers: the place and what it is have to agree, or just one other place holds the very same.</summary>
        bool Find(Held h, Dictionary<string, object> pick, out BagItem item, out int at, out string why)
        {
            string where = Str(pick, "where"), mark = Str(pick, "mark");
            long key = Num(pick, "key");
            int count = (int)Num(pick, "delete");
            uint.TryParse(Str(pick, "code"), System.Globalization.NumberStyles.HexNumber, null, out uint code);
            item = null; at = -1; why = null;
            if (where == Bag || where == Aside) item = (where == Bag ? h.C.Items : h.C.Aside).FirstOrDefault(i => i.Id == key && (uint)i.Code == code);
            else if (where == Stored)
            {
                if (!storage.MagSettled(h.C)) { why = "Their storage can't be used just now."; return false; }
                var stored = storage.MagItems(h.C).Now;
                at = key >= 0 && key < stored.Length && Mark(stored[key]) == mark ? (int)key : Array.FindIndex(stored, x => Mark(x) == mark);
                item = at < 0 ? null : stored[at];
            }
            else if (where == Shop) { why = storage.TakeOutOfShop(h.A, h.C, (int)key, Num(pick, "no"), code, count, h.Playing, false, out item); if (why != null) { why = "Not possible: " + why + "."; return false; } return true; }
            else if (where == Unknown)
            {
                storage.MagItems(h.C);
                var odd = Storage.Unnamed(h.C).FirstOrDefault(d => Str(d, "item") == Str(pick, "code") && Str(d, "name").Trim() == Str(pick, "name") && Math.Max(1, Num(d, "count")) == count);
                if (odd == null) { why = Str(pick, "name") + " isn't there any more as the window showed it. Press Refresh."; return false; }
                item = new BagItem { Name = Str(odd, "name").Trim(), Count = count, Code = code };
                return true;
            }
            if (item == null) { why = "It isn't there any more as the window showed it: used, sold, moved or changed meanwhile. Press Refresh."; return false; }
            if (count < 1 || count > item.Count) { why = "There are only " + item.Count + " " + item.Name + " now. Press Refresh."; return false; }
            if (where == Bag && BagFile.IsFixed(item)) { why = "Everybody always has the " + item.Name + "; the server would give a new pair at once."; return false; }
            return true;
        }

        Step DeleteOne(string xuid, int slot, Dictionary<string, object> pick, string reason, ref string backup)
        {
            string where = Str(pick, "where"), kept = backup;
            int count = (int)Num(pick, "delete");
            int[] rows = null;      // the palette places it stood on, before it was put away
            bool worn = false;
            int again = 0;
            var r = Work(xuid, slot, h =>
            {
                if (!Find(h, pick, out var item, out int at, out string why)) return Step.No(why);
                if (where == Stored && h.Game != null && h.Game.InOwnRoom) return Step.Wait("They are in their own room, where the storage's list on their screen goes by its places. Ask them to go out, then try again.");
                bool whole = count == item.Count;
                if (where == Bag && h.Game?.Busy(item) is string busy) return Step.Wait(busy);
                if (where == Bag && whole)
                {
                    if (item.Equipped != 0 || LeavesPlace(h.C, item))      // put away, off the palette, saved; the item itself goes in a step of its own
                    {
                        if (++again > 3) return Step.No("They keep taking it up again. It was put away, but it is still there.");
                        kept = kept ?? storage.KeepBefore(h.A, h.C, h.Playing);
                        if (rows == null) { rows = PlacesOf(h.C, item); worn = item.Equipped != 0; }
                        if (item.Equipped != 0) { item.Equipped = 0; Units.ComeOff(h.C, item); h.Game?.PutAway(item); }
                        if (LeavesPlace(h.C, item)) { BagFile.KeepOffPalette(h.C, item); h.Game?.OffPalette(item); }
                        string late = Save(h);
                        if (late != null && !h.Playing) return Step.No("It was not put away: " + late + ".");
                        Log.Info("inventory manager: " + Whose(h) + "'s " + item.Name + " put away" + (rows.Any(x => x != 0) ? " and off the palette" : "") + ", before it is deleted");
                        return Step.Again("It was put away, but it is still there: their game was busy. Try again.");
                    }
                }
                kept = kept ?? storage.KeepBefore(h.A, h.C, h.Playing);
                var line = Line("deleted", h, item, count, where);
                line["backup"] = Path.GetFileName(kept);
                line["reason"] = reason;
                line["whole"] = whole;
                line["worn"] = worn;
                if (rows != null) line["places"] = rows;
                if (where == Unknown) line["code"] = Str(pick, "code");
                Write(line);      // before it goes: nothing is ever gone without a line that has all of it
                string missing = null;
                switch (where)
                {
                    case Bag:
                        if (whole) h.C.Items.Remove(item); else item.Count -= count;
                        missing = Save(h);
                        if (missing == null || h.Playing) h.Game?.Lost(item.Id, count);
                        break;
                    case Aside:
                        if (whole) h.C.Aside.Remove(item); else item.Count -= count;
                        missing = Save(h);
                        break;
                    case Stored:
                        {
                            var stored = storage.MagItems(h.C);
                            if (whole) stored.RemoveAt(at); else stored[at].Count -= count;
                            storage.SaveMagItems(h.C, stored);
                            missing = Save(h);
                            break;
                        }
                    case Shop: missing = storage.TakeOutOfShop(h.A, h.C, (int)Num(pick, "key"), Num(pick, "no"), (uint)item.Code, count, h.Playing, true, out _); break;
                    case Unknown: if (!storage.DropUnnamed(h.C, Str(pick, "code"), item.Name, count)) missing = "it isn't there any more"; break;
                }
                if (missing != null && (!h.Playing || where == Shop || where == Unknown)) { Write(Note("not done", line, missing)); return Step.No("Not possible: " + missing + "."); }
                Log.Info("inventory manager: deleted " + Words(item, count) + " from " + Whose(h) + "'s " + (where == Unknown ? Stored : where) + (reason.Length > 0 ? " (" + reason + ")" : "") + (h.Game != null ? ", in the game in " + h.Game.Place : ""));
                return Step.Done(where == Bag && h.Game != null ? "It is gone from their game too." : where == Stored && h.Playing ? "Their storage shows it the next time they come into their room." : "");
            });
            backup = kept;
            return r;
        }

        // ---- the list of changes, and undoing one

        static readonly object logGate = new object();
        static long lastNo;
        string LogFile => Path.Combine(storage.ChangesFolder, "changes.jsonl");

        static Dictionary<string, object> Line(string kind, Held h, BagItem item, int count, string where)
        {
            var whole = item.Copy(count);
            whole.Id = item.Id; whole.OffPalette = item.OffPalette;
            lock (logGate) lastNo = Math.Max(lastNo + 1, (long)(DateTime.UtcNow - new DateTime(1970, 1, 1, 0, 0, 0, DateTimeKind.Utc)).TotalMilliseconds);
            return new Dictionary<string, object> { { "no", lastNo }, { "when", DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") }, { "kind", kind }, { "player", Player(h.A) }, { "character", h.C.Name }, { "xuid", h.A.Xuid }, { "slot", h.C.Slot },
                { "name", item.Name }, { "code", ((uint)item.Code).ToString("x8") }, { "count", count }, { "grind", item.Grind }, { "element", ElementName(item.Element) }, { "percent", item.ElementPercent }, { "where", where }, { "thing", Json().DeserializeObject(Json().Serialize(whole)) } };
        }

        static Dictionary<string, object> Note(string kind, Dictionary<string, object> about, string text, Dictionary<string, object> into = null)
        {
            var d = new Dictionary<string, object> { { "kind", kind }, { "of", about["no"] }, { "when", DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") }, { "xuid", about["xuid"] }, { "slot", about["slot"] }, { "text", text } };
            if (into != null) d["into"] = into;
            return d;
        }

        void Write(Dictionary<string, object> line)
        {
            lock (logGate)
            {
                Directory.CreateDirectory(storage.ChangesFolder);
                using (var f = new StreamWriter(new FileStream(LogFile, FileMode.Append, FileAccess.Write, FileShare.Read))) { f.WriteLine(Json().Serialize(line)); f.Flush(); }
            }
        }

        List<Dictionary<string, object>> ReadLog()
        {
            var all = new List<Dictionary<string, object>>();
            lock (logGate)
            {
                if (!File.Exists(LogFile)) return all;
                foreach (var l in File.ReadAllLines(LogFile))
                    try { if (l.Length > 0 && Json().Deserialize<Dictionary<string, object>>(l) is Dictionary<string, object> d) all.Add(d); }
                    catch (Exception e) when (e is ArgumentException || e is InvalidOperationException) { }      // half a line: the PC went off in the middle of it
            }
            foreach (var n in all.Where(x => Str(x, "kind") == "into"))
                if (all.FirstOrDefault(x => Num(x, "no") == Num(n, "of") && x.ContainsKey("no")) is Dictionary<string, object> gift) gift["into"] = n["into"];
            foreach (var g in all.Where(x => Str(x, "kind") == "gave" && !x.ContainsKey("into"))) g["into"] = new Dictionary<string, object>();
            return all;
        }
        List<Dictionary<string, object>> Log1(string xuid, long slot) => ReadLog().Where(x => string.Equals(Str(x, "xuid"), xuid, StringComparison.OrdinalIgnoreCase) && Num(x, "slot") == slot).ToList();

        static string UndoneBy(List<Dictionary<string, object>> all, Dictionary<string, object> line) => Str(all.FirstOrDefault(x => x.ContainsKey("of") && Num(x, "of") == Num(line, "no") && Str(x, "kind") != "into"), "kind");
        static bool Undone(List<Dictionary<string, object>> all, Dictionary<string, object> line) => UndoneBy(all, line).Length > 0;

        Dictionary<string, object> Changes(string xuid, long slot)
        {
            var all = xuid.Length > 0 ? Log1(xuid, slot) : ReadLog();
            var r = Answer(true, "");
            r["changes"] = all.Where(x => x.ContainsKey("no")).OrderByDescending(x => Num(x, "no")).Select(x =>
            {
                string by = UndoneBy(all, x);
                return (object)new Dictionary<string, object> { { "no", Num(x, "no") }, { "when", Str(x, "when") }, { "kind", Str(x, "kind") }, { "player", Str(x, "player") }, { "character", Str(x, "character") }, { "name", Str(x, "name") }, { "count", Num(x, "count") }, { "grind", Num(x, "grind") },
                    { "element", Str(x, "element") }, { "percent", Num(x, "percent") }, { "where", Str(x, "where") }, { "reason", Str(x, "reason") }, { "undone", by }, { "can", by.Length > 0 ? "" : Str(x, "kind") == "gave" ? "Take back" : Str(x, "where") == Unknown ? "" : "Put back" } };
            }).ToList();
            return r;
        }

        Dictionary<string, object> Undo(long no, bool go)
        {
            if (Ready() is string down) return Answer(false, down);
            var all = ReadLog();
            var line = all.FirstOrDefault(x => x.ContainsKey("no") && Num(x, "no") == no);
            if (line == null) return Answer(false, "There is no such change in the list.");
            if (UndoneBy(all, line) is string by && by.Length > 0) return Answer(false, by == "not done" ? "This was never done, so there is nothing to undo." : "This was undone already.");
            return Str(line, "kind") == "gave" ? TakeBack(all, line, go) : PutBack(line, go);
        }

        static BagItem Thing(Dictionary<string, object> line)
        {
            var i = Json().ConvertToType<BagItem>(line["thing"]);
            i.Technics = i.Technics ?? new List<int>();
            return i;
        }

        /// <summary>A gift out of the bag again, only while it lies there as it came. It was the last one: a stack that got more on top since is not what was given any more.</summary>
        Dictionary<string, object> TakeBack(List<Dictionary<string, object>> all, Dictionary<string, object> line, bool go)
        {
            var later = all.FirstOrDefault(x => Str(x, "kind") == "gave" && Num(x, "no") > Num(line, "no") && Str(x, "xuid") == Str(line, "xuid") && Num(x, "slot") == Num(line, "slot") && !Undone(all, x));
            if (later != null) return Answer(false, "Only the last gift can be taken back, and " + Str(later, "name") + " was given after this one. Delete the item instead.");
            if (Str(line, "where") != Bag) return Answer(false, "This gift went into the storage. Delete it there instead.");
            var thing = Thing(line);
            int count = thing.Count;
            var into = (Dictionary<string, object>)line["into"];
            Dictionary<string, object> answer = null;
            var done = Work(Str(line, "xuid"), (int)Num(line, "slot"), h =>
            {
                const string Changed = "It isn't in the bag any more as it was given: used, worn, changed, moved or on the palette. Delete it instead, if it has to go.";
                bool stacks = BagFile.StackMax((uint)thing.Code) > 1;
                var item = h.C.Items.FirstOrDefault(i => i.Id == Num(into, "id") && Same(i, thing));
                if (item == null && !stacks)      // it can have got another number at a login (BagFile.Untangle): then one more of the very same must lie there than before the gift
                {
                    var alike = h.C.Items.Where(i => Same(i, thing) && Untouched(h.C, i)).ToList();
                    if (alike.Count == Num(line, "alike") + 1) item = alike.Last();
                }
                if (item == null || item.Equipped != 0 || !stacks && !Untouched(h.C, item) || stacks && item.Count != Num(into, "count") || item.Count == count && OnPalette(h.C, item)) return Step.No(Changed);
                if (h.Game?.Busy(item) is string busy) return Step.Wait(busy);
                if (!go) { answer = Answer(true, "Take " + Words(thing, count) + " back from " + Whose(h) + "?\n\nIt still lies in the bag as it was given."); return Step.Done(); }
                storage.KeepBefore(h.A, h.C, h.Playing);
                var note = Note("taken back", line, "");
                if (item.Count > count) item.Count -= count; else h.C.Items.Remove(item);
                string missing = Save(h);
                if (missing != null && !h.Playing) return Step.No("Not possible: " + missing + ".");
                Write(note);
                h.Game?.Lost(item.Id, count);
                Log.Info("inventory manager: took " + Words(thing, count) + " back from " + Whose(h));
                answer = Answer(true, "Taken back: " + Words(thing, count) + " from " + Whose(h) + ".");
                return Step.Done();
            });
            return done.Then == Then.Done ? answer : Answer(false, "Nothing was taken back. " + done.Text);
        }

        /// <summary>
        /// A deleted thing as it was: into the bag (with its number, if that is free) or the storage. Never into the hand. Back onto its places of the palette only where those are still empty in both hands.
        /// </summary>
        Dictionary<string, object> PutBack(Dictionary<string, object> line, bool go)
        {
            var thing = Thing(line);
            if (Str(line, "where") == Unknown) return Answer(false, "The server doesn't know this item, so it can't be put back. The copy of the account has it: " + Str(line, "backup"));
            int count = thing.Count;
            bool bag = Str(line, "where") == Bag, aside = Str(line, "where") == Aside;
            var places = line.TryGetValue("places", out var pl) && pl is IEnumerable e ? e.Cast<object>().Select(Convert.ToInt32).ToArray() : new int[3];
            Dictionary<string, object> answer = null;
            var done = Work(Str(line, "xuid"), (int)Num(line, "slot"), h =>
            {
                uint code = (uint)thing.Code;
                if (Str(line, "character") != h.C.Name) return Step.No("The character in that place is another one now, " + h.C.Name + ".");
                if (bag && !ToBag(h.C, thing, count, false, out _)) return Step.No("Their bag has no room for it.");
                if (!bag && !aside && !storage.MagSettled(h.C)) return Step.Wait("Their storage can't be used just now.");
                if (!bag && !aside && !ToStorage(h.C, thing, count, false)) return Step.No("Their storage has no room for it.");
                if (!go)
                {
                    answer = Answer(true, "Put " + Words(thing, count) + " back to " + Whose(h) + "?\n\n" + (bag ? "It goes into their bag, not into the hand" + (places.Any(x => x != 0) ? ", and onto its place of the palette if that is still empty." : ".")
                        : aside ? "It is set aside again, as before." : "It goes into their storage" + (Str(line, "where") == Shop ? ", not back into the shop." : ".")));
                    return Step.Done();
                }
                storage.KeepBefore(h.A, h.C, h.Playing);
                BagItem into = null;
                byte rows = 0;
                if (bag)
                {
                    int before = h.C.Items.Count;
                    ToBag(h.C, thing, count, true, out into);
                    if (h.C.Items.Count > before)
                    {
                        if (thing.Id != 0 && !h.C.Items.Any(i => i.Id == thing.Id) && !BagFile.TakenElsewhere(h.C).Contains(thing.Id)) into.Id = thing.Id;
                        rows = OntoPalette(h.C, into, places);
                    }
                }
                else if (aside) { var again = thing.Copy(count); again.Id = thing.Id; h.C.Aside.Add(again); }
                else ToStorage(h.C, thing, count, true);
                string missing = Save(h);
                if (missing != null && !h.Playing) return Step.No("Not possible: " + missing + ".");
                Write(Note("put back", line, ""));
                if (bag) h.Game?.Got(into, count, rows);
                Log.Info("inventory manager: put " + Words(thing, count) + " back to " + Whose(h) + (rows != 0 ? ", on palette place " + Places(rows) : ""));
                answer = Answer(true, "Put back: " + Words(thing, count) + " to " + Whose(h) + (rows != 0 ? ", on palette place " + Places(rows) : "") + ".");
                return Step.Done();
            });
            return done.Then == Then.Done ? answer : Answer(false, "Nothing was put back. " + done.Text);
        }

        /// <summary>Its old places that are empty now; the rows it stands on then, one bit a row.</summary>
        static byte OntoPalette(Character c, BagItem item, int[] places)
        {
            var p = PaletteOf(c);
            int rows = 0;
            if (p == null || p.Length < ListBytes * 3) return 0;
            bool Gone(uint id) => id == 0xFFFFFFFF || !c.Items.Any(i => (uint)i.Id == id && i != item);
            for (int row = 0; row < Rows; row++)
            {
                if (item.Type == BagFile.WeaponType)
                {
                    int list = (places[1] >> row & 1) != 0 ? 1 : (places[0] >> row & 1) != 0 ? 0 : -1;
                    bool both = BagFile.Hand((uint)item.Code) == 0;
                    if (list < 0 || !Gone(At(p, list, row)) || both && !Gone(At(p, 1 - list, row))) continue;
                    var other = c.Items.FirstOrDefault(i => (uint)i.Id == At(p, 1 - list, row) && i != item);
                    if (other != null && BagFile.Hand((uint)other.Code) == 0) continue;      // a two-handed weapon took the row meanwhile
                    W.U32(p, list * ListBytes + row * 4, (uint)item.Id);
                }
                else
                {
                    uint there = CodeAt(p, row);
                    if ((places[2] >> row & 1) == 0 || there != 0 && there != 0xFFFFFFFF && c.Items.Any(i => (uint)i.Code == there && i != item)) continue;
                    W.U32Be(p, ListBytes * 2 + row * 4, (uint)item.Code);
                }
                rows |= 1 << row;
            }
            if (rows == 0) return 0;
            c.Palette = Convert.ToBase64String(p);
            item.OffPalette = 0;
            return (byte)rows;
        }
    }
}
