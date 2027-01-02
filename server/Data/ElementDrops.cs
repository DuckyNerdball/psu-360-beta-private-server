using System;
using System.Collections.Generic;
using System.Linq;
using System.Security.Cryptography;
using PsuServer.Generated;
using R = PsuServer.Generated.ElementDropRows;

namespace PsuServer.Data
{
    /// <summary>
    /// Guns and line shields that drop with an element of their own (added 2026-12-29; sheets/element_drops.json says whose number is whose): only as a drop, only in Infinity's missions at Clad 6's counter, and guns in the sheet's guns_also too. A shield
    /// by Infinity's own rule (08ABCA48: element by its maker, 08ABCFC0: percent), past its 60 by ours; a gun by ours. The element goes where a synthesized thing has its own (BagItem.Element), so saves, storage, trade,
    /// shops and the floor carry it already. In the beta a gun's own element counts nothing and shows nowhere: a shot has its bullet's (823A83A8). Here both count (Factor), a plain shot has the gun's; status and look
    /// stay the bullet's. The item window shows the gun's where the bullet has none (game patch gun-own-element-).
    /// </summary>
    public static class ElementDrops
    {
        const int Elements = 6;
        const double TwoTo64 = 18446744073709551616.0, All = 100;

        static readonly RandomNumberGenerator dice = RandomNumberGenerator.Create();      // System.Random has 31 bits: it can't throw one in 1,000,000,000,000
        static ulong Throw() { var b = new byte[8]; dice.GetBytes(b); return BitConverter.ToUInt64(b, 0); }      // GetBytes may be called by several threads at once
        /// <summary>0 up to 1, never 1.</summary>
        static double Share() => (Throw() >> 11) / (double)(1UL << 53);
        static int Below(int n) => (int)(Share() * n);
        /// <summary>One in so many, exact to a part in ten million up to 1,000,000,000,000.</summary>
        static bool OneIn(long n) => Throw() < (n <= 1 ? ulong.MaxValue : (ulong)(18446744073709551616m / n));

        // test servers only: PSU_TEST_ELEMENTS="<guns' chance in percent> <the rarest: one in>"
        static readonly string[] Test = (Environment.GetEnvironmentVariable("PSU_TEST_ELEMENTS") ?? "").Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
        static readonly double Chance = Test.Length > 0 ? double.Parse(Test[0], System.Globalization.CultureInfo.InvariantCulture) : R.GunChance;
        static readonly long Rarest = Test.Length > 1 ? long.Parse(Test[1]) : R.RarestOneIn;

        /// <summary>One of Infinity's missions at Clad 6's counter, by its quest number.</summary>
        public static bool Here(int quest) => R.On && Counters.Missions.Any(m => m.Quest == quest && m.Counter == R.Counter && m.Group != null && m.Group.EndsWith(R.Ending, StringComparison.Ordinal)) || R.On && Dungeons.IsRun(quest);      // and in the random dungeons (added 2026-12-30)

        /// <summary>One where only guns may have an element, by its name (added 2026-12-30: Plant Recovery, the rare one).</summary>
        public static bool GunsHere(int quest) => R.On && R.GunsAlso.Length > 0 && Counters.Missions.Any(m => m.Quest == quest && Array.IndexOf(R.GunsAlso, m.Group) >= 0);

        /// <summary>The guns meant: not the launchers, cards, R-Mags and T-Mags.</summary>
        public static bool IsGun(uint code) => code >> 24 == BagFile.WeaponType && Array.IndexOf(R.Kinds, (int)(code >> 16 & 0xFF)) >= 0 && !Mags.Contains(code);
        static readonly HashSet<uint> Mags = new HashSet<uint>(MagTypeRows.All.SelectMany(m => new[] { m.Code, m.Old }));      // an R-Mag was a machinegun by its number until 2026-12-26, and is where the types are off

        /// <summary>A gun whose own element counts and shows.</summary>
        public static bool Counts(BagItem gun) => R.On && gun != null && gun.Element > 0 && IsGun((uint)gun.Code);

