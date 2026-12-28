using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading;
using PsuServer.Generated;

namespace PsuServer.Data
{
    /// <summary>
    /// The background saves by two threads (sheets/save_rules.json threads 2, or save_threads in server.ini; added 2026-12-27). One writes every waiting save to its json file at once and never asks MongoDB; the
    /// other takes each player's newest save to MongoDB. With one thread (Saves.cs WriteLoop, threads 1, as it always was) nothing reaches the disk while MongoDB is slow to answer.
    /// The rules: a save's file is written before MongoDB is asked, so no file is older than the database, except when the disk refuses it: then MongoDB still gets it, and the file is tried again. A file, and
    /// MongoDB's record, never go back to an older save. A shop's sale (SaveNow, WriteSale) stays one write of file and database, under writing. Only each player's newest save waits, however long MongoDB is away.
    /// </summary>
    public sealed partial class Storage
    {
        readonly bool two;
        readonly Dictionary<string, Snapshot> fileReal = new Dictionary<string, Snapshot>();      // guarded by saves: the newest save not on the disk yet
        readonly Dictionary<string, Snapshot> fileSim = new Dictionary<string, Snapshot>();
        readonly Dictionary<string, long> fileSeq = new Dictionary<string, long>();      // guarded by onFile: xuid -> the last snapshot its file holds; two saves of one number (a visit's) are told apart by it
        readonly AutoResetEvent fileWake = new AutoResetEvent(false);
        long lastSeq;      // guarded by saves
        Thread fileWriter;
        DateTime fileQuietUntil;
        const int SlowFileMs = 500;

        /// <summary>
        /// A player's save: a snapshot now, written in the background. Asked for on another player's thread (a kill's experience, a casino's spin, the leader taking them along), it is taken on their own turn (added
        /// 2026-12-27): between two of their messages, never while one has taken the price and not given the thing yet, a half that a server ended at that moment would have kept. Nobody waits for another player here,
        /// or two would stand still for each other: whoever is busy is saved a moment later, once, with everything until then.
        /// </summary>
        /// <param name="playing">false: somebody else's visit changed an owner who is away. Their save keeps its number, so a newer copy on their own PC still counts (added 2026-12-25).</param>
        public void Save(Account a, bool playing = true)
        {
            var turn = two ? a.Turn : null;
            if (turn == null || Monitor.IsEntered(turn)) { TakeSave(a, playing); return; }
            if (Monitor.TryEnter(turn))
                try { if (!turn.Over) { TakeSave(a, playing); return; } }
                finally { Monitor.Exit(turn); }
            if (playing && Interlocked.Exchange(ref a.SaveDue, 1) == 1) return;      // the one that waits takes this change too
            Servers.Guarded.After(1, "a save of " + a.Xuid, () =>
            {
                lock (turn)      // on a thread that holds nothing else
                {
                    if (playing) Interlocked.Exchange(ref a.SaveDue, 0);
                    if (!turn.Over) { TakeSave(a, playing); return; }
                    lock (RoomGate(a.Xuid))      // they have left; signed in again meanwhile, their new session has the account and this copy is an old one
                        if (!a.Closed && (LiveAccount(a.Xuid) is Account now ? now == a : true)) TakeSave(a, playing);
                }
            });
        }

        /// <summary>A snapshot the queue took. The caller holds saves.</summary>
        void QueueTwo(Snapshot s, bool sim)
        {
            s.Seq = ++lastSeq;
            (sim ? fileSim : fileReal)[s.Xuid] = s;
            StartTwo();
            if (!sim) fileWake.Set();      // the simulated players' files keep to every SaveWriteSeconds
        }

        /// <summary>The caller holds saves.</summary>
        void StartTwo()
        {
            if (writer != null) return;
            writer = new Thread(DatabaseLoop) { IsBackground = true, Name = "saves" };
            fileWriter = new Thread(FileLoop) { IsBackground = true, Name = "save files" };
            writer.Start();
            fileWriter.Start();
        }

        void FileLoop()
        {
            var nextSims = DateTime.UtcNow;
            while (true)
            {
                fileWake.WaitOne(Systems.SaveWriteSeconds * 1000);
                bool sims = DateTime.UtcNow >= nextSims;
                if (sims) nextSims = DateTime.UtcNow.AddSeconds(Systems.SaveWriteSeconds);
                try { FilesDue(sims); } catch (Exception e) { Log.Warn("save files: " + e.Message); }
            }
        }

        /// <summary>Every waiting save to its file. One the disk refuses stays waiting for the next pass.</summary>
        void FilesDue(bool sims)
        {
            var tried = new HashSet<Snapshot>();
            RealToFile(tried);
            if (!sims) return;
            List<string> ids;
            lock (saves) ids = fileSim.Keys.ToList();
            foreach (var id in ids) { RealToFile(tried); ToFile(id, fileSim, tried); }
        }

