using System.Linq;
using PsuServer.Data;
using PsuServer.Generated;

namespace PsuServer.Servers
{
    /// <summary>
    /// The spaceport gates (sheets/planet_select.json; added 2026-12-27). A gate is Sega's own door: the game walks the player in, fades out and asks for the PPT Spaceport (0807), where the
    /// planet select screen opens (PlanetSelect.Script). What is picked there comes as a second 0807; its entry is the number of the choice. Every player has the spaceport to themselves, so
    /// each member of a party picks for themselves. Nobody is remembered there: whoever leaves the game at the screen comes back in front of the gate.
    /// </summary>
    public sealed partial class GameProtocolServer
    {
        /// <summary>A gate, or a choice on its screen: the player goes there. False: this 0807 is about something else.</summary>
        bool PlanetTrip(Session s, uint quest, ushort zone, ushort mapId, int entry)
        {
            var c = s.Character;
            if (!PlanetSelect.On || s.Lobby == null || c == null) return false;
            var from = s.Lobby.Map; var port = PlanetSelect.Port;
            bool toPort = quest == port.Quest && zone == port.Zone && mapId == port.MapId;
            if (from.Kind != PlanetSelect.Kind)
            {
                var gate = toPort ? PlanetSelect.GateAt(from.Id, c.X, c.Z) : null;
                if (gate == null) return false;
                GoTo(s, port, null);
                s.Gate = gate;
                c.Spots.Remove(port.Id);
                c.Spots[gate.Place] = In(gate);
                s.Lobby = CopyOf(port, c, who: s);
                s.Lobby.Enter(s);
                c.Map = ""; c.LastFieldMap = gate.Place;      // a login never starts at the screen
                storage.Save(s.Account);
                Log.Info(s.Conn.Name + " at the planet select screen, through " + gate.Name);
                Melty.Pass("planet-select");
                return true;
            }
            if (toPort) return true;      // the same trip again (the game asks for each partner too, 823061F0)
            var back = s.Gate ?? PlanetSelect.Default;
            var stop = PlanetSelect.StopOf(entry);
            var to = Zones.Maps.FirstOrDefault(m => m.Id == stop?.To);
            if (to == null) { stop = null; to = PlanetSelect.MapOf(back.Place); }      // Go back, or nothing the screen offers: in front of the gate
            var arrive = stop == null ? back : PlanetSelect.ArrivalOf(stop, back);
            Log.Info(s.Conn.Name + " " + (stop == null ? "goes back from the planet select screen to " : "picked " + stop.Name + ": ") + to.Name);
            GoTo(s, to, arrive);
            s.Gate = null;
            c.Spots.Remove(port.Id);
            Melty.Pass(stop == null ? "planet-select-back" : "planet-picked");
            if (to.Kind == RoomKind) { s.Going = to; EnterLobby(s); return true; }      // their own room as it is now
            s.Lobby = CopyOf(to, c, who: s);
            s.Lobby.Enter(s);
            return true;
        }

        static Spot In(PlanetSelect.Gate gate) => new Spot { X = gate.BackX, Y = gate.BackY, Z = gate.BackZ, Dir = gate.BackDir };

        /// <summary>Out of the place they are in; they arrive in front of a gate, or where the place has its arrival point, not where they once stood in it.</summary>
        void GoTo(Session s, Zones.Map to, PlanetSelect.Gate arrive)
        {
            s.Lobby.Leave(s);
            s.Lobby = null;
            s.RoomOwner = null;
            TypeFor(s, to, false);
            if (arrive != null) s.Character.Spots[to.Id] = In(arrive); else s.Character.Spots.Remove(to.Id);
        }
    }
}
