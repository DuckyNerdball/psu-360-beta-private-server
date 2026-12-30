using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using PsuServer.Generated;
using PsuServer.Net;
using PsuServer.Servers;

namespace PsuServer.Data
{
    /// <summary>
    /// A mission that now and then turns out to be another one (added 2026-12-29: "in the mission unsafe passage let's have it where the mission has a 10% chance of it becoming plant recovery"). The rules: sheets/rare_missions.json,
    /// and what the Level Editor saved with a mission (its document's rareMission: into, percent, sound, words; onlyRare), which counts instead of the sheet's. The document counts whether or not the editor's version of one of the
    /// server's own missions is switched on: the mission of that name is played either way.
    /// Rolled once, when the leader's start is accepted (GameProtocolServer.StartMission): from there on the run is the other mission, so its map, name, creatures, drops, clock, rating, rewards and way out are its own, and whoever
    /// comes later comes into it (they take the leader's Mission and Instance). The one that came is never rolled again. A rule that can't be kept does nothing and the log says why.
    /// A mission marked "only as a rare one" is in no counter's list and can't be asked for (MissionsAt, which Picked asks too); if no rule leads to it any more, it shows again.
    /// The words and the jingle: the block's own script, for each player once, a moment after they stand in it (ZoneFiles.ZoneScript; the flag as the race's news, LobbyRace.cs).
    /// </summary>
    public static class RareMissions
    {
        public sealed class Rule { public string Mission, Into, Words = ""; public double Percent; public int Sound = NoSound; public bool Edited; }
        sealed class Run { public Rule Rule; public int Picked; }

        public const int NoSound = -1, MostSound = 128, MostWords = 40;      // 822DCEC8 takes 0 to 128; the band shows a line
        const double All = 100;
        static readonly object gate = new object();
        static readonly Dictionary<string, Rule> edited = new Dictionary<string, Rule>();
        static readonly Dictionary<string, bool> editedOnly = new Dictionary<string, bool>();
        static Dictionary<string, Rule> rules = new Dictionary<string, Rule>();
        static HashSet<string> hidden = new HashSet<string>();
        static HashSet<int> hiddenQuests = new HashSet<int>();
        static readonly Dictionary<string, Run> runs = new Dictionary<string, Run>();      // instance -> what it came from
        static readonly Dictionary<string, HashSet<string>> haveMaps = new Dictionary<string, HashSet<string>>();      // a PC's address -> the maps its launcher found there
        static double? percentForAll;
        static readonly Random dice = new Dice();

        /// <summary>What the missions' documents say, before anything is set up. Called as they are read.</summary>
        public static void Read(IEnumerable<Dictionary<string, object>> missions)
        {
            lock (gate)
            {
                edited.Clear(); editedOnly.Clear();
                foreach (var m in missions)
                {
                    string name = ImportedMissions.Text(m, "_id");
                    if (name.Length == 0) continue;
                    if (m.TryGetValue("onlyRare", out var only) && only is bool o) editedOnly[name] = o;
                    if (m.TryGetValue("rareMission", out var v) && v is Dictionary<string, object> d)
                        try { edited[name] = FromDocument(name, d); }
                        catch (Exception e) { Log.Warn("rare missions: what " + name + " says of a rare one can't be read (" + e.Message + "): left out"); }
                }
            }
        }

        public static Rule FromDocument(string mission, Dictionary<string, object> d)
        {
            double percent = d.TryGetValue("percent", out var p) && p != null ? Convert.ToDouble(p, CultureInfo.InvariantCulture) : 0;
            int sound = d.TryGetValue("sound", out var s) && s != null ? Convert.ToInt32(s, CultureInfo.InvariantCulture) : NoSound;
            return new Rule { Mission = mission, Into = ImportedMissions.Text(d, "into"), Percent = double.IsNaN(percent) ? 0 : Math.Max(0, Math.Min(All, percent)), Sound = sound < 0 || sound > MostSound ? NoSound : sound, Words = Plain(ImportedMissions.Text(d, "words")), Edited = true };
        }

        /// <summary>One line of the screen's band: what a keyboard writes, without the signs the band takes for something else.</summary>
        public static string Plain(string words) { var w = new string((words ?? "").Where(c => c >= ' ' && c < '\u0250' && "|#%[]".IndexOf(c) < 0).ToArray()).Trim(); return w.Length > MostWords ? w.Substring(0, MostWords) : w; }