        /// <summary>Round after round, each real player with a waiting save once in a round, until none waits: taken in the queue's own order, a few busy players kept coming before one behind them, whose file stayed seconds old.</summary>
        void RealToFile(HashSet<Snapshot> tried)
        {
            while (true)
            {
                List<string> ids;
                lock (saves) ids = fileReal.Values.Where(x => !tried.Contains(x)).Select(x => x.Xuid).ToList();
                if (ids.Count == 0) return;
                foreach (var id in ids) ToFile(id, fileReal, tried);
            }
        }

        void ToFile(string xuid, Dictionary<string, Snapshot> due, HashSet<Snapshot> tried)
        {
            Snapshot s;
            lock (saves) if (!due.TryGetValue(xuid, out s)) return;
            tried.Add(s);
            bool ok;
            if (mongo != null) ok = FileHas(s);
            else lock (writing) ok = FileHas(s);      // without MongoDB a sale is made in the file, under writing (WriteSale)
            if (ok) lock (saves) if (due.TryGetValue(xuid, out var d) && d == s) due.Remove(xuid);
        }

        /// <summary>The save is in its json file, or a newer one is; written now if not. False: the disk refused it. Without MongoDB the caller holds writing.</summary>
        bool FileHas(Snapshot s)
        {
            lock (onFile) if (InFile(s)) return true;
            string body = NewestShops(s.Xuid, s.Body);
            lock (onFile)
            {
                if (InFile(s)) return true;
                var took = System.Diagnostics.Stopwatch.StartNew();
                string why = TryFile(PathFor(s.Xuid), body);
                if (took.ElapsedMilliseconds >= SlowFileMs) Log.Info("saves: the disk took " + (took.ElapsedMilliseconds / 1000.0).ToString("0.0") + " s for one file");      // information only: nothing is lost by it and the players play on; ended in that very moment, the server would forget what was done in it
                if (why != null)
                {
                    if (DateTime.UtcNow >= fileQuietUntil)
                    {
                        fileQuietUntil = DateTime.UtcNow.AddMinutes(1);
                        Log.Warn("saves: " + s.Xuid + "'s file couldn't be written (" + why + "); it is tried again" + (mongo != null ? ", MongoDB gets the save meanwhile" : "") + " (this message at most once a minute)");
                    }
                    return false;
                }
                onFile[s.Xuid] = s.Number;
                fileSeq[s.Xuid] = s.Seq;
                return true;
            }
        }

        /// <summary>The caller holds onFile.</summary>
        bool InFile(Snapshot s) => fileSeq.TryGetValue(s.Xuid, out var q) && q >= s.Seq || onFile.TryGetValue(s.Xuid, out var there) && there > s.Number;

        /// <summary>The file swapped in whole like WriteFile, but it says why when it can't be: null when written.</summary>
        static string TryFile(string p, string body)
        {
            for (int i = 1; ; i++)
                try
                {
                    File.WriteAllText(p + ".tmp", body);
                    if (File.Exists(p)) File.Replace(p + ".tmp", p, null); else File.Move(p + ".tmp", p);
                    return null;
                }
                catch (Exception e) when (e is IOException || e is UnauthorizedAccessException)
                {
                    if (i == 3) return e.Message;
                    Thread.Sleep(20);
                }
        }

        /// <summary>An account's json file, never in the moment it is swapped: written at once, the files change far more often than with one thread, and a reader that came in between met "used by another process".</summary>
        string ReadSave(string p)
        {
            if (!two) return File.ReadAllText(p);
            lock (onFile) return File.ReadAllText(p);
        }

        /// <summary>Whether an account has a file: in the moment one is swapped there is none under its name.</summary>
        bool SaveThere(string p)
        {
            if (!two) return File.Exists(p);
            lock (onFile) return File.Exists(p);
        }

        string[] SaveFiles()
        {
            if (!two) return Directory.GetFiles(dir, "*.json");
            lock (onFile) return Directory.GetFiles(dir, "*.json");
        }

        /// <summary>
        /// Whether the save a file holds is simply not in MongoDB yet, or came there after this login had asked it: with two threads a file is always some seconds ahead, and that is no save MongoDB missed. One it did
        /// miss (the server ended, or MongoDB was away as it ended) is neither waiting nor written by this run, and the login still warns of it.
        /// </summary>
        bool OnItsWay(string xuid, long number)
        {
            if (!two) return false;
            lock (saves) return dueReal.ContainsKey(xuid) || dueSim.ContainsKey(xuid) || written.TryGetValue(xuid, out var w) && w >= number;
        }