        /// <summary>What a creature or box leaves, as it lies there: with an element of its own, or null for one as always.</summary>
        public static BagItem Of(int quest, uint code, string name, int count)
        {
            bool gun = IsGun(code), shield = code >> 24 == BagFile.LineType;
            if (count == 1 && !gun && !shield && code >> 24 == BagFile.WeaponType && !Mags.Contains(code) && BagFile.OwnElementOf(code, out _) == 0 && Dungeons.AllWeapons(quest)) return With(Dungeons.ElementOf(quest, false, (0, 0), Infinitys), code, name);      // any weapon, by a disc's code (added 2026-12-30)
            if (count != 1 || !gun && !shield || !Here(quest) && !(gun && GunsHere(quest))) return null;
            var thrown = gun ? Gun() : Shield(code);
            if (Dungeons.IsRun(quest) && (gun || BagFile.OwnElementOf(code, out _) == 0)) thrown = Dungeons.ElementOf(quest, shield, thrown, gun ? new Func<int>(() => Falling(R.GunFrom, R.GunTo, R.GunHalf)) : Infinitys);
            return With(thrown, code, name);
        }

        static BagItem With((int Element, int Percent) thrown, uint code, string name)
        {
            var (element, percent) = thrown;
            return element == 0 ? null : new BagItem { Code = code, Count = 1, Type = (int)(code >> 24), Name = name, Element = element, ElementPercent = percent };
        }

        public static (int Element, int Percent) Gun()
        {
            if (OneIn(Rarest)) return (1 + Below(Elements), R.Rarest);
            return Share() * All < Chance ? (1 + Below(Elements), Falling(R.GunFrom, R.GunTo, R.GunHalf)) : (0, 0);
        }

        public static (int Element, int Percent) Shield(uint code)
        {
            int own = BagFile.OwnElementOf(code, out int least), element = own;
            if (own == 0)
            {
                var row = R.ByMaker[Math.Min((int)(code & 0x3F), R.ByMaker.Length - 1)];
                double at = Share() * All;
                while (element < Elements && at >= row[element]) at -= row[element++];
                if (element == 0) return (0, 0);
            }
            int percent = R.ArmorPast && Share() * All < R.PastChance ? Falling(R.PastFrom, R.PastTo, R.PastHalf) : Infinitys();
            return (element, Math.Max(percent, least));      // a shield that has one anyway keeps it, and never less of it
        }

        /// <summary>08ABCFC0.</summary>
        static int Infinitys()
        {
            int wide = R.ArmorHigh - R.ArmorLow;
            double bell = Math.Sqrt(-2 * Math.Log(1 - Share())) * Math.Cos(2 * Math.PI * Share());
            int percent = (int)(wide / R.ArmorSpread * bell + wide * 0.5 + 0.5) + R.ArmorLow;
            if (percent < 1 || percent > R.ArmorMost) percent = R.AgainFrom + Below(R.AgainTo - R.AgainFrom + 1);
            return percent;
        }

        /// <summary>From low to high, half as likely every so many points.</summary>
        static int Falling(int from, int to, int half)
        {
            double each = Math.Pow(0.5, 1.0 / half), at = Share() * (1 - Math.Pow(each, to - from + 1));
            return Math.Min(to, from + (int)(Math.Log(1 - at) / Math.Log(each)));
        }

        /// <summary>A shot of a gun with an element of its own: how much of its and its bullet's counts. What Stats has at this point is the bullet's.</summary>
        public static void Mark(Combat.Stats hit, BagItem gun)
        {
            if (!Counts(gun) || !Zones.ElementBytes.TryGetValue(gun.Element, out int own)) return;
            double mine = gun.ElementPercent;
            if (hit.Element == 0 || hit.ElementPercent <= 0) hit.Both = new[] { (own, mine * R.GunAlone) };
            else if (hit.Element == own) hit.Both = new[] { (own, Math.Min(R.SameMost, mine * R.GunSame + hit.ElementPercent * R.BulletSame)) };
            else hit.Both = new[] { (own, mine * R.GunSplit), (hit.Element, hit.ElementPercent * R.BulletSplit) };
        }

        /// <summary>Each element against the creature's by itself, as Combat.ElementFactor has one (823AB410), then together.</summary>
        public static double Factor(Combat.Stats a, Combat.Stats t)
        {
            double sum = 1;
            foreach (var (element, percent) in a.Both)
                if ((element & t.Element & 7) != 0) sum += (((element ^ t.Element) & 8) != 0 ? 1 : -1) * (Math.Min(All, percent) + Math.Min(All, t.ElementPercent)) / All;
            return Math.Max(0, sum);
        }

        /// <summary>What the chat says of it: "Viper: Ice 23 %".</summary>
        public static string Told(BagItem thing) =>
            thing != null && thing.Element > 0 && (Counts(thing) || thing.Code >> 24 == BagFile.LineType) && Zones.ElementNames.TryGetValue(thing.Element, out var name) ? thing.Name + ": " + name + " " + thing.ElementPercent + " %" : null;
    }
}