        /// <summary>After the missions are in. percent: rare_mission_percent of server.ini, in place of every rule's chance.</summary>
        public static void Setup(double? percent)
        {
            lock (gate)
            {
                percentForAll = percent; runs.Clear();
                rules = new Dictionary<string, Rule>();
                foreach (var r in RareMissionRows.On ? RareMissionRows.Rows : new RareMissionRows.Row[0]) rules[r.Mission] = new Rule { Mission = r.Mission, Into = r.Into, Percent = r.Percent, Sound = r.Sound, Words = r.Words };
                if (RareMissionRows.On) foreach (var r in edited.Values) rules[r.Mission] = r;
                var leads = new HashSet<string>();
                foreach (var r in rules.Values.ToList())
                {
                    if (r.Into.Length == 0 || ChanceOf(r) <= 0) { if (r.Into.Length > 0) Log.Info("rare missions: " + r.Mission + " never becomes " + r.Into + " (its chance is 0)"); continue; }
                    var ranks = Counters.Missions.Where(m => m.Group == r.Mission).ToList();
                    if (ranks.Count == 0) { Tell(r, "rare missions: the rule of " + r.Mission + " waits: there is no such mission here"); continue; }
                    var not = ranks.Select(m => (m.Rank, Why: Problem(r, m))).ToList();
                    if (not.All(x => x.Why != null)) { Tell(r, "rare missions: " + r.Mission + " can't become " + r.Into + ": " + not[0].Why); continue; }
                    foreach (var x in not.Where(x => x.Why != null)) Log.Warn("rare missions: " + r.Mission + " " + x.Rank + " can't become " + r.Into + ": " + x.Why);
                    leads.Add(r.Into);
                    Log.Info("rare missions: " + r.Mission + " becomes " + r.Into + " " + ChanceOf(r).ToString("0.#", CultureInfo.InvariantCulture) + " times in 100" + (percent != null ? " (rare_mission_percent of server.ini)" : r.Edited ? " (as the Level Editor saved it)" : ""));
                }
                var only = new HashSet<string>(RareMissionRows.OnlyRare.Where(n => !editedOnly.ContainsKey(n)).Concat(editedOnly.Where(x => x.Value).Select(x => x.Key)));
                // a mission is hidden only while one that is not hidden itself leads to it
                hidden = new HashSet<string>(only.Where(n => leads.Contains(n) && rules.Values.Any(r => r.Into == n && !only.Contains(r.Mission) && ChanceOf(r) > 0 && Counters.Missions.Any(m => m.Group == r.Mission && Problem(r, m) == null))));
                hiddenQuests = new HashSet<int>(Counters.Missions.Where(m => hidden.Contains(m.Group)).Select(m => m.Quest));
                foreach (var n in only.Where(n => Counters.Missions.Any(m => m.Group == n)))
                    Log.Info("rare missions: " + n + (hidden.Contains(n) ? " comes only as a rare one: it is in no counter's list" : " would come only as a rare one, but no rule leads to it now: it shows at its counter"));
            }
        }

        /// <summary>What a host set in the Level Editor and can't have is a warning; the server's own rule on a server without that mission is only said.</summary>
        static void Tell(Rule r, string why) { if (r.Edited) Log.Warn(why); else Log.Info(why); }

        static double ChanceOf(Rule r) => percentForAll ?? r.Percent;

        /// <summary>Whether this mission is only to be had by luck. By its quest: a counter may list a copy under a heading of its own (GuardianMissions).</summary>
        public static bool Hidden(Counters.Mission m) { lock (gate) return m != null && hiddenQuests.Contains(m.Quest); }

        static bool Story(string group, int quest) => ImportedMissions.CategoryOf(group) == "story" || ZoneFiles.MapsOf(quest).Any(x => Zones.StoryScenes.Any(s => s.Place == x.Id));

        static Counters.Mission Target(Rule r, Counters.Mission m) => Counters.Missions.FirstOrDefault(x => x.Group == r.Into && x.Rank == m.Rank);

