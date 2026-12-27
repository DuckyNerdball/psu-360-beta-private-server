using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using PsuServer.Data;

namespace PsuServer.Servers
{
    /// <summary>
    /// Work on a thread nobody waits for (added 2026-12-27). An exception in a Timer's work ends the whole server, for everybody (a boss's clock had no net); one in a Task's work is never heard of, and what it
    /// was to send never comes. Here either is written to the log and that one piece of work is left out.
    /// </summary>
    static class Guarded
    {
        static readonly Dictionary<string, DateTime> told = new Dictionary<string, DateTime>();

        public static void Run(string what, Action work)
        {
            try { work(); }
            catch (Exception e) when (!(e is ThreadAbortException)) { Tell(what, e); }
        }

        /// <summary>The work after so many milliseconds.</summary>
        public static void After(int ms, string what, Action work) => Task.Delay(ms).ContinueWith(_ => Run(what, work));

        /// <summary>With where it happened; the same thing at most every ten seconds, a clock may meet it at every beat.</summary>
        public static void Tell(string what, Exception e)
        {
            lock (told)
            {
                string key = what + e.GetType().Name + e.Message;
                if (told.TryGetValue(key, out var at) && (DateTime.UtcNow - at).TotalSeconds < 10) return;
                if (told.Count > 200) told.Clear();
                told[key] = DateTime.UtcNow;
            }
            Log.Warn(what + ": " + e.ToString().Replace("\r\n", " | "));
        }
    }

    /// <summary>What a player owns and where they are, to see after a failed message whether any of it had changed. The lists are SharedList's arrays: a change is another array.</summary>
    struct Standing
    {
        Lobby lobby; Party party; object mission, counter, items, arts, stored; long meseta, kept; int things;

        public static Standing Of(Session s)
        {
            var c = s.Character;
            var n = new Standing { lobby = s.Lobby, party = s.Party, mission = s.Mission, counter = s.Counter };
            if (c == null) return n;
            n.items = c.Items.Now; n.arts = c.Arts.Now; n.stored = c.MagStored.Now; n.meseta = c.Meseta; n.kept = c.MagMeseta;
            foreach (var i in c.Items.Now) n.things = unchecked(n.things * 31 + i.Count * 7 + i.Equipped * 3 + i.Grind);
            return n;
        }

        public bool Same(Session s)
        {
            var n = Of(s);
            return !s.Ended && n.lobby == lobby && n.party == party && n.mission == mission && n.counter == counter && n.items == items && n.arts == arts && n.stored == stored && n.meseta == meseta && n.kept == kept && n.things == things;
        }
    }
}
