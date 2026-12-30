using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Globalization;
using System.Linq;
using PsuServer.Generated;

namespace MissionImporter
{
    /// <summary>
    /// A mission that now and then turns out to be another one (added 2026-12-29: "be sure to also add in that functionality into the level editor as well"). Five fields of the Mission tab, under "Rare mission"; the server's side is
    /// server/Data/RareMissions.cs. In the mission's document: rareMission { into, percent, sound, words } and onlyRare, written only when they say something other than the server's own rule for a mission of that name
    /// (sheets/rare_missions.json; none for most), so a mission without one is saved as it always was. The fields travel with an exported or shared mission as all others do.
    /// </summary>
    public static class RareMission
    {
        public const double UsualChance = 10; public const int UsualSound = 98, NoSound = -1, MostWords = 40;
        public const string UsualWords = "Rare mission found!", None = "(none)";

        static readonly object sync = new object();
        static List<(string Name, bool Story, bool On)> saved = new List<(string, bool, bool)>();
        /// <summary>The missions of the database, as they were last read.</summary>
        public static void Known(IEnumerable<Mission> missions) { var l = missions.Select(m => (m.Name, m.GuardiansList == MissionCategory.Story, m.Enabled || m.ServerOwn)).ToList(); lock (sync) saved = l; }
        static List<(string Name, bool Story, bool On)> All() { lock (sync) return saved.Concat(MissionData.BuiltIn.Where(b => !saved.Any(s => s.Name == b.Name)).Select(b => (b.Name, false, true))).ToList(); }

        /// <summary>What a mission can turn into: every mission there is but itself, Story Mode's and those switched off.</summary>
        public static List<string> Choices(string but) => All().Where(x => !x.Story && x.On && x.Name != but).Select(x => x.Name).OrderBy(n => n, StringComparer.OrdinalIgnoreCase).ToList();
        public static bool Here(string name) => All().Any(x => x.Name == name);
        public static bool Leads(Mission m) => !string.IsNullOrEmpty(m.RareInto) && m.RareChance > 0;
        public static bool Lacks(Mission m) => Leads(m) && !Here(m.RareInto);

        public static double Chance(double v) => double.IsNaN(v) ? 0 : Math.Round(Math.Max(0, Math.Min(100, v)), 1);
        /// <summary>The words as the server takes them (RareMissions.Plain).</summary>
        public static string Plain(string words) { var w = new string((words ?? "").Where(c => c >= ' ' && c < '\u0250' && "|#%[]".IndexOf(c) < 0).ToArray()).Trim(); return w.Length > MostWords ? w.Substring(0, MostWords) : w; }

        static RareMissionRows.Row Own(string mission) => RareMissionRows.Rows.FirstOrDefault(r => r.Mission == mission);

        /// <summary>The five fields of a mission as it is read; d: its document, null for one of the server's own.</summary>
        public static void Load(Mission m, Dictionary<string, object> d)
        {
            var own = Own(m.Name);
            if (m.RareInto == null) m.RareInto = "";
            if (own != null) { m.RareInto = own.Into; m.RareChance = own.Percent; m.RareSound = own.Sound; m.RareWords = own.Words; }
            m.OnlyRare = RareMissionRows.OnlyRare.Contains(m.Name);
            if (d == null) return;
            if (d.TryGetValue("onlyRare", out var only) && only is bool o) m.OnlyRare = o;
            if (!(d.TryGetValue("rareMission", out var v) && v is Dictionary<string, object> r)) return;
            object At(string k) => r.TryGetValue(k, out var x) ? x : null;
            double Num(string k, double otherwise) => double.TryParse(Convert.ToString(At(k), CultureInfo.InvariantCulture), NumberStyles.Float, CultureInfo.InvariantCulture, out double n) ? n : otherwise;      // one changed by hand may hold anything
            m.RareInto = Convert.ToString(At("into") ?? "", CultureInfo.InvariantCulture); m.RareChance = Num("percent", 0);
            m.RareSound = (int)Num("sound", NoSound); m.RareWords = Convert.ToString(At("words") ?? "", CultureInfo.InvariantCulture);
        }

