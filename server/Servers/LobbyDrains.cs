using System;
using System.Collections.Generic;
using PsuServer.Data;

namespace PsuServer.Servers
{
    /// <summary>Hits that give their owner health or cost them some (added 2026-12-27; Drains). Sega's server tells it as one more answer after the hit's, one nobody made, with the drain's bit in its second word (823A6950).</summary>
    public sealed partial class Lobby
    {
        const uint GivesBit = 0x1000000, CostsBit = 0x2000000;

        /// <summary>What the weapon, bullet or technic behind this hit does to its owner; null: nothing. Players, mags and partners only (823A71E4).</summary>
        Drains.Now DrainOf(Fighter a, uint weapon)
        {
            int rule = (int)combat.Rule("drains_count"), level;
            if (rule == 0 || a.Player?.Character == null) return null;
            uint code = BagFile.GivingOf(a.Player.Character, weapon, HitCast(a.Player, weapon, "drain"), a.Player.CastLevel, out level);
            return Drains.Of(rule, code, level);
        }

        /// <summary>
        /// After a hit took health from a creature: the owner's share of it, added to or taken from theirs, and the answer that says so. Someone whose health their own game keeps (a story partner: MateFighter) is left
        /// alone. A cost can bring its owner down, as on Sega's server.
        /// </summary>
        void Drain(Fighter a, uint from, uint weapon, int taken, List<byte[]> told)
        {
            var d = taken <= 0 ? null : DrainOf(a, weapon);
            if (d == null || d.Does == Drains.Kind.Stronger) return;
            lock (gate)
            {
                Fighter kept;
                if (!fighters.TryGetValue(from, out kept) || kept != a || a.Hp <= 0) return;
                bool gives = d.Does == Drains.Kind.Gives;
                int amount = Math.Min(Drains.Amount(d, taken), gives ? a.MaxHp - a.Hp : a.Hp);
                if (amount <= 0) return;
                a.Hp += gives ? amount : -amount;
                if (a.Hp == 0) { knockouts++; a.Ail?.Take(AllButDeath); }
                told.Add(NobodysHit(from, a, amount, gives ? Healed : Hurt | (a.Hp == 0 ? Dead : 0), 0, gives ? GivesBit : CostsBit));
                Log.Info(NameOf(a) + (gives ? " takes " : " pays ") + amount + " HP by it, " + a.Hp + " left");
                Melty.Pass(gives ? "drain-gives" : "drain-costs");
            }
        }
    }
}
