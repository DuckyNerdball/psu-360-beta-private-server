using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Data;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Servers
{
    /// <summary>
    /// Calling a SUV weapon (added 2026-12-27; Suv). The player's game holds them still while it asks (C2S 0110 kind 1), so every ask gets an answer: the player's action 13h to everybody, or S2C 0111 kind 0, a refusal. It ends the
    /// thing itself after some seven seconds; the next thing the player does says so. Whatever goes wrong (its model never loads, a scene begins: then the game asks for the end itself, kind 6), 0111 kind 5 takes the player out of both
    /// of its states and back on their feet (8223BAD0). It is sent after SuvLimitMs too when nothing was heard: to a player who only stood still it does nothing.
    /// </summary>
    public sealed partial class Lobby
    {
        const byte SuvAction = 0x13, SuvStrikes = 0x14, SuvRefused = 0, SuvOver = 5, FirstAttack = 4, LastAttack = 5;
        const int SuvLimitMs = 15000;

        /// <summary>
        /// Who an ask is for: the player, or their own computer partner or mag, whose brain calls one by itself from level 20 with a full gauge (8231E930, 82311968; added 2026-12-27). Null: nobody of theirs here.
        /// </summary>
        public Session SuvWho(Session s, uint gid)
        {
            if (gid == s.Gid) return s;
            lock (gate)
            {
                Session mag;
                var mate = storyMates.TryGetValue(s, out var mates) ? mates.FirstOrDefault(m => m.Gid == gid) : null;
                return mate ?? (magPartners.TryGetValue(s, out mag) && mag.Gid == gid ? mag : null);
            }
        }

        /// <summary>The shield and units of a partner, put on in the game that runs them (the short form, as their weapons), and in another player's game that shows them as a character (under: the id they have there).</summary>
        static void SendArmour(Session to, Session mate, uint under, bool remote)
        {
            foreach (var item in mate.Character.Items.Where(i => i.Equipped != 0 && (i.Type == BagFile.LineType || i.Type == BagFile.UnitType)))
            {
                var reply = ItemActionReply.Build(to.Lid, to.Gid, under, mate.Lid, (byte)mate.Character.Items.IndexOf(item), ActEquip, (byte)(item.Code >> 24), 0, (uint)item.Id, Units.Shown(mate.Character, item));
                if (remote) { reply = RemoteEquipReply(reply, (uint)item.Code); reply[UnitsOffAt] = 0; }
                to.Conn.Send(reply);
            }
        }

        /// <summary>
        /// A partner puts on a shield or a unit out of their own bag, or takes it off: their brain asks at the start (823166C0) and gets the answer a player gets. The others see a mag's.
        /// Which units a shield throws out does not come up: no kit has more than one unit. (added 2026-12-27)
        /// </summary>
        void PartnerArmourAsked(Session owner, Session mate, BagItem item, bool on)
        {
            List<Session> others = null;
            MagView view;
            lock (gate)
            {
                if (on) Wear(mate.Character, item); else item.Equipped = 0;
                if (magViews.TryGetValue(owner, out view) && view.View.Character == mate.Character) others = view.ShownTo.Where(o => o != owner && players.Contains(o)).ToList();
            }
            byte place = (byte)mate.Character.Items.IndexOf(item);
            Func<Session, uint, byte[]> answer = (to, under) => ItemActionReply.Build(to.Lid, to.Gid, under, mate.Lid, place, on ? ActEquip : ActUnequip, (byte)(item.Code >> 24), 0, (uint)item.Id, on ? Units.Shown(mate.Character, item) : new byte[BagFile.EquipBytes]);
            owner.Conn.Send(answer(owner, mate.Gid));
            if (others != null && on) foreach (var o in others) { var reply = RemoteEquipReply(answer(o, view.View.Gid), (uint)item.Code); reply[UnitsOffAt] = 0; o.Conn.Send(reply); }
            UnitsWatch(mate);
            Log.Info(owner.Character.Name + "'s partner " + mate.Character.Name + (on ? " puts on " : " takes off ") + item.Name);
        }

        /// <summary>The id a character has in a player's game: a mag's is her card's in every game but her owner's (ShowMag).</summary>
        uint SuvIdIn(Session to, Session who, Session owner) { return owner == null || to == owner ? who.Gid : MagCardGid(owner); }

        /// <summary>The game asks to call it (kind 1). owner: whose partner who is, or null.</summary>
        public void SuvAsked(Session who, Session owner = null)
        {
            if (Nanoblast.Is(who.Character)) { NanoAsked(who, owner); return; }      // a beast's nanoblast (LobbyNanoblast.cs, added 2026-12-27)
            var s = who; var game = owner ?? who;      // game: the one that asked and is told
            int number = Suv.NumberOf(s.Character);
            string why = null;
            List<Session> all = null;
            bool cleared = false;
            var mark = new object();
            lock (gate)
            {
                Fighter f;
                fighters.TryGetValue(s.Lid, out f);
                why = number == 0 ? "no SUV unit on a CAST" : map.Kind != ZoneFiles.MissionKind ? "not in a mission" : s.Character.Level < Suv.FirstLevel ? "below level " + Suv.FirstLevel : s.Character.Gauge < Suv.Full ? "the gauge holds " + s.Character.Gauge
                    : s.SuvOut != 0 ? "one is out" : f != null && f.Hp <= 0 ? "down" : null;
                if (why == null)
                {
                    s.Character.Gauge = 0;
                    if (owner != null) lock (owner.PartnerGauge) owner.PartnerGauge.Remove((int)s.Gid);
                    s.SuvOut = number;
                    s.SuvMark = mark;
                    cleared = f?.Ail != null && f.Ail.Take(uint.MaxValue) != 0;      // well before it comes (823D63D8)
                    all = owner == null ? players.ToList() : SuvAudience(owner, who);
                }
            }
            if (why != null)
            {
                game.Conn.Send(PlayerDownAnswer.Build(game.Gid, s.Gid, s.Lid, SuvRefused, 0));
                Log.Info(s.Character.Name + " asked for a SUV weapon: refused, " + why);
                return;
            }
            if (cleared) foreach (var o in all) { Fighter f = FighterFor(s.Lid); if (f != null) o.Conn.Send(StatusSet.Build(o.Lid, o.Gid, s.Lid, 0, 0, (uint)f.Hp)); }
            SuvTell(game, s);
            foreach (var o in all) o.Conn.Send(ActionOf(o, SuvIdIn(o, s, owner), s.Lid, SuvAction));
            Log.Info(s.Character.Name + " calls SUV weapon " + number);
            Melty.Pass("suv-called");
            System.Threading.Tasks.Task.Delay(SuvLimitMs).ContinueWith(_ => { try { SuvTooLong(s, mark, owner); } catch (Exception e) { Log.Warn("suv: " + e.Message); } });
        }

        /// <summary>The game wants it over (kind 6: a scene, or something it could not do).</summary>
        public void SuvCancelled(Session s, Session owner = null, bool byAction = false)
        {
            if (s.Beast != 0) { NanoOver(s, owner, byAction, "their game ends it"); return; }      // byAction: what the ask itself says (+0x38; 823D7E78)
            var game = owner ?? s;
            lock (gate) s.SuvOut = 0;
            game.Conn.Send(PlayerDownAnswer.Build(game.Gid, s.Gid, s.Lid, SuvOver, 0));
            Log.Info(s.Character.Name + "'s game ends the SUV weapon");
        }

        /// <summary>What a player does next ends it (823D6768).</summary>
        void SuvNextAction(Session s, byte kind)
        {
            if (s.SuvOut == 0 || kind >= FirstAttack && kind <= LastAttack || kind == SuvAction || kind == SuvStrikes) return;
            lock (gate) s.SuvOut = 0;
        }

        void SuvTooLong(Session s, object mark, Session owner)
        {
            var game = owner ?? s;
            lock (gate)
            {
                Fighter f;
                if (s.SuvOut == 0 || s.SuvMark != mark || !players.Contains(game)) return;
                s.SuvOut = 0;
                if (fighters.TryGetValue(s.Lid, out f) && f.Hp <= 0) return;
            }
            game.Conn.Send(PlayerDownAnswer.Build(game.Gid, s.Gid, s.Lid, SuvOver, 0));
            Log.Info(s.Character.Name + " did nothing since the SUV weapon: told that it is over");
        }

        /// <summary>Down: the gauge is empty (823D6E58).</summary>
        public void SuvFell(Session s, Session owner = null)
        {
            NanoOver(s, owner, false, "they fell");
            lock (gate) s.SuvOut = 0;
            if (owner != null) lock (owner.PartnerGauge) owner.PartnerGauge.Remove((int)s.Gid);
            if (s.Character.Gauge == 0) return;
            s.Character.Gauge = 0;
            SuvTell(owner ?? s, s);
        }

        /// <summary>A partner comes into a block: their gauge as it was in the last one.</summary>
        static void SuvComes(Session owner, Session mate) { int held; lock (owner.PartnerGauge) if ((Suv.Fills(mate.Character) || Nanoblast.Fills(mate.Character, true)) && owner.PartnerGauge.TryGetValue((int)mate.Gid, out held)) mate.Character.Gauge = held; }

        /// <summary>A hit's share for the gauges of who dealt and who took it (823A5EE0); whose numbers must go out again is put in told. Called with nothing held.</summary>
        void SuvGauge(Fighter a, Fighter t, int lost, HashSet<Session> told)
        {
            if (Suv.Rule == 0 && Nanoblast.Rule == 0 || lost <= 0 || map.Kind != ZoneFiles.MissionKind) return;
            lock (gate)
                foreach (var side in new[] { a, t })
                {
                    var s = side.Player;
                    if (s == null || s.SuvOut != 0 || s.Beast != 0 || !players.Contains(s) && SuvOwner(s) == null || side == t && t.Hp <= 0 || s.Character.Gauge >= Suv.Full || !Suv.Fills(s.Character) && !Nanoblast.Fills(s.Character, !players.Contains(s))) continue;
                    s.Character.Gauge = Math.Min(Suv.Full, s.Character.Gauge + Suv.Gain(side == a, lost, t.MaxHp));
                    if (!players.Contains(s)) lock (SuvOwner(s).PartnerGauge) SuvOwner(s).PartnerGauge[(int)s.Gid] = s.Character.Gauge;
                    told.Add(s);
                }
        }

        /// <summary>Whose partner or mag this is, while their owner's game is the one that reports such hits: the block's first player's (82171CC8). Null: no partner, or nobody would hear its SUV weapon strike. Called with the gate held.</summary>
        Session SuvOwner(Session mate)
        {
            var first = players.FirstOrDefault();
            Session mag;
            return first != null && (magPartners.TryGetValue(first, out mag) && mag == mate || storyMates.TryGetValue(first, out var mates) && mates.Contains(mate)) ? first : null;
        }

        /// <summary>The games a partner is seen in: the owner's, and for a mag those she is shown in. Called with the gate held.</summary>
        List<Session> SuvAudience(Session owner, Session mate)
        {
            var all = new List<Session> { owner };
            MagView view;
            if (magViews.TryGetValue(owner, out view) && view.View.Character == mate.Character) all.AddRange(view.ShownTo.Where(o => o != owner && players.Contains(o)));
            return all;
        }

        /// <summary>Someone's numbers with their gauge (0115): to the player, a partner's to the game that runs them.</summary>
        void SuvTell(Session game, Session s)
        {
            if (game == s) SendMoney(s);
            else game.Conn.Send(PlayerMoney.Build(game.Lid, game.Gid, s.Gid, s.Lid, NoId, R.Bytes(BagFile.CharBlock(s.Character), BagFile.ProgressAt, PlayerMoney.StatsSize)));
        }

        /// <summary>After a hit: the gauges it filled.</summary>
        void SuvTold(HashSet<Session> filled)
        {
            foreach (var s in filled)
            {
                Session game;
                lock (gate) game = players.Contains(s) ? s : SuvOwner(s);
                if (game != null) SuvTell(game, s);
            }
        }

        /// <summary>Another's action for a game, as Sega's server sends one it decided itself (82245710: on channel 3 the game does it at once).</summary>
        static byte[] ActionOf(Session to, uint who, uint whoLid, byte kind)
        {
            const byte Decided = 3;
            var p = W.New(Generated.PlayerAction.Size, Generated.PlayerAction.Category, Generated.PlayerAction.Sub, Decided);
            W.U16(p, 8, to.Lid);
            W.U32Be(p, 0x1C, 0x00011300);
            W.U32(p, 0x20, to.Gid);
            W.U32(p, ActionWhoAt, who);
            W.U32(p, ActionWhoAt + 4, whoLid);
            p[ActionWhoAt + 8] = kind;
            return p;
        }
    }
}