        void DatabaseLoop()
        {
            while (true)
            {
                wake.WaitOne(Systems.SaveWriteSeconds * 1000);
                try { DatabaseDue(); } catch (Exception e) { Log.Warn("saves: " + e.Message); }
                if (DateTime.UtcNow < nextCheck) continue;
                nextCheck = DateTime.UtcNow.AddMinutes(Systems.SaveCheckMinutes);
                try { Check(); } catch (Exception e) { Log.Warn("save check: " + e.Message); }
            }
        }

        /// <summary>
        /// One pass to MongoDB: the real players, the parties, then the simulated players, a real player's new save going ahead of them. writing is held for one save at a time, not for the pass: with a slow MongoDB
        /// and busy players a pass has no end, and a shop's sale or a deletion waited for it.
        /// </summary>
        void DatabaseDue()
        {
            var tried = new HashSet<Snapshot>();
            RealToDatabase(tried);
            List<string> parties, sims;
            lock (saves) { parties = partiesDue.Keys.ToList(); sims = dueSim.Keys.ToList(); }
            foreach (var id in parties) PartyToDatabase(id);
            foreach (var id in sims)
            {
                RealToDatabase(tried);
                ToDatabase(id, dueSim, tried);
            }
        }

        /// <summary>Each real player with a waiting save once.</summary>
        void RealToDatabase(HashSet<Snapshot> tried)
        {
            List<string> ids;
            lock (saves) ids = dueReal.Values.Where(x => !tried.Contains(x)).Select(x => x.Xuid).ToList();
            foreach (var id in ids) ToDatabase(id, dueReal, tried);
        }

        /// <summary>A player's newest waiting save to MongoDB, its file first. It waits on when MongoDB turned it down (without MongoDB: when the disk did).</summary>
        void ToDatabase(string xuid, Dictionary<string, Snapshot> due, HashSet<Snapshot> tried)
        {
            lock (writing)
            {
                Snapshot s; bool old;
                lock (saves)
                {
                    if (!due.TryGetValue(xuid, out s)) return;      // a shop's sale or a deletion was faster
                    old = written.TryGetValue(xuid, out var w) && w > s.Number;      // two threads saved one account and the older snapshot came second
                }
                tried.Add(s);
                if (!old)
                {
                    bool file = FileHas(s);
                    if (mongo == null) { if (!file) return; }
                    else
                        try { var doc = ToDocument(Serializer().Deserialize<Account>(s.Body)); lock (gate) mongo.Replace(xuid, doc); }
                        catch (Exception e) { NoteWriteFailed("MongoDB write failed, " + (file ? "the json file has it" : "and the disk refused it too, it stays in memory") + ": " + e.Message); return; }
                }
                lock (saves)
                {
                    if (due.TryGetValue(xuid, out var d) && d == s) due.Remove(xuid);
                    if (!old) written[xuid] = s.Number;
                }
            }
        }

        void PartyToDatabase(string id)
        {
            lock (writing)
            {
                Dictionary<string, object> doc;
                lock (saves) { if (!partiesDue.TryGetValue(id, out doc)) return; partiesDue.Remove(id); }
                bool ok = WritePartyNow(id, doc);
                lock (saves)
                {
                    if (!ok) { if (!partiesDue.ContainsKey(id)) partiesDue[id] = doc; }
                    else if (Equals(doc.TryGetValue("state", out var st) ? st : null, "active")) partiesWritten[id] = doc;
                    else partiesWritten.Remove(id);
                }
            }
        }

        /// <summary>An account about to be deleted from: no snapshot of it taken before now reaches its file any more.</summary>
        void ForgetFile(string xuid)
        {
            lock (saves)
            {
                fileReal.Remove(xuid); fileSim.Remove(xuid);
                lock (onFile) fileSeq[xuid] = lastSeq;
            }
        }

        /// <summary>The server stopping: every file first, then MongoDB, which may be slow and the launcher waits only StopWaitSeconds.</summary>
        void FlushTwo()
        {
            int players, parties, files;
            lock (saves) { players = dueReal.Count + dueSim.Count; parties = partiesDue.Count; files = fileReal.Count + fileSim.Count; }
            if (players + parties + files == 0) return;
            try { FilesDue(true); } catch (Exception e) { Log.Warn("save files: " + e.Message); }
            lock (saves) files = fileReal.Count + fileSim.Count;
            Log.Info("saves: every file written before stopping" + (files > 0 ? " except " + files + " the disk refused" : ""));
            try { DatabaseDue(); } catch (Exception e) { Log.Warn("saves: " + e.Message); }
            lock (saves) { players = dueReal.Count + dueSim.Count; parties = partiesDue.Count; }
            Log.Info("saves: MongoDB " + (mongo == null ? "is not used" : players + parties == 0 ? "has everything" : "turned down " + players + " save(s) and " + parties + " party(ies); the files have the saves"));
        }
    }
}
