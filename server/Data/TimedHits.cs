using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// AOTI's timed hits (added 2026-12-29; sheets/timed_hits.json): the player's game marks a hit of a blow that was pressed at the right moment, and that hit is a sure
    /// critical. The mark is only believed when the time since their blow before allows it. One of these for each player; asked and told only from that player's own messages.
    /// </summary>
    public sealed class TimedHits
    {
        public const uint Mark = 0x200000;      // in the first word of what the game says of a blow (AOTI 0053BE84)
        const int Art = 3, FirstRow = 20, FirstArtRow = 23, UpArt = 6, UpArtRow = 39, StepMask = 0xF;      // an art's kind has three rows, kind 6 (Rising Strike and its like) from 39 on

        double lastAt = double.NegativeInfinity, blockedAt = double.NegativeInfinity;
        int lastWeapon, lastRow, row;
        char lastSex;
        bool possible, counted;

        /// <summary>The player starts a blow (0102 of kind 2 or 3) at this second with this type of weapon; art: the kind of the art on it, -1 without one.</summary>
        public void Blow(double now, int weapon, bool woman, int kind, int step, int art)
        {
            if (!counted) row = 0;      // the blow before was not a timed one
            bool fits = Fits(now - lastAt) || now - blockedAt > TimedHitRows.BlockFrom / TimedHitRows.Fps - TimedHitRows.Room && now - blockedAt <= TimedHitRows.BlockTo / TimedHitRows.Fps + TimedHitRows.Room;
            possible = fits && row < TimedHitRows.MostInARow;
            counted = false;
            blockedAt = double.NegativeInfinity;      // one blow out of a block
            lastAt = now; lastWeapon = weapon; lastSex = woman ? 'w' : 'm'; lastRow = kind != Art ? FirstRow + Math.Max(0, (step & StepMask) - 1) : art < 0 ? -1 : (art == UpArt ? UpArtRow : FirstArtRow + 3 * art) + (step >> 4) - 2;
        }

        /// <summary>A creature's blow was warded off by them.</summary>
        public void Blocked(double now) { blockedAt = now; }

        /// <summary>Whether a hit their game calls timed is one. Every hit of the same blow gets the same answer.</summary>
        public bool Believe(uint word)
        {
            if (!TimedHitRows.On || (word & Mark) == 0 || !possible) return false;
            if (!counted) { counted = true; row++; }
            return true;
        }

        bool Fits(double since)
        {
            return TimedHitRows.All.Any(r => r.Weapon == lastWeapon && r.Row == lastRow && (r.Sex == lastSex || r.Sex == 'c') && since > (r.Mark - TimedHitRows.Before) / TimedHitRows.Fps - TimedHitRows.Room && since <= (r.Mark + TimedHitRows.After) / TimedHitRows.Fps + TimedHitRows.Room);
        }
    }
}