        public static void Save(Mission m, Dictionary<string, object> doc)
        {
            var own = Own(m.Name);
            bool same = m.RareInto == null || (own == null ? m.RareInto.Length == 0 : m.RareInto == own.Into && m.RareChance == own.Percent && m.RareSound == own.Sound && m.RareWords == own.Words);
            if (!same) doc["rareMission"] = new Dictionary<string, object> { { "into", m.RareInto }, { "percent", m.RareInto.Length == 0 ? 0.0 : m.RareChance }, { "sound", m.RareSound }, { "words", m.RareWords } };
            if (m.OnlyRare != RareMissionRows.OnlyRare.Contains(m.Name)) doc["onlyRare"] = m.OnlyRare;
        }

        public static void Copy(Mission from, Mission to) { to.RareInto = from.RareInto; to.RareChance = from.RareChance; to.RareSound = from.RareSound; to.RareWords = from.RareWords; to.OnlyRare = from.OnlyRare; }

        /// <summary>For Check: why the server will leave the rule alone. The mission plays either way, so they are notes.</summary>
        public static IEnumerable<string> Notes(Mission m, IEnumerable<Mission> all)
        {
            const string Plays = " It simply plays as always (fine if you want that).";
            var list = all.ToList();
            if (m.OnlyRare && !list.Any(x => x.Name != m.Name && x.RareInto == m.Name && x.RareChance > 0)) yield return "It is marked \"Only as a rare mission\", but no mission turns into it: until one does, it shows at its counter (fine if you want that).";
            if (!Leads(m)) yield break;
            var to = list.FirstOrDefault(x => x.Name == m.RareInto);
            if (m.RareInto == m.Name) yield return "A mission can't turn into itself." + Plays;
            else if (m.GuardiansList == MissionCategory.Story || to != null && to.GuardiansList == MissionCategory.Story) yield return "Story missions stay as they are: they don't turn into others, and no other turns into them." + Plays;
            else if (to == null) yield return "It should turn into \"" + m.RareInto + "\", which this PC hasn't got: it needs that mission." + Plays;
            else if (!to.Enabled && !to.ServerOwn) yield return "It should turn into \"" + to.Name + "\", which is switched off." + Plays;
            else
            {
                int top = Array.IndexOf(MissionData.Ranks, m.MaxRank), has = Array.IndexOf(MissionData.Ranks, to.MaxRank);
                if (has < top) yield return "\"" + to.Name + "\" only goes up to rank " + to.MaxRank + ": at " + string.Join(", ", MissionData.Ranks.Skip(has + 1).Take(top - has)) + " it never comes (fine if you want that).";
            }
        }

        /// <summary>
        /// Dev check: --rare-check &lt;dev folder&gt; &lt;database&gt; [mission=&lt;name&gt;] [into=...] [percent=...] [sound=...] [words=...] [only=0/1] [out=&lt;file.psumission&gt;] [in=&lt;file&gt;]: sets the fields through the Mission tab's own
        /// converters, saves the mission as Save does, reads it back, undoes as the window does, and prints what stands there. Test databases only.
        /// </summary>
        public static int Check(string[] a)
        {
            try
            {
                MissionData.LoadReference(a[1]); MissionData.ReadServerSettings(); MissionData.MongoDb = a[2];
                string Arg(string k) => a.Skip(3).FirstOrDefault(x => x.StartsWith(k + "="))?.Substring(k.Length + 1);
                string Say(Mission m) => m.Name + ": into \"" + m.RareInto + "\" " + m.RareChance.ToString(CultureInfo.InvariantCulture) + " % sound " + m.RareSound + " (" + RareSoundConverter.NameOf(m.RareSound) + ") words \"" + m.RareWords + "\" only " + m.OnlyRare;
                var all = MissionData.LoadImported();
                if (Arg("in") is string file)
                {
                    var got = MissionFile.Import(file, "", new Dictionary<string, NpcViewer.PspMaps.Installed>(), out var said);
                    Console.WriteLine("read " + Say(got)); foreach (var n in said.Where(x => x.Contains("turns into"))) Console.WriteLine("  " + n);
                    return 0;
                }
                string name = Arg("mission");
                Console.WriteLine(Choices(name).Count + " to choose from; itself among them: " + Choices(name).Contains(name));
                var t = all.FirstOrDefault(x => x.Name == name) ?? MissionData.BuiltIn.First(x => x.Name == name);
                Console.WriteLine("was " + Say(t));
                var before = new Mission(); Copy(t, before);
                void Set(string field, string text)
                {
                    if (text == null) return;
                    var p = TypeDescriptor.GetProperties(t)[field]; p.SetValue(t, p.Converter.ConvertFrom(new Here_(t, p), CultureInfo.InvariantCulture, text));
                }
                Set("RareInto", Arg("into")); Set("RareChance", Arg("percent")); Set("RareSound", Arg("sound")); Set("RareWords", Arg("words")); if (Arg("only") != null) t.OnlyRare = Arg("only") == "1";
                foreach (var n in MissionData.Check(t, all).Where(x => x.Contains("turn") || x.Contains("rare"))) Console.WriteLine("note: " + n);
                if (Arg("out") is string path) { MissionFile.Export(t, path, "", new Dictionary<string, NpcViewer.PspMaps.Installed>(), "check"); Console.WriteLine("exported"); return 0; }
                MissionData.Save(t, null);
                Console.WriteLine("saved " + Say(MissionData.LoadImported().First(x => x.Name == name)));
                Copy(before, t); Console.WriteLine("undone " + Say(t));
                return 0;
            }
            catch (Exception e) { Console.WriteLine("failed: " + e); return 1; }
        }
        sealed class Here_ : ITypeDescriptorContext
        {
            public Here_(object o, PropertyDescriptor p) { Instance = o; PropertyDescriptor = p; }
            public IContainer Container => null; public object Instance { get; } public PropertyDescriptor PropertyDescriptor { get; }
            public void OnComponentChanged() { } public bool OnComponentChanging() => true; public object GetService(Type t) => null;
        }
    }

