using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// What Gawik Vopa says and shows as the Desert Arms Shop (sheets/arms_shop.json, added 2026-12-30): SEGA's conversation (Shop, Talk, Cancel; lw_Weapon_Exchange_Talk of GUARDIANS-Dagora.nbl), then our windows instead of
    /// its mission counter: the kind of thing, the thing, what it is, what it needs and how many of each the player has, the very weapon he would take, and a question before he takes anything.
    /// The server is asked as the casino's scripts do it (0D04); it remembers which trade is on the table (LobbyArms.cs).
    /// </summary>
    public static partial class CasinoScript
    {
        const float ArmsBubbleWidth = 0.5f, ArmsBubbleHeight = 0.25f;      // as SEGA's cw_Mes_Npc_Default_Fukidashi

        sealed partial class Writer
        {
            /// <summary>A bubble over the person, SEGA's text as it is, pages and all.</summary>
            public void Bubble(string text, int talk) { Num(0); Num(0); Num(0); Num(Text(text)); Float(ArmsBubbleWidth); Float(ArmsBubbleHeight); Num(talk); Sys(TalkScript.Bubble); Op(Wait); }
            public void Shop(int what, int which = 0) { Num((int)ArmsShop.AskNumber); Num(ArmsShop.Question(what, which)); Call(SetNumber); }
            /// <summary>Goes on when this is the answer on the stack, and takes it off; otherwise to the label with the answer still there.</summary>
            public void If(int answer, string otherwise) { Num(answer); Op(Over); Op(Equal); JumpZero(otherwise); Op(Drop); }
        }

        static char NumberAt(int i) => (char)(Number + i);
        static char InsertedAt(int i) => (char)(Inserted + i);

        /// <summary>The windows of what a trade needs, two things to a window.</summary>
        public static List<string> ArmsNeeds(ArmsShopRows.Trade t)
        {
            const int each = 2;
            int pages = (t.Needs.Length + each - 1) / each;
            return Enumerable.Range(0, pages).Select(p => (p == 0 ? "I need" : "And") + (t.Needs.Length - p * each > 1 ? " these." : " this.") + " You have:"
                + string.Concat(t.Needs.Skip(p * each).Take(each).Select((n, i) => "\n" + NumberAt(i) + " of " + n.Count + " " + n.Name))).ToList();
        }

        public static Routine ArmsDealer(int talk, List<string> texts)
        {
            var c = new Writer(texts);
            var trades = ArmsShopRows.Trades;
            var groups = ArmsShopRows.Groups.Where(g => trades.Any(t => t.Group == g.Key)).ToArray();
            c.Sys(TalkScript.PadOff);
            c.Shop(ArmsShop.AskWho);
            c.If(ArmsShop.Man, "not-man"); c.Bubble(ArmsShopRows.GreetMan, talk); c.Go("main");
            c.Label("not-man"); c.If(ArmsShop.Woman, "not-woman"); c.Bubble(ArmsShopRows.GreetWoman, talk); c.Go("main");
            c.Label("not-woman"); c.Op(Drop); c.Bubble(ArmsShopRows.Greet, talk);

            c.Label("main");
            c.Choose("Desert Arms Shop", new[] { ArmsShopRows.ShopLabel, ArmsShopRows.TalkLabel, ArmsShopRows.CancelLabel }, "bye", "shop", "story", "bye");
            c.Label("story"); c.Bubble(ArmsShopRows.Story, talk); c.Go("main");
            c.Label("bye"); c.Bubble(ArmsShopRows.Bye, talk); c.Go("end");

            c.Label("shop");
            c.Choose("What do you want to see?", groups.Select(g => g.Value).Concat(new[] { "How does it work?", "Back" }).ToArray(), "main", groups.Select(g => "group " + g.Key).Concat(new[] { "how", "main" }).ToArray());
            c.Label("how");
            c.Window("I don't want your Meseta. Bring\nme what I ask for, and I give\nyou something rare for it.");
            c.Window("It must all be in your bag, not\nin storage, and nothing of it\nmay be equipped.");
            c.Window("A new weapon starts at +0. If\nthe old one was ground, that is\nlost.");
            c.Window("I always show you what I take,\nand I ask before I take it.");
            c.Go("shop");
            foreach (var g in groups)
            {
                var here = trades.Where(t => t.Group == g.Key).ToArray();
                c.Label("group " + g.Key);
                c.Choose("What do you want?", here.Select(t => t.Label).Concat(new[] { "Back" }).ToArray(), "shop", here.Select(t => "trade " + t.Id).Concat(new[] { "shop" }).ToArray());
            }

            int gives = c.Block(trades.Select(t => t.Label)), elements = c.Block(Enumerable.Range(0, ArmsShop.Elements + 1).Select(ArmsShop.ElementName));
            foreach (var t in trades)
            {
                c.Label("trade " + t.Id);
                c.Shop(ArmsShop.AskShow, t.Number); c.Op(Drop);
                c.Window(t.Gives);
                int at = 0;
                foreach (var page in ArmsNeeds(t))
                {
                    int many = Math.Min(2, t.Needs.Length - at);
                    for (int i = many - 1; i >= 0; i--) c.Shop(ArmsShop.AskHave, at + i);
                    c.Show(page, many, 0);
                    at += many;
                }
                c.Go("deal");
                c.Label("find " + t.Id);
                foreach (var n in t.Needs) c.Window(n.Find);
                c.Go("group " + t.Group);
            }

            // from here on every trade is alike: the server knows which one it is
            c.Label("deal");
            c.Shop(ArmsShop.AskState);
            c.If(ArmsShop.Ready, "why");
            c.Shop(ArmsShop.AskTaken);                        // is a weapon among the things he takes? 0 no, 1 without an element, 2 with one
            c.If(0, "taken"); c.Go("sure");
            c.Label("taken");
            c.If(1, "taken-element");
            c.Shop(ArmsShop.AskGrind);
            Named(c, gives); c.Show("I'll take this one from you:\n" + InsertedAt(0) + " +" + NumberAt(0) + "\nIt has no element.", 1, 1);
            c.Go("grind");
            c.Label("taken-element");
            c.Op(Drop);
            c.Shop(ArmsShop.AskPercent); c.Shop(ArmsShop.AskGrind);
            c.Shop(ArmsShop.AskElement); c.Num(elements); c.Op(Add); Named(c, gives);
            c.Show("I'll take this one from you:\n" + InsertedAt(0) + " +" + NumberAt(0) + "\n" + InsertedAt(1) + " " + NumberAt(1) + " %", 2, 2);
            c.Label("grind");
            c.Shop(ArmsShop.AskGrind); c.JumpZero("several");
            c.Window("It is ground. That is lost: the\nnew one starts at +0.");
            c.Label("several");
            c.Shop(ArmsShop.AskOthers); c.JumpZero("sure");
            c.Shop(ArmsShop.AskOthers);
            c.Show("You have " + NumberAt(0) + " more of them. I\ntake the weakest. To keep it,\nput it in storage first.", 1, 0);
            c.Label("sure");
            c.Ask("Is it a deal?", new[] { "Yes, trade them", "No" });
            c.If(0, "no");
            c.Shop(ArmsShop.AskTrade);
            c.If(ArmsShop.Done, "done-element");
            Named(c, gives); c.Show("It's a deal, my friend!\nYou got: " + InsertedAt(0) + "\nIt is in your bag.", 0, 1);
            c.Go("back");
            c.Label("done-element");
            c.If(ArmsShop.DoneElement, "why");
            c.Shop(ArmsShop.AskNewPercent);
            c.Shop(ArmsShop.AskNewElement); c.Num(elements); c.Op(Add); Named(c, gives);
            c.Show("It's a deal, my friend!\nYou got: " + InsertedAt(0) + "\n" + InsertedAt(1) + " " + NumberAt(0) + " %", 1, 2);
            c.Go("back");
            c.Label("no");
            c.Op(Drop);
            c.Window("No? Then keep your things. The\noffer stands.");
            c.Go("back");

            c.Label("why");
            foreach (var (state, text) in new[] {
                (ArmsShop.Worn, "You have it equipped. Take it\noff first, then ask me again.\nNothing was taken."),
                (ArmsShop.Full, "Your bag is full. Make room and\nask me again.\nNothing was taken."),
                (ArmsShop.Once, "You had your special weapon\nalready. One for each account,\nthat's my rule!"),
                (ArmsShop.Best, "Yours is as strong as it gets. I\ncan't give you a better one.\nNothing was taken."),
                (ArmsShop.Changed, "Your bag has changed. Have a\nlook and ask me again.\nNothing was taken.") })
            {
                c.If(state, "not" + state);
                c.Window(text);
                c.Go("back");
                c.Label("not" + state);
            }
            c.If(ArmsShop.Missing, "closed");
            c.Window("You don't have it all in your\nbag yet. Bring me the rest!");
            c.Ask("What now?", new[] { "Where do I find it?", "Back" });
            c.If(0, "back-drop");
            c.Shop(ArmsShop.AskWhich);
            foreach (var t in trades) { c.If(t.Number, "find-not " + t.Id); c.Go("find " + t.Id); c.Label("find-not " + t.Id); }
            c.Label("back-drop");
            c.Op(Drop);
            c.Label("back");
            c.Shop(ArmsShop.AskGroup);
            for (int i = 0; i < groups.Length; i++) { c.If(ArmsShop.GroupNumber(groups[i].Key), "not-group" + i); c.Go("group " + groups[i].Key); c.Label("not-group" + i); }
            c.Label("closed");
            c.Op(Drop);
            c.Window("The shop is closed right now.\nCome back another time!\nNothing was taken.");
            return c.End(talk, TalkScript.TalkEnd);
        }

        /// <summary>The name of what this trade gives, for a window's text.</summary>
        static void Named(Writer c, int gives) { c.Shop(ArmsShop.AskWhich); c.Num(gives - 1); c.Op(Add); }
    }
}