        /// <summary>Why this mission can't become the rule's here, or null.</summary>
        static string Problem(Rule r, Counters.Mission m)
        {
            if (r.Into == m.Group) return "a mission doesn't turn into itself";
            var to = Counters.Missions.FirstOrDefault(x => x.Group == r.Into);
            if (to == null) return "this server has no such mission, or it is switched off";
            if (Story(m.Group, m.Quest) || Story(to.Group, to.Quest)) return "Story Mode stays as it is";
            to = Target(r, m);
            if (to == null) return "it has no rank " + m.Rank;
            if (Races.Is(to)) return "a race is taken at its own counter";
            var maps = ZoneFiles.MapsOf(to.Quest);
            if (maps.Count == 0) return "it has no blocks";
            var lack = maps.FirstOrDefault(x => !ImportedMissions.MapInGame(x.File));
            return lack != null ? "its map " + lack.File + " isn't in this PC's game" : null;
        }

        /// <summary>The start of a mission was accepted: the one the party gets instead, or null for the one that was picked. find: the mission as its database row has it now.</summary>
        public static Counters.Mission Roll(Counters.Mission picked, int level, IList<Conn> party, Func<Counters.Mission, Counters.Mission> find, out Rule rule)
        {
            rule = null;
            Rule r;
            lock (gate) if (picked?.Group == null || !rules.TryGetValue(picked.Group, out r) || r.Into.Length == 0) return null;
            double chance = ChanceOf(r);
            if (chance <= 0 || chance < All && dice.NextDouble() * All >= chance) return null;
            string no = Problem(r, picked);
            var to = no == null ? find(Target(r, picked)) : null;
            if (no == null && to == null) no = "it isn't in the database's list";
            if (no == null && level < to.RequiredLevel) no = "it asks for level " + to.RequiredLevel;
            if (no == null && to.PartyMax > 0 && party.Count > to.PartyMax) no = "it takes a party of " + to.PartyMax + " at most";
            if (no == null && party.Any(c => !HasMaps(c, to.Quest))) no = "somebody's game in the party hasn't said that it has its maps";
            if (no != null) { Log.Info("rare missions: " + picked.Title + " would have become " + r.Into + ", but " + no); return null; }
            rule = r;
            return to;
        }

        /// <summary>The run is under way.</summary>
        public static void Began(string instance, Rule rule, Counters.Mission picked) { lock (gate) runs[instance ?? ""] = new Run { Rule = rule, Picked = picked.Quest }; }
        /// <summary>What a run is announced with; null: it is no rare one.</summary>
        public static Rule Of(string instance) { lock (gate) return runs.TryGetValue(instance ?? "", out var r) ? r.Rule : null; }
        /// <summary>The mission that was picked when this run began, by its quest; 0: this is it.</summary>
        public static int PickedFor(string instance) { lock (gate) return runs.TryGetValue(instance ?? "", out var r) ? r.Picked : 0; }
        public static void Forget(string instance) { lock (gate) runs.Remove(instance ?? ""); }

        // ---- what it drops (sheets/rare_drops.json, from Portable 2 Infinity's own files): only while it came by luck. At its counter, and for a kind of creature or box the sheet has nothing for, the mission's own lists.
        public static Loot.Copy Loot(string instance, Counters.Mission mission, Loot.Copy own)
        {
            if (!RareDropRows.On || own == null || mission?.Group != RareDropRows.Mission || Of(instance) == null) return own;
            var rows = RareDropRows.Rows.Where(r => r.Rank == mission.Rank && (r.Code >> 24 == MesetaType || Storage.Listed(MagTypes.Now(r.Code)) != null)).Select(r => new { r.Box, Drop = new Zones.Drop {
                Group = r.Box ? "type-" + r.From : r.From, Roll = r.Box ? 0 : 1, Code = MagTypes.Now(r.Code), Name = r.Name, Percent = r.Percent, Amount = r.Amount, AmountMax = r.AmountMax, Tier = "Rare" } }).ToList();
            List<Zones.Drop> With(bool box, List<Zones.Drop> plain)
            {
                var mine = rows.Where(r => r.Box == box).Select(r => r.Drop).ToList();
                var said = new HashSet<string>(mine.Select(d => d.Group));
                return mine.Concat(plain.Where(d => !said.Contains(d.Group) || box && d.Roll != 0)).ToList();
            }
            return new Loot.Copy { Enemy = With(false, own.Enemy), Box = With(true, own.Box), Rewards = own.Rewards };
        }
        const uint MesetaType = 0x12;

