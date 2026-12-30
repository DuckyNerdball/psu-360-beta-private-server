using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Data
{
    /// <summary>
    /// A character's levels, stats and photon arts for the inventory window of the Player Account Manager (added 2026-12-29: "for the player account manager make it where we can see there character stats and levels"). Only
    /// looked at. Every number comes from the functions the server fights with: BagFile.NumbersOf (level, race, sex and type), StatsOf (with what is worn), Units.Of, Shields.Of. The parts are what one more thing makes of the
    /// same functions' answer. What lasts only for a while (an ailment, a boost, a nanoblast) is not in it.
    /// </summary>
    public static class StatsView
    {
        const int Atp = 0, Dfp = 1, Ata = 2, Evp = 3, Sta = 4, Tp = 6, Mst = 7;      // the places in BagFile.Numbers.Stats
        const int PowerAt = 6, AccuracyAt = 8, TechnicWeapon = 3, MostPoints = ushort.MaxValue;
        static readonly string[] Races = { "Human", "Newman", "CAST", "Beast" };

        /// <summary>The character with nothing worn and no arts, or with only what fits stays.</summary>
        static Character With(Character c, Func<BagItem, bool> stays, bool typeLevel = true) => new Character { Slot = c.Slot, Name = c.Name, Block = c.Block, Level = c.Level, Exp = c.Exp, NanoType = c.NanoType,
            ClassPoints = typeLevel ? c.ClassPoints : new List<int>(), Items = new SharedList<BagItem>(c.Items.Now.Where(i => i.Equipped == 0 || stays(i))) };

        static string TypeOf(int job) => job >= 0 && job < BagFile.JobNames.Length ? BagFile.JobNames[job] : "type " + job;

        public static Dictionary<string, object> Of(Character c, DateTime lastLogin)
        {
            var r = new Dictionary<string, object>();
            if (c.Block.Length == 0) return r;
            var block = Convert.FromBase64String(c.Block);
            var now = BagFile.ProgressOf(c);
            int level = BagFile.ShownLevel(c), top = BagFile.LevelLimitNow;
            var looks = Storage.Looks(c);
            r["level"] = level; r["topLevel"] = top; r["exp"] = c.Exp; r["began"] = now.Numbers.LevelExp; r["next"] = level >= top ? 0 : now.Numbers.NextExp;
            r["missing"] = level >= top ? 0 : Math.Max(0, now.Numbers.NextExp - BagFile.ShownExp(c));
            r["race"] = looks.Race < Races.Length ? Races[looks.Race] : "?"; r["sex"] = looks.Sex == 0 ? "male" : looks.Sex == 1 ? "female" : "?"; r["type"] = TypeOf(now.Job); r["typeLevel"] = now.Level;
            r["created"] = c.Created.ToLocalTime().ToString("yyyy-MM-dd HH:mm"); r["lastLogin"] = lastLogin.ToLocalTime().ToString("yyyy-MM-dd HH:mm");
            var place = Zones.Maps.FirstOrDefault(m => m.Id == (c.Map.Length > 0 ? c.Map : c.LastFieldMap));
            r["place"] = place?.Name ?? (c.Map.Length > 0 ? c.Map : "not noted");

            // every type, with the points it has: its level is worked out from them each time and saved nowhere
            r["types"] = Zones.ClassLevels.Select(x => x.Job).Concat(Enumerable.Range(0, c.ClassPoints.Count).Where(j => c.ClassPoints[j] != 0)).Distinct().OrderBy(j => j).Select(job =>
            {
                int points = BagFile.ClassPointsOf(c, job), at = BagFile.ClassLevelOf(c, job)?.Level ?? 1;
                var next = Zones.ClassLevels.FirstOrDefault(x => x.Job == job && x.Level == at + 1);
                return (object)new Dictionary<string, object> { { "name", TypeOf(job) }, { "level", at }, { "top", Zones.ClassLevels.Where(x => x.Job == job).Select(x => x.Level).DefaultIfEmpty(1).Max() }, { "points", points }, { "next", next?.Points ?? 0 }, { "now", job == now.Job } };
            }).ToList();

            // the stats: bare at the type's first level, then the type's level, the weapon, the line shield with a set's bonus, the units
            var worn = c.Items.Now.Where(i => i.Equipped != 0).ToList();
            var weapon = worn.FirstOrDefault(i => i.Type == BagFile.WeaponType);
            var line = worn.FirstOrDefault(i => i.Type == BagFile.LineType);
            var first = BagFile.NumbersOf(With(c, i => false, typeLevel: false));
            var bare = now.Numbers;
            var units = Units.Of(c);
            var hit = Shields.Of(c, null);
            var own = weapon == null ? hit : Shields.Of(c, weapon);
            var held = BagFile.DetailData((uint)(weapon?.Code ?? 0));
            bool technics = weapon != null && BagFile.ShotKind((uint)weapon.Code) == TechnicWeapon;
            int power = weapon == null ? 0 : R.U16(held, PowerAt) + BagFile.GrindAtp(weapon);
            var guard = BagFile.StatsOf(c, 0);      // what a blow at them meets
            var noUnits = BagFile.StatsOf(With(c, i => i.Type != BagFile.UnitType), 0);
            var rows = new List<object>();
            void Add(string name, string words, int total, int start, int type, int fromWeapon, int fromLine, int fromUnits) =>
                rows.Add(new Dictionary<string, object> { { "name", name }, { "words", words }, { "total", total }, { "base", start }, { "typeLevel", type - start }, { "weapon", fromWeapon }, { "line", fromLine }, { "units", fromUnits } });
            void Sum(string name, string words, int at, int fromWeapon, int fromLine, int fromUnits) => Add(name, words, bare.Stats[at] + fromWeapon + fromLine + fromUnits, first.Stats[at], bare.Stats[at], fromWeapon, fromLine, fromUnits);
            void Guard(string name, string words, int at, int all, int without) => Add(name, words, all, first.Stats[at], bare.Stats[at], 0, without - bare.Stats[at], all - without);
            Add("HP", "Health when full.", bare.Hp, first.Hp, bare.Hp, 0, 0, 0);
            Sum("ATP", "Attack power: how hard blows and shots hit.", Atp, technics ? 0 : power, own.Atp, units.Atp);
            Guard("DFP", "Defence: how much of a blow or shot is taken off.", Dfp, guard.Dfp, noUnits.Dfp);
            Sum("ATA", "Accuracy: how often blows and shots strike home.", Ata, weapon == null ? 0 : R.U16(held, AccuracyAt), own.Ata, units.Ata);
            Guard("EVP", "Evasion: how often a blow or shot is blocked.", Evp, guard.Evp, noUnits.Evp);
            Sum("TP", "TECHNIC power: how hard TECHNICs hit and heal.", Tp, technics ? power : 0, own.Tp, units.Tp);
            Guard("MST", "Mental strength: how much of a TECHNIC is taken off.", Mst, guard.Mst, noUnits.Mst);
            Guard("STA", "Stamina: how well ailments are fended off.", Sta, guard.Sta, noUnits.Sta);
            r["stats"] = rows;
            r["weapon"] = weapon == null ? "" : Named(weapon); r["line"] = line == null ? "" : Named(line); r["units"] = string.Join(", ", worn.Where(i => i.Type == BagFile.UnitType).Select(i => i.Name));

            // and what the server reckons a hit of each weapon in the hands with: the art or bullet on it counts too
            r["hits"] = worn.Where(i => i.Type == BagFile.WeaponType).Select(w =>
            {
                bool casts = BagFile.ShotKind((uint)w.Code) == TechnicWeapon;
                var s = BagFile.StatsOf(c, (uint)w.Id);
                var art = casts ? null : BagFile.ArtOn(c, w);
                return (object)new Dictionary<string, object> { { "weapon", Named(w) }, { "technics", casts }, { "gun", MagTypes.Shot((uint)w.Code) != null }, { "atp", casts ? 0 : s.Atp }, { "ata", casts ? 0 : s.Ata }, { "art", art != null && art.Bullet ? art.Name + ", level " + BagFile.ArtLevel(c, w) : "" } };
            }).ToList();
            return r;
        }

        static string Named(BagItem i) => i.Name + (i.Grind > 0 ? " +" + i.Grind : "");

        public static List<object> Arts(Character c)
        {
            return c.Arts.Now.Select(k =>
            {
                var art = BagFile.ArtOf(k.Code);
                int counts = art == null || c.Block.Length == 0 ? k.Level : BagFile.UsableLevel(c, k);
                return (object)new Dictionary<string, object> { { "name", art?.Name ?? k.Name }, { "kind", art == null ? "?" : art.Bullet ? "Bullet" : art.Technic ? "TECHNIC" : "Skill" }, { "level", k.Level }, { "most", art?.MaxLevel ?? 0 }, { "counts", counts },
                    { "percent", BagFile.ArtPercent(c, k) }, { "odd", OddArt(c, k) } };
            }).ToList();
        }

        static string OddArt(Character c, KnownArt k)
        {
            var art = BagFile.ArtOf(k.Code);
            return art == null ? "There is no such photon art." : k.Level < 1 || k.Level > art.MaxLevel ? "Level " + k.Level + ", it has 1 to " + art.MaxLevel + "." : c.Arts.Now.Count(x => x.Code == k.Code) > 1 ? "Known twice." : "";
        }

        /// <summary>
        /// Numbers that can't be right by the server's own rules, each with what it is and why (name, odd). The stats themselves can't be wrong in a save: they are worked out anew each time from the level, the race, the sex, the
        /// type and its points; so those are looked at.
        /// </summary>
        public static List<Dictionary<string, object>> Odd(Character c)
        {
            var found = new List<Dictionary<string, object>>();
            void Mark(string name, string why) => found.Add(new Dictionary<string, object> { { "name", name }, { "odd", why } });
            if (c.Block.Length == 0) return found;
            var block = Convert.FromBase64String(c.Block);
            var looks = Storage.Looks(c);
            int job = BagFile.JobIn(c);
            bool known = Zones.Classes.Any(x => x.Race == looks.Race && x.Sex == looks.Sex && x.Job == job);
            if (!known) Mark("Race, sex and type", "There is no such mix of race, sex and type; the server reckons with a Human Hunter.");
            var levels = Zones.Levels[known ? looks.Race * 2 + looks.Sex : 0];
            int fits = 1;
            while (fits < levels.Length && c.Exp >= levels[fits][0]) fits++;
            if (c.Level > Math.Max(Zones.LevelCap, Zones.AotiLevelCap) || c.Level < 1) Mark("Level " + c.Level, "There are levels 1 to " + Zones.LevelCap + ".");
            else if (c.Level > fits) Mark("Level " + c.Level, "The EXP (" + c.Exp.ToString("N0") + ") is only enough for level " + fits + ".");
            else if (c.Level < fits) Mark("Level " + c.Level, "The EXP (" + c.Exp.ToString("N0") + ") is enough for level " + fits + ".");
            for (int j = 0; j < c.ClassPoints.Count; j++)
                if (c.ClassPoints[j] < 0 || c.ClassPoints[j] > MostPoints) Mark(TypeOf(j) + " points", c.ClassPoints[j].ToString("N0") + " points; a type can have 0 to " + MostPoints.ToString("N0") + ".");
                else if (c.ClassPoints[j] > 0 && !Zones.ClassLevels.Any(x => x.Job == j)) Mark("Points of type " + j, "There is no such type.");
            if (c.Meseta < 0 || c.Meseta > BagFile.MaxMeseta) Mark("Meseta", c.Meseta.ToString("N0") + "; a player can carry 0 to " + BagFile.MaxMeseta.ToString("N0") + ".");
            if (c.MagMeseta < 0 || c.MagMeseta > MagActs.MesetaMax) Mark("Meseta in the MAG", c.MagMeseta.ToString("N0") + "; it holds at most " + ((long)MagActs.MesetaMax).ToString("N0") + ".");
            if (Storage.MagLevel(c) > MagActs.LevelMax) Mark("MAG level " + Storage.MagLevel(c), "A MAG reaches level " + MagActs.LevelMax + ".");
            foreach (var k in c.Arts.Now) if (OddArt(c, k) is string why && why.Length > 0) Mark("Photon art " + k.Name, why);
            return found;
        }
    }
}
