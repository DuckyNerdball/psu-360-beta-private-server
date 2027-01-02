using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// What a Mission Disc holds besides its number: Portable 2 Infinity's Mission Code (added 2026-12-30), the PSP's own 16 bytes (08810620 packs them, 08811038 takes them apart) as 32 hex figures. So it is kept with the item
    /// (BagItem.DiscCode) and, once handed in, with the account (Account.DiscMissions). The same figures are the same code: one the account has already is refused, as on the PSP (0887A5A8). The code fixes the maps, their order, the boss,
    /// the creatures' families and level and the bonuses; which creatures stand where is thrown anew for each run (DungeonMaker).
    /// </summary>
    public sealed class DiscCode
    {
        /// <summary>One of up to five things a code adds: Kind the PSP's number (sheet: bonuses), Sub an element 1 to 6 where it has one, Step 1 to 3.</summary>
        public struct Effect { public int Kind, Sub, Step; }
        public sealed class BonusRow { public int Number; public string Kind, Says; public int[] Steps; }

        public int Area, Boss, Family, Family2, Blocks, Locked, Boost, Rare;
        public int[] Sizes = new int[3], Layouts = new int[3];
        public Effect[] Effects = new Effect[5];

        static readonly Dictionary<int, BonusRow> Bonuses = InfinityDiscRows.Bonuses.ToDictionary(b => b.Number);

        public override string ToString()
        {
            uint a = (uint)(Area | Boss << 4 | Blocks << 10 | Sizes[0] << 12 | Sizes[1] << 15 | Sizes[2] << 18 | Family << 21 | Family2 << 24 | Locked << 27) | (uint)Layouts[0] << 28;
            uint b = (uint)(Layouts[1] | Layouts[2] << 4 | Boost << 8 | Effects[0].Kind << 14 | Effects[0].Sub << 18 | Effects[0].Step << 21 | Effects[1].Kind << 23 | Effects[1].Sub << 27) | (uint)Effects[1].Step << 30;
            uint c = (uint)(Effects[2].Kind | Effects[2].Sub << 4 | Effects[2].Step << 7 | Effects[3].Kind << 9 | Effects[3].Sub << 13 | Effects[3].Step << 16 | Effects[4].Kind << 18 | Effects[4].Sub << 22 | Effects[4].Step << 25);
            return a.ToString("x8") + b.ToString("x8") + c.ToString("x8") + ((uint)Rare).ToString("x8");
        }

        /// <summary>A saved code; null: no code, or one that can't be read.</summary>
        public static DiscCode Read(string text)
        {
            if (text == null || text.Length != 32) return null;
            var w = new uint[4];
            for (int i = 0; i < 4; i++) if (!uint.TryParse(text.Substring(i * 8, 8), NumberStyles.AllowHexSpecifier, CultureInfo.InvariantCulture, out w[i])) return null;
            int F(int word, int at, int bits) => (int)(w[word] >> at & (1u << bits) - 1);
            Effect E(int word, int at, int bits = 2) => new Effect { Kind = F(word, at, 4), Sub = F(word, at + 4, 3), Step = F(word, at + 7, bits) };
            var c = new DiscCode { Area = F(0, 0, 4), Boss = F(0, 4, 6), Blocks = F(0, 10, 2), Sizes = new[] { F(0, 12, 3), F(0, 15, 3), F(0, 18, 3) }, Family = F(0, 21, 3), Family2 = F(0, 24, 3), Locked = F(0, 27, 1), Layouts = new[] { F(0, 28, 4), F(1, 0, 4), F(1, 4, 4) },
                Boost = F(1, 8, 6), Effects = new[] { E(1, 14), E(1, 23), E(2, 0), E(2, 9), E(2, 18) }, Rare = F(3, 0, 7) };
            return c.Area > 0 && c.Boss > 0 && c.Blocks > 0 ? c : null;
        }

        /// <summary>The bonuses with their numbers, in percent (a rate's own percent, or what is added to a hundred).</summary>
        public IEnumerable<(BonusRow Row, int Percent, int Sub)> Has() => Effects.Where(e => e.Kind > 0 && e.Step > 0 && Bonuses.ContainsKey(e.Kind)).Select(e => (Bonuses[e.Kind], Bonuses[e.Kind].Steps[Math.Min(e.Step, Bonuses[e.Kind].Steps.Length) - 1], e.Sub));
        /// <summary>A bonus of the code in percent, 0 without it.</summary>
        public int Of(string kind) => Has().Where(b => b.Row.Kind == kind).Sum(b => b.Percent);
        /// <summary>What the chance of something good is multiplied by (088184A0): the creatures' extra levels raise it too.</summary>
        public double DropRate => 1 + Boost / 49.0 + Of("drop") / 100.0;

        public string AreaName => InfinityDiscRows.AreaNames.TryGetValue(Area, out var n) ? n : "Area " + Area;
        public string BossName => InfinityDiscs.BossNumbered(Boss)?.Name ?? "Boss " + Boss;
        /// <summary>What the PSP calls the mission: "Verdant Great Beast".</summary>
        public string Title => AreaName + " " + (InfinityDiscs.BossNumbered(Boss)?.Title ?? BossName);
        /// <summary>"Monster level +17", or nothing without one.</summary>
        public string BoostText => Boost > 0 ? "Monster level +" + Boost : "";
        static string Element(int sub) => Zones.ElementNames.TryGetValue(sub, out var n) ? n : "an element";
        public IEnumerable<string> BonusTexts => Has().Select(b => string.Format(CultureInfo.InvariantCulture, b.Row.Says, (b.Percent > 0 ? "+" : "") + b.Percent, Element(b.Sub)));
        /// <summary>The whole of it in one line for the chat.</summary>
        public string Told => string.Join(", ", new[] { Title, "boss " + BossName, Blocks + " blocks and the boss's", BoostText }.Concat(BonusTexts).Where(x => x.Length > 0));
        /// <summary>What it adds, a line each, for a counter's window.</summary>
        public string Lines => string.Join("\n", new[] { "Boss: " + BossName, BoostText }.Concat(BonusTexts).Where(x => x.Length > 0));
    }
}
