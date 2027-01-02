using System.Linq;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// What the shop says to somebody who buys a whip and can't hold it (added 2026-12-30). None of the types a character starts with holds one, so a newcomer who buys a C whip would only
    /// find out in the bag; their descriptions fill all six lines of the game's window already. The type named is the first the type clerk gives this character at once; when there is none, nothing is said.
    /// </summary>
    public static class WhipHint
    {
        const int Whips = 0x0C;

        public static string[] For(Character c, uint code)
        {
            int job = BagFile.JobOf(c);
            if (code >> 24 != BagFile.WeaponType || (code >> 16 & 0xFF) != Whips || BagFile.CanWield(code, job)) return new string[0];
            var clerk = Counters.TalkNpcs.FirstOrDefault(n => n.Id == "type-clerk");
            var map = clerk == null ? null : Zones.Maps.FirstOrDefault(m => m.Id == clerk.Place);
            if (map == null) return new string[0];
            var to = NewClass.Offers(c, map.Id).FirstOrDefault(p => p.Job >= 0 && p.Job != job && BagFile.CanWield(code, p.Job) && BagFile.MissingNeeds(c, p).Count == 0);
            if (to == null) return new string[0];
            string me = job < BagFile.JobNames.Length ? BagFile.JobNames[job] : "type like yours";
            return new[]      // a chat line holds 80
            {
                (me[0] == 'A' ? "An " : "A ") + me + " can't hold a whip, but a " + to.Name + " can.",
                "The type clerk in " + map.Name + " makes you one for " + NewClass.Price(c, map.Id) + " Meseta."
            };
        }
    }
}
