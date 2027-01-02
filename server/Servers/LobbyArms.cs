using System;
using System.Collections.Generic;
using System.Linq;
using System.Runtime.CompilerServices;
using PsuServer.Data;
using PsuServer.Generated;

namespace PsuServer.Servers
{
    /// <summary>Gawik Vopa's trades in the game (added 2026-12-30; ArmsShop.cs has the rules, CasinoScript.ArmsDealer his words): what is on the table for a player, and the trade itself.</summary>
    public sealed partial class Lobby
    {
        /// <summary>The trade a player last looked at: which weapon they were shown, and what they got for it.</summary>
        sealed class ArmsTable { public int Number; public long Weapon; public bool Shown; public int Element, Percent; }
        static readonly ConditionalWeakTable<Session, ArmsTable> armsTables = new ConditionalWeakTable<Session, ArmsTable>();

        /// <summary>What his script asks (0D04). Everything is looked at again for each question, and once more before anything is taken.</summary>
        public int ArmsAnswer(Session s, int value)
        {
            var c = s.Character;
            if (c == null || value < 0 || !ArmsShop.IsAt(map.Id)) return ArmsShop.Closed;
            ArmsShop.Read(value, out int what, out int which);
            var table = armsTables.GetOrCreateValue(s);
            if (what == ArmsShop.AskWho) return BagFile.IsWoman(c) ? ArmsShop.Woman : ArmsShop.Man;
            if (what == ArmsShop.AskShow) { table.Number = ArmsShop.ByNumber(which) == null ? 0 : which; table.Shown = false; table.Weapon = 0; return table.Number; }
            var trade = ArmsShop.ByNumber(table.Number);
            if (trade == null) return ArmsShop.Closed;
            var look = ArmsShop.LookAt(s.Account, c, trade);
            switch (what)
            {
                case ArmsShop.AskHave: return which < trade.Needs.Length ? ArmsShop.Have(c, trade.Needs[which]) : 0;
                case ArmsShop.AskState: table.Shown = look.State == ArmsShop.Ready; table.Weapon = look.Weapon?.Id ?? 0; return look.State;
                case ArmsShop.AskTaken: return look.Weapon == null ? 0 : BagFile.ElementPercent(look.Weapon) > 0 ? 2 : 1;
                case ArmsShop.AskGrind: return look.Weapon?.Grind ?? 0;
                case ArmsShop.AskElement: return look.Weapon == null ? 0 : BagFile.ElementNumber(look.Weapon);
                case ArmsShop.AskPercent: return look.Weapon == null ? 0 : BagFile.ElementPercent(look.Weapon);
                case ArmsShop.AskOthers: return look.Others;
                case ArmsShop.AskWhich: return trade.Number;
                case ArmsShop.AskGroup: return ArmsShop.GroupNumber(trade.Group);
                case ArmsShop.AskNewElement: return table.Element;
                case ArmsShop.AskNewPercent: return table.Percent;
                case ArmsShop.AskTrade: return ArmsTrade(s, table, look);
                default: return ArmsShop.Closed;
            }
        }

        /// <summary>All or nothing, in one step: what he takes leaves the bag, what he gives goes in, one save. A second Yes finds nothing on the table (Shown).</summary>
        int ArmsTrade(Session s, ArmsTable table, ArmsShop.Look look)
        {
            var c = s.Character;
            var t = look.Trade;
            bool shown = table.Shown;
            table.Shown = false;
            if (!shown) return ArmsShop.Changed;
            if (look.State != ArmsShop.Ready) return look.State;
            if ((look.Weapon?.Id ?? 0) != table.Weapon) return ArmsShop.Changed;
            var roll = ArmsShop.Roll(t, look.Weapon);
            string gone = string.Join(", ", look.Takes.Select(k => k.Key.Name + (k.Key.Grind > 0 ? " +" + k.Key.Grind : "") + (BagFile.ElementPercent(k.Key) > 0 && k.Key == look.Weapon ? " " + ArmsShop.ElementName(BagFile.ElementNumber(k.Key)) + " " + BagFile.ElementPercent(k.Key) + " %" : "") + " x" + k.Value));

            var before = c.Items.Now.Select(i => new KeyValuePair<BagItem, int>(i, i.Count)).ToArray();
            foreach (var k in look.Takes)
            {
                k.Key.Count -= k.Value;
                if (k.Key.Count <= 0) c.Items.Remove(k.Key);
            }
            int places = c.Items.Count;
            uint id = (uint)BagFile.NewId(c);
            if (!BagFile.Add(c, id, t.Code, t.Name, t.Count, out var into))
            {
                foreach (var b in before) b.Key.Count = b.Value;
                c.Items = new SharedList<BagItem>(before.Select(b => b.Key));
                Log.Info("arms shop: no room in " + c.Name + "'s bag for " + t.Name + ", nothing taken");
                return ArmsShop.Full;
            }
            if (roll.Element > 0) { into.Element = roll.Element; into.ElementPercent = roll.Percent; }
            if (c.Items.Count > places) BagFile.KeepOffPalette(c, into);
            if (t.Once.Length > 0) { var had = s.Account.OnceTraded ?? (s.Account.OnceTraded = new List<string>()); lock (had) had.Add(t.Once); }
            table.Element = roll.Element;
            table.Percent = roll.Percent;
            storage.Save(s.Account);

            foreach (var k in look.Takes) TakeOffBag(s, (uint)k.Key.Id, k.Value);
            ShowNew(s, into, t.Count, 0);
            Log.Info("arms shop: " + c.Name + " gave " + gone + " for " + t.Name + (t.Count > 1 ? " x" + t.Count : "") + (roll.Element > 0 ? " " + ArmsShop.ElementName(roll.Element) + " " + roll.Percent + " %" : ""));
            return roll.Element > 0 ? ArmsShop.DoneElement : ArmsShop.Done;
        }
    }
}