        // ---- who has the maps. A mission may be on maps every player adds from their own copy of another game; a game without one never ends its loading. This PC's are looked at (Problem). Another PC's
        // launcher asks for the host's content before each start: the answer names the maps the rules lead to, and it says which of them it has. Nobody is taken into a rare run who hasn't said so.

        /// <summary>The map files the rules lead to: the file names of their blocks.</summary>
        public static List<string> Maps()
        {
            List<string> into;
            lock (gate) into = rules.Values.Where(r => ChanceOf(r) > 0).Select(r => r.Into).Distinct().ToList();
            return Counters.Missions.Where(m => into.Contains(m.Group)).SelectMany(m => ZoneFiles.MapsOf(m.Quest)).Select(x => x.File).Where(f => !string.IsNullOrEmpty(f)).Distinct().OrderBy(f => f).ToList();
        }

        /// <summary>The list of shared content with those maps in it, for the launcher.</summary>
        public static string WithMaps(string content) => content.StartsWith("{") ? "{\"rare_maps\":[" + string.Join(",", Maps().Select(f => "\"" + f + "\"")) + "]," + content.Substring(1) : content;

        static string At(string address) => address != null && address.StartsWith("::ffff:", StringComparison.OrdinalIgnoreCase) ? address.Substring(7) : address ?? "";

        public static void Has(string address, string maps)
        {
            const int Most = 64;
            var known = new HashSet<string>(Maps());
            lock (gate) haveMaps[At(address)] = new HashSet<string>((maps ?? "").Split(',').Where(known.Contains).Take(Most));
        }

        static readonly bool OwnPcOnly = Environment.GetEnvironmentVariable("PSU_TEST_RARE_MAPS") == "1";      // test servers only: the bots are all on this PC

        /// <summary>Whether this player's game has all of a mission's maps, as far as the server was told.</summary>
        public static bool HasMaps(Conn conn, int quest)
        {
            var at = conn?.Remote?.Address;
            if (at == null) return false;
            if ((System.Net.IPAddress.IsLoopback(at) || at.Equals(conn.Local?.Address)) && !OwnPcOnly) return true;      // this PC, whichever of its addresses it came by
            lock (gate) return haveMaps.TryGetValue(At(at.ToString()), out var have) && ZoneFiles.MapsOf(quest).All(x => have.Contains(x.File));
        }

        // ---- the words on the screen and the jingle
        public const int Flag = 251;      // beside the race's news (250) and a scene's end (254)
        const uint Push = 0x02, Equal = 0x12, Return = 0, Jump = 0x2C, JumpIfZero = 0x2D, CallAndGoOn = 0x4C, CallByName = 0x60, Syscall = 0x61, Telop = 130;
        public static string EventName(int map) => "EVENT.unit" + map.ToString("0000") + "_flag" + Flag.ToString("000") + "_on";

        /// <summary>The words in the message band (mes.telop, as the race has them), then the jingle as the full game's own scripts play their mission signals (cw_Se_Play_Jingle_Event, word for word): the music pauses, 30 frames, the jingle, wait for its end, the music goes on.</summary>
        public static CasinoScript.Routine Script(Rule r, List<string> texts, string waitFrames)
        {
            var w = new List<uint>(); var links = new List<KeyValuePair<int, string>>();
            void Num(int n) { w.Add(Push); w.Add((uint)n); }
            void Call(uint op, string name) { w.Add(op); links.Add(new KeyValuePair<int, string>(w.Count, name)); w.Add(0xFFFFFFFF); }
            if (r.Words.Length > 0)
            {
                int at = texts.IndexOf(r.Words); if (at < 0) { at = texts.Count; texts.Add(r.Words); }
                Num(0); Num(0); Num(0); Num(at); Num(0); w.Add(Syscall); w.Add(Telop);
            }
            if (r.Sound != NoSound)
            {
                Num(r.Sound);
                Call(CallByName, "sound.pause_bgm"); Num(30); Call(CallAndGoOn, waitFrames); Call(CallByName, "sound.play_jingle");
                Call(CallByName, "sound.check_jingle"); Num(0); w.Add(Equal); w.Add(JumpIfZero); w.Add(2); w.Add(Jump); w.Add(6); Num(1); Call(CallAndGoOn, waitFrames); w.Add(Jump); w.Add(unchecked((uint)-15));
                Call(CallByName, "sound.pause_bgm");
            }
            w.Add(Return);
            return new CasinoScript.Routine { Words = w, Links = links };
        }
    }
}
