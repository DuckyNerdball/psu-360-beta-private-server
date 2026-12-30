using System;
using PsuServer.Data;
using PsuServer.Servers;

namespace PsuServer
{
    /// <summary>Starts and stops every server part on this PC (systems.json rows).</summary>
    public sealed class ServerHost
    {
        public readonly Settings Settings;
        public readonly Storage Storage;
        XeniaApiServer api;
        PatchServer patch;
        GameProtocolServer login, game;

        public ServerHost(Settings s)
        {
            Settings = s;
            Storage = new Storage(s);
            InfinityDiscs.Start();      // after the missions are in (added 2026-12-25)
            RareMissions.Setup(s.RarePercent);      // added 2026-12-29
            PlanetSelect.Setup(s.PlanetSelect);      // the spaceport gates, after the Lobby editor's changes (added 2026-12-27)
        }

        public void Start()
        {
            System.Threading.ThreadPool.GetMinThreads(out int workers, out int io);     // the outgoing queues and timers (sheets/net_rules.json pool-threads)
            System.Threading.ThreadPool.SetMinThreads(Math.Max(workers, Generated.Systems.PoolThreads), io);
            api = new XeniaApiServer(Settings.ApiPort);
            patch = new PatchServer(Settings.PatchPort);
            login = new GameProtocolServer(true, Settings, Storage);
            game = new GameProtocolServer(false, Settings, Storage);
            api.InLobby = ip => game.HasPlayerFrom(ip);
            api.SaveCopies = Storage.CopiesFor;
            game.GamertagFrom = api.GamertagFrom;
            login.GamertagFrom = api.GamertagFrom;
            login.ReachedAt = api.ReachedAt;
            api.DeleteAccount = (xuid, slot) => game.Playing(xuid) || login.Playing(xuid) ? "playing" : Storage.Remove(xuid, slot);
            var desk = new InventoryDesk(Storage, System.IO.Path.Combine(System.IO.Directory.Exists(Settings.GameDir ?? "") ? Settings.GameDir : Settings.DataDir, "dev"), game.WithAccount);      // the inventory window (added 2026-12-29)
            api.Inventory = (ask, at, proof) => Storage.Proven(ask + "\n" + at, proof) && Storage.InTime(at) ? desk.Ask(ask) : null;
            api.TakeCopies = Storage.TakeCopies;
            api.BagCheck = game.BagCheck;
            api.ContentList = () => Data.RareMissions.WithMaps(Data.ContentShare.List(Settings.GameDir));
            api.ContentFile = id => Data.ContentShare.File1(Settings.GameDir, id);
            api.PaletteNotes = (body, remote) => Data.PaletteNotes.Keep(Settings.DataDir, api.GamertagFrom(remote) ?? remote, body);
            api.StopAsked = () =>
            {
                new System.Threading.Thread(() =>
                {
                    System.Threading.Thread.Sleep(300);       // the answer reaches the launcher first
                    Log.Info("the Game Launcher asked the server to stop: writing every save first");
                    Stop();
                    Storage.Flush();
                    Environment.Exit(0);
                }) { IsBackground = true, Name = "stop" }.Start();
                return true;
            };
            AppDomain.CurrentDomain.ProcessExit += (o, e) => { try { Storage.Flush(); } catch { } };
            api.Start();
            patch.Start();
            login.Start();
            game.Start();
            Melty.Pass("server-up");
        }

        public void Stop()
        {
            try { api?.Stop(); } catch { }
            try { patch?.Stop(); } catch { }
            try { login?.Stop(); } catch { }
            try { game?.Stop(); } catch { }
            Log.Info("server stopped");
        }
    }
}
