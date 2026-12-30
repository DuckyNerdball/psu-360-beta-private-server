using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Data;

namespace PsuServer.Servers
{
    /// <summary>A mission's clock (sheets/mission_times.json, added 2026-12-27): each block remembers its first arrival, its first blow, the fall of its last creature and when a story script started the time.</summary>
    public sealed partial class Lobby
    {
        DateTime firstIn, firstLoad, firstBlow, lastFall, clockFlagAt;      // all under gate

        /// <summary>A player's game has loaded this block and stands in it.</summary>
        public void HasArrived() { lock (gate) if (firstLoad == default(DateTime)) firstLoad = DateTime.UtcNow; }
        public void HasArrived(Session s) { HasArrived(); RaceArrives(s); }      // and to a race's start (added 2026-12-28)

        /// <summary>A blow between a player and a creature, either way round; fell: the creature is down.</summary>
        void ClockBlow(bool fell)
        {
            lock (gate)
            {
                if (firstBlow == default(DateTime)) firstBlow = DateTime.UtcNow;
                if (fell) lastFall = DateTime.UtcNow;
            }
        }

        /// <summary>A map flag has come on: the one a story block's script starts the time with counts, the first time after somebody arrived.</summary>
        void ClockFlag(int flag)
        {
            if (map.Kind != ZoneFiles.MissionKind) return;
            lock (gate)
            {
                if (clockFlagAt != default(DateTime) || firstLoad == default(DateTime)) return;
                var r = MissionTimes.Of(players.FirstOrDefault()?.Mission);
                if (r != null && r.Flag > 0 && r.Flag == flag && Number(this) == r.From) clockFlagAt = DateTime.UtcNow;
            }
        }

        /// <summary>A block's number in its mission, from 1.</summary>
        static int Number(Lobby b)
        {
            string home = MissionLayouts.Home(b.map).Id;
            return ZoneFiles.MapsOf(b.map.Quest).Where(m => m.Kind == ZoneFiles.MissionKind).ToList().FindIndex(m => m.Id == home) + 1;
        }

        /// <summary>When a mission's clock began and when it stopped: in the block Sega's conditions name, not with the way there or a scene after it (quest root +0x48, +0x4C).</summary>
        (DateTime from, DateTime to) Clock(MissionTimes.Row r, List<Lobby> blocks)
        {
            var now = DateTime.UtcNow;
            var at = blocks.GroupBy(Number).ToDictionary(g => g.Key, g => g.First());
            DateTime from = default(DateTime), to = now;
            if (at.TryGetValue(r.From, out var first)) lock (first.gate) from = first.clockFlagAt != default(DateTime) ? first.clockFlagAt : r.Fight && first.firstBlow != default(DateTime) ? first.firstBlow : first.firstLoad;
            if (from == default(DateTime)) from = blocks.Select(b => b.firstIn).Where(t => t != default(DateTime)).DefaultIfEmpty(Started).Min();
            if (at.TryGetValue(r.To, out var last) && last.AllEnemiesDown())
                to = at.Where(b => b.Key >= r.From && b.Key <= r.To).Max(b => b.Value.lastFall);
            else to = at.Where(b => b.Key > r.To && b.Value.firstLoad > from).Select(b => b.Value.firstLoad).DefaultIfEmpty(now).Min();
            return (from, to > from ? to : now);
        }

        /// <summary>The SEED flowers here whose cores are all pure.</summary>
        int Purified { get { lock (gate) return MissionSets.At(MissionLayouts.Home(map).Id)?.Objects.Count(o => o.Type == SeedFlower && FlagList(o.Params, 0x2C, 12) is var cores && cores.Count > 0 && cores.All(f => flags.Contains(f))) ?? 0; } }

        static string Clocked(double seconds) => ((int)seconds / 60) + ":" + ((int)seconds % 60).ToString("00");
    }
}
