using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Data;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Servers
{
    /// <summary>
    /// A change of a player's bag from the Player Account Manager while they are in the game (added 2026-12-29; the rules are in Data/InventoryDesk.cs). On the player's own turn, as every message of theirs. Their game hears
    /// what it knows: a thing arrives as one out of the mag (S2C 0106 action 0xB); a thing that goes is first taken out of the hand (0105 action 2, as after a type change), then off its palette places (0105 action 4 with no
    /// row, the game's own answer to moving it off, 822373A8), and then off the bag (010A kind 3, 8223A158, as for something fed or stored).
    /// </summary>
    public sealed partial class Lobby
    {
        internal sealed class LiveBag : ILivePlayer
        {
            readonly Session s;
            public LiveBag(Session s) { this.s = s; }

            public string Place => s.Lobby?.Map.Name ?? "a counter, or on the way to another place";
            public string Between => s.Lobby == null || s.Leaving || !s.BagHeld || s.Lobby.map.Kind == PlanetSelect.Kind ? "They are at a counter or on the way to another place, and their game takes nothing just now. Try again in a moment." : null;
            public string Busy(BagItem item) => s.Lobby?.WhyNotTaken(s, item);
            public bool InOwnRoom => s.RoomOwner == null && (s.Lobby != null ? s.Lobby.map.Kind == "room" : s.Going?.Kind == "room");
            public void Got(BagItem into, int count, byte rows) => s.Lobby?.ShowNew(s, into, count, rows);
            public void PutAway(BagItem item) => s.Lobby?.ShowAway(s, item);
            public void OffPalette(BagItem item) => s.Conn.Send(ItemActionReply.Build(s.Lid, s.Gid, s.Gid, s.Lid, SlotIn(s, item), ActPaletteRows, 0, 0, (uint)item.Id, new byte[BagFile.EquipBytes]));
            public void Lost(long id, int count) => TakeOffBag(s, (uint)id, count);
        }

        static byte SlotIn(Session s, BagItem item) => (byte)Math.Max(0, Math.Min(BagFile.MaxItems - 1, s.Character.Items.IndexOf(item)));

        const double FightSeconds = 2.5, GrindSeconds = 30;

        /// <summary>Why this can't be taken from the player at this moment (nothing is ever deleted before it is put away).</summary>
        string WhyNotTaken(Session s, BagItem item)
        {
            var now = DateTime.UtcNow;
            bool weapon = item.Type == BagFile.WeaponType, armour = item.Type == BagFile.LineType || item.Type == BagFile.UnitType;
            if (s.Shop != null && s.Shop.Place == map.Id) return "They have a shop's window open. Try again when they are done.";
            if ((now - s.GrindAskedAt).TotalSeconds < GrindSeconds) return "They are grinding a weapon. Try again in half a minute.";
            if (item.Equipped != 0 && (now - s.ActedAt).TotalSeconds < FightSeconds) return "They are fighting with it at this moment. Try again when they stand still.";
            if (item.Equipped != 0 && FighterFor(s.Lid) is Fighter f && f.Hp <= 0) return "They are down. Try again when they are on their feet.";
            if (weapon && item.Equipped != 0) lock (gate) if (vehicles.Any(v => v.Who.Contains(s.Lid))) return "They ride a vehicle with it in the hand. Try again when they get off.";
            if (item.Equipped != 0 && s.Beast != 0) return "They are changed (nanoblast) at this moment. Try again when that is over.";
            if (armour && item.Equipped != 0 && s.SuvOut != 0) return "They have an SUV weapon out. Try again when it is gone.";
            return null;
        }

        /// <summary>A thing that has just come into the bag. rows: the palette places it was put back on; none: the game keeps it off its palette (bag_palette.json no_palette_slot).</summary>
        void ShowNew(Session s, BagItem into, int count, byte rows)
        {
            var block = BagFile.StackMax((uint)into.Code) > 1 ? BagFile.ItemBlock((uint)into.Id, (uint)into.Code, count) : BagFile.HeldBlock(s.Character, into);
            s.Conn.Send(ItemPickReply.Build(s.Lid, s.Gid, s.Gid, s.Lid, rows == 0 ? MagActs.NoPaletteSlot : (byte)0, ActToBag, PickOne, rows, block, BagFile.FullDetail((uint)into.Code, into.Name, into.Element, into.ElementPercent)));
        }

        /// <summary>A worn thing out of the hand or off the body, for everyone here (as ItemUse answers it). The server's bag has it off already.</summary>
        void ShowAway(Session s, BagItem item)
        {
            UnitsWatch(s);
            byte slot = SlotIn(s, item);
            List<Session> all;
            lock (gate) all = players.ToList();
            foreach (var o in all) o.Conn.Send(ItemActionReply.Build(o.Lid, o.Gid, s.Gid, s.Lid, slot, ActUnequip, 0, 0, (uint)item.Id, new byte[BagFile.EquipBytes]));
        }
    }

    public sealed partial class GameProtocolServer
    {
        /// <summary>
        /// An account held for the inventory window (added 2026-12-29). While work runs nobody signs in or out with it. In the game: the session's own account on its player's turn, and which of the characters their game plays;
        /// else the saved one (Storage.Away).
        /// </summary>
        public void WithAccount(string xuid, Action<Account, bool, Func<Character, ILivePlayer>> work)
        {
            lock (SignInGate(xuid))
            {
                Session s;
                lock (sessions) s = sessions.Values.Where(x => x.InGame && x.Account != null && string.Equals(x.Xuid, xuid, StringComparison.OrdinalIgnoreCase)).OrderByDescending(x => x.Gid).FirstOrDefault();
                if (s != null)
                    lock (s)
                        if (!s.Ended)
                        {
                            work(s.Account, true, c => c != null && c == s.Character ? new Lobby.LiveBag(s) : null);
                            return;
                        }
                storage.Away(xuid, a => work(a, false, c => null));
            }
        }
    }
}
