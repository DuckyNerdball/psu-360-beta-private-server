using System;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Data
{
    /// <summary>
    /// The beasts' nanoblast (added 2026-12-27; the user: yes, 2026-12-27; sheets/nanoblast.json, tools/nanoblast.py). A beast from level 20 fills the same gauge a CAST's SUV weapon has (Suv) and calls it with the same ask; which of
    /// the four it becomes stands in the character's block at +64 (the badge: 823DBB88). While it lasts no weapon, shield or unit counts: attack and defence are the character's own numbers times the type's (823D4D40, 823D5CE8), and
    /// no ailment takes (823D6B18). damage_rules nanoblast_count: 1 the beta's numbers, 2 AOTI's, 0 none of it.
    /// </summary>
    public static class Nanoblast
    {
        public const int First = 1, Types = 4, FirstLevel = 20;
        public const uint Immune = 0x7BE3FF;      // 823D6B18
        public static int Rule = 2;      // damage_rules nanoblast_count (Lobby sets it)
        public const uint AskNumber = 0xE0;      // the number under which a clerk's script asks for another type (0D04): below 100h, or the game sends nothing (822F74A8), and none of the casino's
        /// <summary>What the clerk says to the server's answers from 1 on, and to none.</summary>
        public static readonly string[] Says = { "There you are. Your next\nnanoblast makes you that\nbeast.", "I'm sorry, only Beasts can\nuse a nanoblast.", "That is the one you\nalready have.", "Nanoblasts are switched\noff on this server." };
        public const string NoAnswer = "That didn't work.\nPlease try again later.";
        const byte Beast = 3;
        const int Beta = 1, Tenths = 10, StatAtp = 0, StatDfp = 1, StatAta = 2, StatEvp = 3, StatSta = 4, StatLuck = 5, StatMst = 7, MostPower = 0x7FFF;
        // a type's bytes (tools/nanoblast.py says what each does)
        const int Forward = 0, Down = 1, Plain = 2, Strong = 5, PlainAtp = 8, StrongAtp = 10, Dfp = 12, Ata = 13, Evp = 14, Sta = 15, Bits = 16, TenthForGame = 17, HundredthForGame = 18, SecondsAt = 19;
        const uint Blow = 0x1204, Sure = 1, AilmentSure = 2, NoDefence = 4;
        const uint PlainWord = 0, StrongWord = 1;      // what a changed beast's hit names in the weapon's place (823D5AF8)

        public static bool Is(Character c) { return c != null && BagFile.RaceOf(c) == Beast; }

        /// <summary>The type a character has: 1 for everyone who never chose (and for a save from before 2026-12-27).</summary>
        public static int TypeOf(Character c) { return c.NanoType >= First && c.NanoType <= Types ? c.NanoType : First; }

        /// <summary>What the block holds for it: 0 for who is no beast.</summary>
        public static byte Badge(Character c) { return Rule == 0 || !Is(c) ? (byte)0 : NanoblastRows.Badges[TypeOf(c)]; }

        /// <summary>Whether hits fill their gauge (823D5258): level is not asked of a computer partner (823D5148).</summary>
        public static bool Fills(Character c, bool partner) { return Rule != 0 && Is(c) && (partner || c.Level >= FirstLevel); }

        static sbyte[] Row(int type) { return (Rule == Beta ? NanoblastRows.Beta : NanoblastRows.Aoti)[type - 1]; }

        public static int Seconds(int type) { return Row(type)[SecondsAt]; }

        /// <summary>The 0x34 bytes the game keeps with the beast (823D6B18, 823D5870): the bits, two factors, then the reach of the plain and of the strong attack: two floats, two angles and how many, whole numbers. Little-endian: 822174A8 turns them round.</summary>
        public static byte[] Shape(int type)
        {
            var row = Row(type);
            var b = new byte[0x34];
            b[0] = (byte)row[Bits];
            Put(b, 4, row[TenthForGame] * 0.1f);
            Put(b, 8, row[HundredthForGame] * 0.01f);
            Area(b, 0xC, row, Plain);
            Area(b, 0x20, row, Strong);
            return b;
        }

        static void Area(byte[] b, int at, sbyte[] row, int first)
        {
            const int Turn = 0x10000, Degrees = 360;
            Put(b, at, row[Forward]);
            Put(b, at + 4, row[Down]);
            W.U32(b, at + 8, (uint)((byte)row[first] * Turn / Degrees));
            W.U32(b, at + 12, (uint)((byte)row[first + 1] * Turn / Degrees));
            W.U32(b, at + 16, (byte)row[first + 2]);
        }

        static void Put(byte[] b, int at, float v) { Buffer.BlockCopy(BitConverter.GetBytes(v), 0, b, at, 4); }

        static int Times(int own, sbyte tenths) { return Math.Max(0, Math.Min(MostPower, own * tenths / Tenths)); }

        /// <summary>What they have against a hit (823D5CE8): the character's own numbers, no shield, no unit, no element.</summary>
        public static Combat.Stats Defence(Character c, int type)
        {
            var row = Row(type);
            var own = BagFile.NumbersOf(c).Stats;
            return new Combat.Stats { Atp = own[StatAtp], Ata = own[StatAta], Luck = own[StatLuck], Mst = own[StatMst], Dfp = Times(own[StatDfp], row[Dfp]), Evp = Times(own[StatEvp], row[Evp]), Sta = Times(own[StatSta], row[Sta]) };
        }

        /// <summary>A changed beast's hit (823D4D40): the plain attack names 0, the strong one 1, anything else does nothing. flags: what the game says of the blow itself (hit +3C): how it staggers.</summary>
        public static Combat.Outcome Hit(Combat.Copy k, Character c, int type, uint word, Combat.Stats target, uint flags, uint from, Random dice)
        {
            if (word != PlainWord && word != StrongWord) return new Combat.Outcome();
            var row = Row(type);
            var own = BagFile.NumbersOf(c).Stats;
            int least = row[word == StrongWord ? StrongAtp : PlainAtp], most = row[(word == StrongWord ? StrongAtp : PlainAtp) + 1];
            uint bits = (uint)(byte)row[Bits];
            var hit = Combat.Hit(k, new Combat.Stats { Atp = Times(own[StatAtp], (sbyte)(least + dice.Next(most - least + 1))), Ata = Times(own[StatAta], row[Ata]), Luck = own[StatLuck], Sure = (bits & Sure) != 0, NoDefence = (bits & NoDefence) != 0 }, target, dice);
            if (hit.Damage > 0) { uint reaction = EnemyHits.Reaction(flags | Blow); hit.Reaction = reaction == 0 ? 0 : reaction | from; }
            return hit;
        }
    }
}
