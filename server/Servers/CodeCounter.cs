using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Data;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Servers
{
    /// <summary>
    /// The Code counter behind Clad 6's console (sheets/infinity_discs.json, added 2026-12-25). The PSP's own window (code register, disc register, merge) isn't in this
    /// game, so it is a counter of the game's: its first window has the discs in the bag and the missions that are open, a line picked there hands the disc in.
    /// The user's rule: a disc handed in by any member opens its mission for the whole party. It is saved with the account of who handed it in; the others have it
    /// for as long as they are together. A list is put together when it is asked for and a mission started when it is still in it, so joining, leaving, another
    /// leader or a lost connection need no message of their own; a mission under way goes on whoever leaves.
    /// Since 2026-12-30 a disc holds the code of a random dungeon (DiscCode): what is in it stands in the window's lines, and its line in the Mission Counter starts the dungeon (Dungeons, OpenDungeon).
    /// </summary>
    public sealed partial class GameProtocolServer
    {
        const int DiscLine = 7360000, OpenLine = 7360500, AboutLine = 7360999;      // the lines' numbers, where missions have their quests

        /// <summary>The codes this player has handed in. A disc from before the dungeons was kept by its number alone: it gets its code now, once and for all.</summary>
        List<DiscCode> DiscsOf(Session s)
        {
            var a = s.Account;
            if (a == null) return new List<DiscCode>();
            var codes = CodesOf(a);
            lock (codes)
            {
                if (a.DiscCodes != null && a.DiscCodes.Count > 0 && DungeonMaker.Discs().Count > 0)
                {
                    foreach (int old in a.DiscCodes)
                    {
                        int number = old;
                        if (DungeonMaker.Draw(ref number) is DiscCode code) codes.Add(code.ToString());
                    }
                    a.DiscCodes = new List<int>();
                    storage.Save(a);
                }
                return codes.Select(DiscCode.Read).Where(c => c != null).ToList();
            }
        }

        static List<string> CodesOf(Account a) { lock (a) return a.DiscMissions ?? (a.DiscMissions = new List<string>()); }

        /// <summary>The mission counter's list with what the party's discs open.</summary>
        List<Counters.Mission> WithDiscs(Session s, List<Counters.Mission> missions)
        {
            if (InfinityDiscRows.On && s.Counter?.Number == InfinityDiscRows.AtCounter) missions.AddRange(InfinityDiscs.Opened(InfinityDiscs.First.Concat(Party.Of(s).SelectMany(DiscsOf))));
            return missions;
        }

        /// <summary>The mission picked. The GUARDIANS counter lists copies under its section's name (GuardianMissions): what is held, recorded and rewarded is the mission itself, by its own name (added 2026-12-27).</summary>
        Counters.Mission Picked(Session s, uint quest)
        {
            var same = MissionsAt(s).Where(x => (uint)x.Quest == quest).ToList();
            if (s.Counter?.List == "guardians") return same.Select(m => storage.Missions(m.City).FirstOrDefault(x => x.Id == m.Id) ?? m).FirstOrDefault();
            return same.FirstOrDefault();
        }

        /// <summary>
        /// A disc's line was picked: its dungeon, drawn and built now, for whoever is in the party and comes into it later. Everyone hears what the code adds; null when it can't be made, and the one who asked hears that.
        /// </summary>
        Counters.Mission OpenDungeon(Session s, Counters.Mission line)
        {
            var asked = Dungeons.Asked(line.Quest);
            if (asked == null) return null;
            Dungeons.Sweep(instance =>
            {
                lock (sessions) if (sessions.Values.Any(x => x.Instance == instance || x.Held?.Instance == instance)) return true;
                return BlocksOfNow(instance).Any(b => b.Count > 0);
            });
            var (code, rank) = asked.Value;
            var m = Dungeons.Open(code, rank, line.Quest, (mission, at) => storage.LootOf(mission, at), out string why);
            if (m == null)
            {
                Log.Warn(s.Conn.Name + " can't start " + line.Title + ": " + why);
                Lobby.Say(s, "This mission can't be opened now. Your code is kept.");
                return null;
            }
            foreach (var o in Party.Of(s).Where(x => x.Character != null)) foreach (var told in Lobby.InLines(m.Title + ": boss " + code.BossName + ", creatures' level " + m.EnemyLevel + string.Concat(code.BonusTexts.Select(b => ", " + b)))) Lobby.Say(o, told);
            return m;
        }

        /// <summary>The discs in the bag with their codes; one seen for the first time is saved with its code.</summary>
        List<(BagItem Item, DiscCode Code)> DiscsInBag(Session s)
        {
            bool drawn = false;
            var list = new List<(BagItem, DiscCode)>();
            foreach (var i in s.Character.Items.Now)
            {
                string had = i.DiscCode;
                if (!(InfinityDiscs.CodeIn(i) is DiscCode code)) continue;
                drawn |= i.DiscCode != had;
                if (list.Count < OpenLine - DiscLine) list.Add((i, code));
            }
            if (drawn) storage.Save(s.Account);
            return list;
        }

        List<Counters.Mission> CodeMissions(Session s)
        {
            var list = new List<Counters.Mission>();
            void Line(string group, string title, string place, string orders, string more, int number, int level = 0) => list.Add(new Counters.Mission { Id = "code-" + number, City = s.Counter.City, Group = group, Rank = "C",
                Title = title, Location = place, Orders = orders, ClearText = more, Counter = s.Counter.Number, Order = list.Count, Quest = number, RequiredLevel = level, EnemyLevel = -1, Difficulty = 1, PartyMin = 1, PartyMax = 6 });
            const string Here = "Code Counter";
            var mine = InfinityDiscs.First.Concat(DiscsOf(s)).Select(c => c.ToString()).ToList();
            var bag = DiscsInBag(s);
            for (int i = 0; i < bag.Count; i++)
            {
                var code = bag[i].Code;
                Line("Hand in a Mission Disc", "Disc: " + code.Title, code.BossName, code.Lines, mine.Contains(code.ToString()) ? "You have this very one already." : (code.BoostText.Length > 0 ? code.BoostText + "\n" : "") + "The disc is used up.", DiscLine + i);
            }
            if (bag.Count == 0) Line("Hand in a Mission Disc", "No Mission Discs", Here, "You carry no Mission Discs.", "", DiscLine, 9999);       // greyed
            int at = OpenLine;
            var party = Party.Of(s).Select(who => (Who: who, Codes: DiscsOf(who))).ToList();
            foreach (var (code, title) in InfinityDiscs.Named(InfinityDiscs.First.Concat(party.SelectMany(p => p.Codes))))      // the names they have in the Mission Counter
            {
                var who = party.FirstOrDefault(p => p.Codes.Any(c => c.ToString() == code.ToString())).Who;
                if (at < AboutLine) Line("Missions open now", title, code.BossName, code.Lines, (who == null ? "Everyone has it." : who == s ? "From your own disc." : "From " + who.Character?.Name + "'s disc."), at++);
            }
            Line("About Mission Discs", "About Mission Discs", Here, "A disc opens a random mission in the Mission Counter's Infinity Missions, for your whole party.", "It stays with whoever handed it in.", AboutLine);
            return list;
        }

        /// <summary>A line picked at the Code counter. As at the Type Counter the game hears 'not met' and stays open; the chat says what happened.</summary>
        void CodePicked(Session s, uint line)
        {
            s.Conn.Send(MissionStartReply.Build(s.Lid, s.Gid, MissionNotMet));
            if (line >= OpenLine)
            {
                Lobby.Say(s, line == AboutLine ? "Hand a disc in here. Its mission is then open for your whole party," : "It waits at the Mission Counter, under Infinity Missions.");
                if (line == AboutLine) Lobby.Say(s, "at the Mission Counter under Infinity Missions, whenever you are with them.");
                return;
            }
            var bag = DiscsInBag(s);
            int at = (int)line - DiscLine;
            if (at < 0 || at >= bag.Count) { Lobby.Say(s, "That disc isn't in your bag any more. Open the counter again."); return; }
            var (item, code) = bag[at];
            string text = code.ToString();
            var codes = CodesOf(s.Account);
            lock (codes)
            {
                bool had = codes.Contains(text) || InfinityDiscs.First.Any(c => c.ToString() == text);
                if (had || codes.Count >= InfinityDiscRows.Most)        // as the PSP: the same code twice, or no room, and the disc stays (0887A5A8)
                {
                    Lobby.Say(s, had ? "You have handed in this very code before. You keep the disc." : "You can't keep more than " + InfinityDiscRows.Most + " mission codes. You keep the disc.");
                    return;
                }
                codes.Add(text);
            }
            uint id = (uint)item.Id;
            if (item.Count > 1) { item.Count--; item.Disc = 0; item.DiscCode = ""; } else s.Character.Items.Remove(item);
            storage.Save(s.Account);
            Lobby.TakeOffBag(s, id, 1);
            string title = InfinityDiscs.TitleOf(code);
            Log.Info(s.Character.Name + " handed in Mission Disc " + text + ": " + title + " is open for a party of " + Party.Of(s).Count);
            Lobby.Say(s, "Mission open: " + title + ". Look under Infinity Missions.");
            foreach (var o in Party.Of(s).Where(x => x != s && x.Character != null)) Lobby.Say(o, s.Character.Name + "'s disc opens " + title + " for your party.");
            foreach (var o in Party.Of(s).Where(x => x.Character != null)) foreach (var told in InThree(code)) Lobby.Say(o, told);
            Melty.Pass("disc-handed-in");
        }

        /// <summary>What a code holds, in lines a chat window takes (80 letters).</summary>
        static IEnumerable<string> InThree(DiscCode code) => Lobby.InLines(code.Told);
    }
}
