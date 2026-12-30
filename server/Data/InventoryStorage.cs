using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// What the Player Account Manager's inventory window needs of the saves (added 2026-12-29; InventoryDesk.cs has the rules and the words). A player who isn't in the game: their newest save is read, changed and
    /// written at once to the json file and MongoDB, keeping its number, as a visit to somebody's room does (RoomVisits.cs), so a newer copy on their own PC still counts. A player in the game is never read or
    /// written here: their session's own account is (LobbyInventory.cs).
    /// </summary>
    public sealed partial class Storage
    {
        /// <summary>The program beside the server, while that one doesn't run: MongoDB and the files as the server would open them, but nothing seeded, listed or moved, and no thread that writes by itself.</summary>
        Storage(Settings s, bool beside)
        {
            MagTypes.Settle(s.GameDir);
            dataDir = s.DataDir;
            dir = Path.Combine(s.DataDir, "accounts");
            writer = new Thread(() => { });      // never started: every save is written by the one who asks for it (WriteAway)
            ImportedMissions.DataDir = ContentShare.DataFolder(s.GameDir ?? "");
            if (!string.IsNullOrEmpty(s.MongoUri))
                try
                {
                    var uri = new Uri(s.MongoUri);
                    int port = uri.Port > 0 ? uri.Port : 27017;
                    mongo = new MongoLite(uri.Host, port, s.MongoDb, s.MongoCollection, 3000);
                    mags = new MongoLite(uri.Host, port, s.MongoDb, s.MongoCollection, 3000);
                    mainDatabase = s.MongoDb;
                    magsDatabase = s.MongoDb + MagActs.Database;
                }
                catch (Exception e) { mongo = mags = null; if (!LastRunWithoutMongo(s.DataDir)) MongoMissing = e.Message; }
            string devDir = Path.Combine(Directory.Exists(s.GameDir ?? "") ? s.GameDir : s.DataDir, DevFolder);
            ReadImported(devDir);
            ReadItemEdits(devDir);
        }

        public static Storage Beside(Settings s) => new Storage(s, true);

        /// <summary>Why the database the server uses can't be asked now; null when it can, or when this server keeps its players in files only. A change made in the files alone would be lost: at the next login MongoDB's counts.</summary>
        public string MongoMissing { get; private set; }

        /// <summary>What the last server run said it keeps its players in.</summary>
        static bool LastRunWithoutMongo(string dataDir)
        {
            try
            {
                string p = Path.Combine(dataDir, "server.log");
                if (!File.Exists(p)) return true;
                using (var r = new StreamReader(new FileStream(p, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete)))
                    for (string l; (l = r.ReadLine()) != null;)
                    {
                        if (l.Contains("player data: json files")) return true;
                        if (l.Contains("player data: MongoDB")) return false;
                    }
            }
            catch (IOException) { }
            return false;
        }

        public void CloseBeside() { mongo?.Dispose(); mags?.Dispose(); }

        public string DataFolder => dataDir;

        /// <summary>Whether MongoDB answers at this moment (true without one).</summary>
        public bool Answers()
        {
            if (mongo == null) return MongoMissing == null;
            try { lock (gate) mongo.FindById("nobody"); return true; }
            catch { return false; }
        }

        /// <summary>One account that nobody plays, held while work reads or changes it: its login waits for the end of it. work gets null when there is no such account.</summary>
        public void Away(string xuid, Action<Account> work)
        {
            lock (RoomGate(xuid)) lock (AccountLock(xuid)) work(AwayAccount(xuid));
        }

        /// <summary>The newest copy of an account nobody plays: the one the visitors of a room of theirs share, else read from the saves.</summary>
        Account AwayAccount(string xuid)
        {
            List<uint> theirs;
            lock (roomsGate) theirs = rooms.Values.Where(r => string.Equals(r.Xuid, xuid, StringComparison.OrdinalIgnoreCase)).Select(r => r.Room).ToList();
            foreach (var room in theirs)
            {
                var used = RoomInUse(room);
                var whose = used == null ? null : AccountOf(used);
                if (whose != null && string.Equals(whose.Xuid, xuid, StringComparison.OrdinalIgnoreCase) && whose.InSlot(used.Slot) == used && !Behind(whose)) return whose;
            }
            bool waits;
            lock (saves) waits = dueReal.ContainsKey(xuid) || dueSim.ContainsKey(xuid);
            var a = AccountToRead(xuid);
            if (a == null || waits || mongo == null || !SaveThere(PathFor(xuid))) return a;
            try
            {
                var file = Serializer().Deserialize<Account>(ReadSave(PathFor(xuid)));
                if (file != null && file.SaveNumber == a.SaveNumber) BringMagCopies(a, file);      // MongoDB's record has no copy of the mags; without this the file would lose its own
            }
            catch (Exception e) when (e is ArgumentException || e is InvalidOperationException || e is IOException) { Log.Warn("account " + xuid + "'s file: " + e.Message); }
            return a;
        }

        /// <summary>
        /// An account nobody plays, changed, into the file and MongoDB now. Its number stays (TakeSave, playing false). Null when both have it; else what is missing, in words. Called inside Away.
        /// </summary>
        public string WriteAway(Account a)
        {
            if (a.Closed) return "somebody signed in with this account meanwhile";
            if (AccountRemoval.DeletedAt(dataDir, a.Xuid) > a.SaveNumber) return "something was deleted from this account meanwhile";
            lock (writing)
            {
                TakeSave(a, playing: false);
                Snapshot s;
                lock (saves) { var due = IsSim(a.Xuid) ? dueSim : dueReal; if (!due.TryGetValue(a.Xuid, out s)) return null; }
                bool ok = WriteNow(s.Xuid, s.Body, s.Number);
                lock (saves)
                {
                    var due = IsSim(a.Xuid) ? dueSim : dueReal;
                    if (due.TryGetValue(s.Xuid, out var d) && d == s) due.Remove(s.Xuid);      // not taken: it isn't tried again either, the window says that nothing was changed
                    if (ok && (!written.TryGetValue(s.Xuid, out var w) || w < s.Number)) written[s.Xuid] = s.Number;
                }
                bool file;
                try { file = ReadSave(PathFor(s.Xuid)) == NewestShops(s.Xuid, s.Body); } catch (Exception e) when (e is IOException || e is UnauthorizedAccessException) { file = false; }
                if (!ok) RoomsForgotten(a.Xuid);
                return ok && file ? null : !ok ? "the database didn't take it" : "the file on the disk couldn't be written";
            }
        }

        /// <summary>Another copy of the account to read from, with each mag's storage, stats, Meseta and shop as MongoDB has them; nothing is ever written from it.</summary>
        public Account CopyToRead(Account a)
        {
            var r = Serializer().Deserialize<Account>(BodyOf(a));
            r.Xuid = a.Xuid;
            Stamp(r);
            foreach (var c in r.Characters) { c.View = true; c.MagFolder = a.InSlot(c.Slot)?.MagFolder ?? ""; c.MagCardHeld = a.InSlot(c.Slot)?.MagCardHeld ?? false; }
            return r;
        }

        /// <summary>The rest of a CopyToRead that only MongoDB has: asked for afterwards, when the account itself isn't held any more.</summary>
        public RoomShop FillMag(Character c)
        {
            MagStatusOf(c);
            MagItems(c);
            MagMesetaOf(c);
            return c.RoomId == 0 && c.Shop == null ? new RoomShop() : ShopOf(c);
        }

        /// <summary>
        /// The account as it is before a change, kept in the data folder's item-changes\backups: what the file and MongoDB hold, for a player in the game what the server has in memory, and the mag's own document.
        /// </summary>
        public string KeepBefore(Account a, Character c, bool playing)
        {
            var d = new Dictionary<string, object> { { "when", DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") }, { "account", Serializer().DeserializeObject(BodyOf(a)) } };
            if (!playing && SaveThere(PathFor(a.Xuid))) d["file"] = Serializer().DeserializeObject(ReadSave(PathFor(a.Xuid)));
            if (mongo != null)
                try
                {
                    lock (gate)
                    {
                        if (!playing) d["mongo"] = mongo.FindById(a.Xuid);
                        if (c != null && mags != null) { string home = MagHome(new Character { View = true, Xuid = a.Xuid, Slot = c.Slot, Name = c.Name, MagKey = c.MagKey, MagFolder = c.MagFolder }); d["mag " + home] = MagDoc(home); }
                    }
                }
                catch (Exception e) when (playing) { d["mongo"] = "not answering: " + e.Message; }
            string folder = Path.Combine(ChangesFolder, "backups"), name = a.Xuid;
            foreach (var ch in Path.GetInvalidFileNameChars()) name = name.Replace(ch, '_');
            Directory.CreateDirectory(folder);
            string p = Path.Combine(folder, name + " " + DateTime.Now.ToString("yyyyMMdd-HHmmss-fff") + ".json");
            File.WriteAllText(p, Serializer().Serialize(d));
            return p;
        }

        public string ChangesFolder => Path.Combine(dataDir, "item-changes");

        /// <summary>
        /// Something in a player's shop taken out for good (all of it or some), whoever's turn it is: the same two locks and the same single write as the owner's own changes (RoomShops.cs). Null: done.
        /// </summary>
        public string TakeOutOfShop(Account a, Character c, int place, long no, uint code, int count, bool playing, bool go, out BagItem gone)
        {
            gone = null;
            lock (AccountLock(a.Xuid)) lock (RoomLock(c.RoomId))
            {
                var shop = ReadShop(c, out bool sure);
                if (!sure || !MagSettled(c)) return "their shop can't be read now";
                var slot = shop.At(place);
                if (slot == null || slot.No != no || (uint)slot.Item.Code != code) return "it isn't in their shop any more: sold or taken back";
                if (count < 1 || count > slot.Item.Count) return "their shop has only " + slot.Item.Count + " of it";
                gone = slot.Item.Copy(count);
                if (!go) return null;
                var next = shop.Next();
                next.Out[place] = count == slot.Item.Count ? null : new ShopSlot { No = slot.No, Price = slot.Price, Item = CopyOf(slot.Item, slot.Item.Count - count) };
                if (mongo != null || playing) return WriteOwner(a, c, next, null, null) ? null : "the shop couldn't be written";
                lock (shopGate) newest[next.Id] = next;
                c.Shop = next;
                return WriteAway(a);
            }
        }

        /// <summary>Entries of a mag's storage the server can't name, as MagItems last read them.</summary>
        public static List<Dictionary<string, object>> Unnamed(Character c) => c.MagOdd ?? new List<Dictionary<string, object>>();

        /// <summary>One of those taken out for good: the list of the others goes to MongoDB with everything else as it was.</summary>
        public bool DropUnnamed(Character c, string code, string name, int count)
        {
            var stored = MagItems(c);
            var odd = Unnamed(c).FirstOrDefault(d => Str(d, "item") == code && Str(d, "name").Trim() == name && Math.Max(1, (int)Number(d, "count")) == count);
            if (odd == null) return false;
            c.MagOdd = c.MagOdd.Where(d => d != odd).ToList();
            SaveMagItems(c, stored);
            return true;
        }

        /// <summary>The folder ("Weapons - Swords") and the name of an item: the server's list, else the imported ones.</summary>
        public static Shops.CatalogItem Listed(uint code)
        {
            var own = Shops.Catalog.FirstOrDefault(x => x.Code == code);
            if (own != null) return own;
            var i = importedItems.FirstOrDefault(x => x.Code == code);
            return i.Name == null ? null : new Shops.CatalogItem { Code = i.Code, Name = i.Name, Folder = i.Category + " - " + i.Type, Price = i.Price, Sell = i.Sell };
        }

        /// <summary>Every item there is, the imported ones too, each number once.</summary>
        public static List<Shops.CatalogItem> Everything() => Shops.Catalog.Select(x => x.Code).Concat(importedItems.Select(x => x.Code)).Distinct().Select(Listed).ToList();

        // ---- what a partner machine was fed last: a small file beside the saves, no field in them

        static readonly object feedsGate = new object();
        string FeedsFile => Path.Combine(dataDir, "mag-feeds.json");

        static string FeedKey(string xuid, Character c) => xuid + ":" + c.Slot + ":" + c.Name;

        public void NoteFeed(string xuid, Character c, string item)
        {
            try
            {
                lock (feedsGate)
                {
                    var all = ReadFeeds();
                    all[FeedKey(xuid, c)] = DateTime.Now.ToString("yyyy-MM-dd HH:mm") + " " + item;
                    TryFile(FeedsFile, Serializer().Serialize(all));
                }
            }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException || e is ArgumentException) { Log.Warn("mags: what " + c.Name + "'s was fed is not noted: " + e.Message); }
        }

        Dictionary<string, object> ReadFeeds() => File.Exists(FeedsFile) ? Serializer().Deserialize<Dictionary<string, object>>(File.ReadAllText(FeedsFile)) : new Dictionary<string, object>();

        /// <summary>"2026-12-29 18:05 Monomate", or nothing.</summary>
        public string LastFeed(string xuid, Character c)
        {
            try { lock (feedsGate) return ReadFeeds().TryGetValue(FeedKey(xuid, c), out var v) ? Convert.ToString(v) : ""; }
            catch (Exception e) when (e is IOException || e is ArgumentException) { return ""; }
        }

        // ---- the proof that a request comes from a program on this very PC

        /// <summary>
        /// The words of a request, signed with a key made from this server's own secret (save_rules.json key-file), which only a program on this PC can read: an address alone would not do, a friend who comes through a tunnel
        /// on this PC has this PC's address too.
        /// </summary>
        public static string Proof(byte[] secret, string words)
        {
            using (var h = new HMACSHA256(secret)) using (var own = new HMACSHA256(h.ComputeHash(Encoding.UTF8.GetBytes("inventory manager"))))
                return Convert.ToBase64String(own.ComputeHash(Encoding.UTF8.GetBytes(words)));
        }

        readonly HashSet<string> asked = new HashSet<string>();
        /// <summary>Whether a request was made in the last minutes and is not one heard before: when is the UTC time in ticks and a mark of its own ("639..., 3f2a").</summary>
        public bool InTime(string when)
        {
            const int Minutes = 2;
            if (!long.TryParse((when ?? "").Split(' ')[0], out long ticks) || Math.Abs(DateTime.UtcNow.Ticks - ticks) > TimeSpan.TicksPerMinute * Minutes) return false;
            lock (asked)
            {
                asked.RemoveWhere(x => DateTime.UtcNow.Ticks - long.Parse(x.Split(' ')[0]) > TimeSpan.TicksPerMinute * Minutes * 2);
                return asked.Add(when);
            }
        }
        /// <summary>The words "when" stands for in a new request.</summary>
        public static string Now() => DateTime.UtcNow.Ticks + " " + Guid.NewGuid().ToString("N");

        public bool Proven(string words, string proof) => key != null && SameBytes(Encoding.ASCII.GetBytes(Proof(key, words)), Encoding.ASCII.GetBytes(proof ?? ""));
    }
}
