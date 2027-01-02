using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// AOTI's T-Mags and R-Mags as weapon types of their own, 1A and 1B (sheets/mag_types.json, added 2026-12-26). While types is 0 they are the wands and machineguns they have been since 0.6.374;
    /// at 1 they have AOTI's own numbers. Every mag a player owns goes by the number that counts now, whatever was saved: each place that reads a saved item number asks Now, both ways, by all eight
    /// digits (01190201 is a wand of the beta's own). Everything else about the item stays: its id (the palette names weapons by it), grind, PP used, element, technics.
    /// </summary>
    public static class MagTypes
    {
        public const int TMag = 0x1A, RMag = 0x1B, Machinegun = 0x17;
        /// <summary>Whether the types, and the left hand, count on this server: the sheet's word and, where there is a game folder, that its patch and item files know them (Settle).</summary>
        public static bool On { get; private set; } = MagTypeRows.On;
        public static bool Left { get; private set; } = MagTypeRows.Left;
        static Dictionary<uint, uint> now = Turned();
        static Dictionary<uint, uint> Turned() => MagTypeRows.All.ToDictionary(m => On ? m.Old : m.Code, m => On ? m.Code : m.Old);

        const string ParamFile = "ga_ItemParam.nbl", ReadFile = "ga_tbl.nbl" /* the game reads its item tables from this one only (2026-12-30) */, PatchFile = "534507E9 - PSU Private Server.patch.toml", TableFile = "534507E9 - Item Manager mags.patch.toml", TMagFile = "itemWeaponParam_26STMag", RMagFile = "itemWeaponParam_27SSMag",
            TypesRow = "0x823DEE54", LeftRow = "0x821DEAC0";
        const int RootAt = 8, HandInFile = 0x51, LeftInFile = 2;

        /// <summary>
        /// Before anything asks for a mag (the first thing Storage does): a game folder whose patch or item files don't have the types would show a player no weapon at all where a mag is. The server then
        /// keeps today's numbers whatever the sheet says, and turns back what was turned: nothing is lost whichever part was put in first, or taken out. Without a game folder (test servers) the sheet's word.
        /// </summary>
        public static void Settle(string gameDir)
        {
            if (!MagTypeRows.On) return;
            string why = null;
            bool left = MagTypeRows.Left;
            try { why = Lacks(gameDir, ref left); }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException || e is InvalidDataException || e is IndexOutOfRangeException || e is ArgumentException) { why = "the game's files can't be read (" + e.Message + ")"; }
            On = why == null;
            Left = On && left;
            now = Turned();
            if (On && Left == MagTypeRows.Left) return;
            if (On) { Log.Warn("mags: the game's files hold the T-Mags in the right hand, so does the server (tools/mag_types.py go puts them in the left)"); foreach (var d in Zones.ItemDetails) d.Tail = HandIn(d.Code, d.Tail); return; }
            Log.Warn("mags: " + why + "; T-Mags and R-Mags stay wands and machineguns until it has them, no mag is lost");
            foreach (var type in typeof(MagTypeRows).Assembly.GetTypes().Where(t => t.Namespace == typeof(MagTypeRows).Namespace && t != typeof(MagTypeRows)))
                foreach (var f in type.GetFields(System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic).Where(f => !f.IsLiteral && f.FieldType.Namespace != "System.Text.RegularExpressions"))
                    TurnRows(f.GetValue(null), 0);
        }

        /// <summary>A file of the game folder, waited for some seconds when something holds it (a virus scan, a copy still running): that must not decide which numbers count.</summary>
        static byte[] Held(string path)
        {
            const int Tries = 40, WaitMs = 250;
            for (int i = 1; ; i++)
                try
                {
                    using (var f = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete)) using (var m = new MemoryStream()) { f.CopyTo(m); return m.ToArray(); }
                }
                catch (Exception e) when (e is IOException || e is UnauthorizedAccessException)
                {
                    if (i == Tries) throw new IOException(Path.GetFileName(path) + " is there but something holds it: " + e.Message);
                    System.Threading.Thread.Sleep(WaitMs);
                }
        }

        static string Lacks(string gameDir, ref bool left)
        {
            string data = string.IsNullOrEmpty(gameDir) || !Directory.Exists(gameDir) ? null : ContentShare.DataFolder(gameDir), param = data == null ? null : Path.Combine(data, File.Exists(Path.Combine(data, ReadFile)) ? ReadFile : ParamFile);
            if (param == null || !File.Exists(param)) return null;
            string patch = Path.Combine(gameDir, "patches", PatchFile), table = Path.Combine(gameDir, "patches", TableFile), rows = File.Exists(patch) ? Encoding.UTF8.GetString(Held(patch)) : null, listed = File.Exists(table) ? Encoding.UTF8.GetString(Held(table)).ToUpperInvariant() : "";
            if (rows != null && rows.IndexOf(TypesRow, StringComparison.OrdinalIgnoreCase) < 0) return "the game's patch doesn't know the weapon types 1A and 1B";
            var pack = NpcViewer.Nbl.Read(Held(param));
            var t = pack.Files.FirstOrDefault(f => f.Name.StartsWith(TMagFile, StringComparison.Ordinal));
            if (t == null || !pack.Files.Any(f => f.Name.StartsWith(RMagFile, StringComparison.Ordinal))) return "the game's item files don't have the weapon types 1A and 1B (tools/mag_types.py go)";
            var missing = MagTypeRows.All.FirstOrDefault(m => IsRMag(m.Code) && !listed.Contains("VALUE = 0X" + m.Code.ToString("X8")));
            if (missing != null) return "the mag table (" + TableFile + ") doesn't list " + missing.Name;
            bool inLeft = pack.Body[t.Pos + (int)NpcViewer.Bin.Be32(pack.Body, t.Pos + RootAt) + HandInFile] == LeftInFile;
            if (inLeft && (!left || rows != null && rows.IndexOf(LeftRow, StringComparison.OrdinalIgnoreCase) < 0)) return "the game's files hold the T-Mags in the left hand, which " + (left ? "the game's patch" : "this server") + " doesn't know";
            left = left && inLeft;
            return null;
        }

        /// <summary>Every item number in the generated tables that is a mag's other one, turned.</summary>
        static void TurnRows(object value, int deep)
        {
            const int Deepest = 6;
            if (value == null || deep > Deepest || value is string) return;
            if (value is HashSet<uint> set) { foreach (var c in set.Where(Gone).ToList()) { set.Remove(c); set.Add(Now(c)); } return; }
            if (value is uint[] codes) { for (int i = 0; i < codes.Length; i++) codes[i] = Now(codes[i]); return; }
            if (value is System.Collections.IDictionary by)      // by item number: a technic weapon's low end (TechnicRows.LowTp), a shield's numbers ...
            {
                if (value.GetType().GetGenericArguments().FirstOrDefault() != typeof(uint)) return;
                foreach (var c in by.Keys.Cast<uint>().Where(Gone).ToList()) { var v = by[c]; by.Remove(c); by[Now(c)] = v; }
                return;
            }
            if (value is System.Collections.IEnumerable many)
            {
                var row = value.GetType().IsArray ? value.GetType().GetElementType() : null;
                if (row == null || row.IsPrimitive || row == typeof(string)) return;
                foreach (var r in many) TurnRows(r, deep + 1);
                return;
            }
            var type = value.GetType();
            if (!type.IsClass || type.Namespace != typeof(MagTypeRows).Namespace) return;
            if (value is Zones.ItemDetail d && Gone(d.Code)) { d.Equip = d.Equip.Substring(0, d.Equip.Length - 2) + (Now(d.Code) >> 8 & 0xFF).ToString("x2"); d.Tail = HandIn(d.Code, d.Tail); }
            foreach (var f in type.GetFields(System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Public))
                if (f.FieldType == typeof(uint)) { uint c = (uint)f.GetValue(value); if (Gone(c)) f.SetValue(value, Now(c)); }
                else if (f.FieldType.IsArray || f.FieldType.Namespace == type.Namespace) TurnRows(f.GetValue(value), deep + 1);
        }

        /// <summary>The number an item goes by now: another one only for the mags.</summary>
        public static uint Now(uint code) { return now.TryGetValue(code, out var v) ? v : code; }
        /// <summary>A number nothing should have any more: a mag's other one.</summary>
        public static bool Gone(uint code) { return now.ContainsKey(code); }

        public static bool Is(uint code) { return code >> 24 == BagFile.WeaponType && (code >> 16 & 0xFF) >= TMag && (code >> 16 & 0xFF) <= RMag; }
        /// <summary>A T-Mag by either of its numbers.</summary>
        public static bool IsTMag(uint code) { return Is(code) && !IsRMag(code) || oldTMags.Contains(code); }
        static readonly HashSet<uint> oldTMags = new HashSet<uint>(MagTypeRows.All.Where(m => (m.Code >> 16 & 0xFF) == TMag).Select(m => m.Old));
        const int HandDigits = 0xB * 2;      // item tail +0xB: 1 right, 2 left
        /// <summary>A T-Mag's item bytes with the hand of the switch, whatever the Item Manager's list was made with.</summary>
        public static string HandIn(uint code, string tail) { return !Is(code) || IsRMag(code) || tail.Length < HandDigits + 2 ? tail : tail.Substring(0, HandDigits) + (Left ? "02" : "01") + tail.Substring(HandDigits + 2); }
        static bool IsRMag(uint code) { return Is(code) && (code >> 16 & 0xFF) == RMag; }
        /// <summary>The gun family a weapon shoots as: an R-Mag the machinegun's, as it did when it was one (its shot, its flinch); any other weapon its own type.</summary>
        public static int ShootsAs(uint code) { return IsRMag(code) ? Machinegun : (int)(code >> 16 & 0xFF); }

        /// <summary>A gun's plain shot: an R-Mag's is the machinegun's with the accuracy of the sheet (100, AOTI's; 38 as while it was a machinegun).</summary>
        public static Zones.Bullet Shot(uint code)
        {
            var b = code >> 24 != BagFile.WeaponType ? null : BulletRows.Plain(Zones.Bullets.FirstOrDefault(x => x.Family == ShootsAs(code)));
            return b == null || !IsRMag(code) ? b : new Zones.Bullet { Family = RMag, AttackPercent = b.AttackPercent, AccuracyPercent = MagTypeRows.RMagAccuracy, Row = b.Row };
        }

        static int Bring(IEnumerable<BagItem> items)
        {
            int n = 0;
            foreach (var i in items ?? Enumerable.Empty<BagItem>())
                if (i != null && i.Code >= 0 && i.Code <= uint.MaxValue && Gone((uint)i.Code)) { i.Code = Now((uint)i.Code); n++; }
            return n;
        }

        static int Bring(RoomShop s) { return s == null ? 0 : Bring((s.Out ?? new ShopSlot[0]).Where(o => o != null).Select(o => o.Item)) + Bring((s.Sales ?? new List<ShopSale>()).Select(x => x.Item)); }

        /// <summary>An account as it was read: bags, what was set aside, mag storages, shops and syntheses under way. How many changed.</summary>
        public static int Bring(Account a)
        {
            int n = 0;
            foreach (var c in a.Characters)
            {
                n += Bring(c.Items) + Bring(c.Aside) + Bring(c.MagStored) + Bring(c.Shop);
                for (int i = 0; c.MagBoardJobs != null && i < c.MagBoardJobs.Length; i++)
                {
                    var job = Job(c.MagBoardJobs[i]);
                    if (job != c.MagBoardJobs[i]) { c.MagBoardJobs[i] = job; n++; }
                }
                var hands = BagFile.TMagHands(c);
                if (hands.Count > 0) Log.Info(c.Name + ": " + string.Join(", ", hands));
            }
            return n;
        }

        /// <summary>"product count finishUtcTicks ...", the product by its number now.</summary>
        static string Job(string job)
        {
            return job != null && job.Length > 9 && job[8] == ' ' && uint.TryParse(job.Substring(0, 8), System.Globalization.NumberStyles.HexNumber, null, out uint code) && Gone(code) ? Now(code).ToString("x8") + job.Substring(8) : job;
        }

        // ---- what is stored, when the switch has moved: every document and file that names a mag gets the number that counts now, each written whole, so a server stopped in between goes on the next
        // time. Reading doesn't need it (above); a host who goes back to an older server does, and everything that reads the database by itself.

        /// <summary>The value with every mag's number changed where an item's number stands: code (a number), item and product (eight digits), job, and a save inside a text (magLate). How many.</summary>
        internal static int Turn(object value)
        {
            int n = 0;
            if (value is List<object> list) foreach (var v in list) n += Turn(v);
            if (!(value is Dictionary<string, object> d)) return n;
            foreach (var k in d.Keys.ToList())
            {
                var v = d[k];
                if (k == "code" && (v is long || v is int || v is double))
                {
                    double x = Convert.ToDouble(v);
                    if (x > 0 && x <= uint.MaxValue && x == Math.Floor(x) && Gone((uint)x)) { d[k] = v is int ? (object)(int)Now((uint)x) : v is long ? (long)Now((uint)x) : (double)Now((uint)x); n++; }
                }
                else if (v is string s)
                {
                    string t = s;
                    if (k == "item" || k == "product") t = s.Length == 8 && uint.TryParse(s, System.Globalization.NumberStyles.HexNumber, null, out uint code) && Gone(code) ? Now(code).ToString("x8") : s;
                    else if (k == "job") t = Job(s);
                    else if (k == "magLate") t = InText(s);
                    if (t != s) { d[k] = t; n++; }
                }
                else n += Turn(v);
            }
            return n;
        }

        static readonly Regex objectId = new Regex("^([0-9A-F]{2}-){11}[0-9A-F]{2}$");
        /// <summary>Whether a document can be written back as it is. MongoLite reads an ObjectId (the _id Compass gives a row made by hand) as text: written back it would be another document beside the first.</summary>
        internal static bool WritesBack(object value)
        {
            if (value is string s) return !objectId.IsMatch(s);
            if (value is Dictionary<string, object> d) return d.Values.All(WritesBack);
            return !(value is List<object> l) || l.All(WritesBack);
        }

        static readonly Regex number = new Regex("(\"Code\":)(\\d{8})(?=[,}])"), job = new Regex("\"([0-9a-f]{8}) (?=\\d+ \\d{15,})");
        /// <summary>The same in a save as text (an account's json file).</summary>
        internal static string InText(string body)
        {
            body = number.Replace(body, m => m.Groups[1].Value + Now(uint.Parse(m.Groups[2].Value)));
            return job.Replace(body, m => "\"" + Now(Convert.ToUInt32(m.Groups[1].Value, 16)).ToString("x8") + " ");
        }

        internal static string InList(string codes) { return string.Join(" ", codes.Split(' ').Select(c => uint.TryParse(c, System.Globalization.NumberStyles.HexNumber, null, out uint x) && Gone(x) ? Now(x).ToString("x8") : c)); }
    }

    public sealed partial class Storage
    {
        const string SwitchList = "Switches", MagSwitch = "mag types", MagMark = "mag-types.txt";

        /// <summary>The accounts' json files, once after the switch moved (a file beside them says which way they are; none: as before it existed).</summary>
        void TurnMagFiles()
        {
            string mark = Path.Combine(dataDir, MagMark), now = MagTypes.On ? "1" : "0";
            if ((File.Exists(mark) ? File.ReadAllText(mark).Trim() : "0") == now) return;
            int files = 0;
            foreach (var p in Directory.GetFiles(dir, "*.json"))
            {
                string body = File.ReadAllText(p), turned = MagTypes.InText(body);
                if (turned == body) continue;
                WriteFile(p, turned);
                files++;
            }
            File.WriteAllText(mark, now);
            Log.Info("mags: " + (MagTypes.On ? "weapon types of their own" : "wands and machineguns again") + ", " + files + " account file(s) say so now");
        }

        /// <summary>
        /// The databases, once after the switch moved: accounts, the mags' documents (storage, shop, syntheses), shops, what was offered to them, drops, unused items, classes, imported missions. The
        /// mark is written last, so a server stopped in the middle does the rest at its next start, and reading works meanwhile.
        /// </summary>
        void TurnMagDatabases(Uri at, string collection)
        {
            // a connection of its own: one that waits too long for an answer rests for some seconds, and the server's would then take the whole run to the json files
            const int Port = 27017, ConnectMs = 1500;
            try { using (var own = new MongoLite(at.Host, at.Port > 0 ? at.Port : Port, mainDatabase, collection, ConnectMs)) TurnMags(own); }
            catch (Exception e) { Log.Warn("mags: not every document of MongoDB has their numbers of now (" + e.Message + "); reading them works, the next start goes on"); }
        }

        void TurnMags(MongoLite db)
        {
            bool was = db.All(SwitchList).Any(d => Str(d, "_id") == MagSwitch && Num(d, "on") != 0);
            if (was == MagTypes.On) return;
            int docs = 0, mags_ = 0, left = 0;
            void Whole(string list, string inDb, Func<Dictionary<string, object>, int> turn = null)
            {
                List<Dictionary<string, object>> all;
                try { all = db.All(list, inDb); }
                catch (InvalidDataException e) { Log.Warn("mags: " + inDb + " / " + list + " can't be read (" + e.Message + "), its mags keep their numbers"); return; }      // one list the server can't read at all, whatever reads it
                foreach (var d in all)
                {
                    bool asRead = MagTypes.WritesBack(d);
                    int n = turn == null ? MagTypes.Turn(d) : turn(d);
                    if (n == 0) continue;
                    if (!asRead || !(d.TryGetValue("_id", out var id) && id is string key)) { left++; continue; }      // a host's own row (Compass): it stays as it is, and every reader turns its number
                    db.Replace(list, key, d, inDb);
                    docs++; mags_ += n;
                }
            }
            Whole(db.Collection, mainDatabase);
            Whole("ShopStock", mainDatabase, d => { string s = Str(d, "items"), t = MagTypes.InList(s); d["items"] = t; return s == t ? 0 : 1; });
            foreach (var list in db.CollectionNames(magsDatabase)) Whole(list, magsDatabase);
            foreach (var part in new[] { ShopsDatabase, DropsDatabase, ClassesDatabase, ImportedMissions.Database })
                foreach (var list in db.CollectionNames(mainDatabase + part)) Whole(list, mainDatabase + part);
            foreach (var list in db.CollectionNames(mainDatabase + UnusedDatabase))      // a reference written again at each start
                foreach (var d in db.All(list, mainDatabase + UnusedDatabase).Where(d => MagTypes.Gone(CodeAsStored(Str(d, "item")))).ToList()) db.Delete(list, Str(d, "_id"), mainDatabase + UnusedDatabase);
            if (MagTypes.On) db.Replace(SwitchList, MagSwitch, new Dictionary<string, object> { { "_id", MagSwitch }, { "on", 1 } }); else db.Delete(SwitchList, MagSwitch);
            Log.Info("mags: " + (MagTypes.On ? "weapon types of their own" : "wands and machineguns again") + ", " + mags_ + " number(s) in " + docs + " document(s) of MongoDB say so now" + (left > 0 ? "; " + left + " a host made by hand stay as they are and are turned when read" : ""));
        }
    }
}