    /// <summary>The list of missions one can turn into. A name typed that fits none, or itself, leaves what was there.</summary>
    public sealed class RareIntoConverter : StringConverter
    {
        static Mission Of(ITypeDescriptorContext c) => c?.Instance as Mission;
        public override bool GetStandardValuesSupported(ITypeDescriptorContext c) => true;
        public override bool GetStandardValuesExclusive(ITypeDescriptorContext c) => false;
        public override StandardValuesCollection GetStandardValues(ITypeDescriptorContext c) =>
            new StandardValuesCollection(new[] { "" }.Concat(Of(c)?.GuardiansList == MissionCategory.Story ? new List<string>() : RareMission.Choices(Of(c)?.Name)).ToList());
        public override object ConvertTo(ITypeDescriptorContext c, CultureInfo culture, object value, Type to) =>
            to == typeof(string) ? string.IsNullOrEmpty(value as string) ? RareMission.None : (string)value : base.ConvertTo(c, culture, value, to);
        public override object ConvertFrom(ITypeDescriptorContext c, CultureInfo culture, object value)
        {
            string s = (value as string ?? "").Trim(), was = Of(c)?.RareInto ?? "";
            if (s.Length == 0 || s == RareMission.None) return "";
            if (s == was) return was;      // one a shared mission names and this PC hasn't got stays
            return RareMission.Choices(Of(c)?.Name).FirstOrDefault(n => n.Equals(s, StringComparison.OrdinalIgnoreCase)) ?? was;
        }
    }

    /// <summary>The game's jingles by name (sheets/rare_missions.json sounds), kept as their number.</summary>
    public sealed class RareSoundConverter : Int32Converter
    {
        public static string NameOf(int id) => RareMissionRows.Sounds.FirstOrDefault(x => x.Id == id)?.Name ?? "Jingle " + id;
        public override bool GetStandardValuesSupported(ITypeDescriptorContext c) => true;
        public override bool GetStandardValuesExclusive(ITypeDescriptorContext c) => true;
        public override StandardValuesCollection GetStandardValues(ITypeDescriptorContext c) => new StandardValuesCollection(RareMissionRows.Sounds.Select(x => x.Id).ToList());
        public override object ConvertTo(ITypeDescriptorContext c, CultureInfo culture, object value, Type to) => to == typeof(string) && value is int n ? NameOf(n) : base.ConvertTo(c, culture, value, to);
        public override object ConvertFrom(ITypeDescriptorContext c, CultureInfo culture, object value)
        {
            string s = (value as string ?? "").Trim();
            return RareMissionRows.Sounds.FirstOrDefault(x => x.Name.Equals(s, StringComparison.OrdinalIgnoreCase))?.Id ?? ((c?.Instance as Mission)?.RareSound ?? RareMission.NoSound);
        }
    }
}
