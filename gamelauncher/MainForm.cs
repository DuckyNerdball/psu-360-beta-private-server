using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.NetworkInformation;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using System.Windows.Forms;

namespace GameLauncher
{
    /// <summary>The launcher window: start the server alone, the game with a server on this PC, or the game joining a server. No countdown.</summary>
    public sealed class MainForm : Form
    {
        public static readonly Color Back = Aero.Back, Panel = Aero.Metal, Text1 = Aero.Text1, Text2 = Aero.Text2;      // the Aero look since 2026-12-31 (Aero.cs)

        readonly Store store = Store.Load();
        readonly Button serverBtn, playBtn, joinBtn, stopBtn, gear, updateBtn;
        readonly TextBox address = new TextBox();
        readonly Label status = new Label();
        readonly TextBox log = new TextBox();
        readonly CheckBox simBox = new AeroCheck();
        readonly NumericUpDown simCount = new NumericUpDown();
        readonly SimPlayers sims;
        readonly System.Windows.Forms.Timer tail = new System.Windows.Forms.Timer { Interval = 1000 };
        Process server, game;
        bool ownServer;
        LocalUpdateCheck updateCheck;
        System.Threading.Timer copyTimer;       // the signed copies of this PC's characters, every CopyEverySeconds while the game runs (save_rules.json)
        string copyServer;
        PatchPanel patchPanel;                  // the host's files on their way (added 2026-12-26)
        HostContent.Progress patching;          // while they are
        SpeedMeter speedMeter;                  // the run speed box over the game window (speed_meter.json)
        PaletteWatch paletteWatch;              // the palette recorder: this game's palette, read from its memory, to the server's log (palette_watch.json)
        long logAt = -1;

        public MainForm()
        {
            Ports.Load();
            Text = "PSU Game Launcher";
            ClientSize = new Size(680, 520);
            FormBorderStyle = FormBorderStyle.FixedSingle;
            MaximizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            BackColor = Back;
            ForeColor = Text1;
            Font = new Font("Segoe UI", 10f);
            try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }

            Aero.DarkFrame(this);
            var header = new AeroHeader { Bounds = new Rectangle(0, 0, 680, 64) };
            var host = new AeroGroup("Host and play", new Rectangle(8, 70, 432, 126));
            var fakes = new AeroGroup("Simulation", new Rectangle(444, 70, 230, 126));
            var guest = new AeroGroup("Join a server", new Rectangle(8, 200, 666, 86));
            var strip = new AeroStrip { Bounds = new Rectangle(0, 291, 680, 42) };
            gear = Flat("⚙", new Rectangle(628, 15, 40, 34));
            gear.Font = new Font("Segoe UI Symbol", 16f);
            new ToolTip().SetToolTip(gear, "Settings");
            // Update game files (sheets/launcher_update.json, creator 2026-11-27: 'an option to update game files ... and allows them to download the files')
            updateBtn = Flat("Update game files", new Rectangle(474, 15, 148, 34));
            updateBtn.Font = new Font("Segoe UI", 9.5f, FontStyle.Bold);
            updateBtn.Visible = PsuServer.Generated.Systems.LuEnabled;
            new ToolTip().SetToolTip(updateBtn, "Downloads the newest game files from the update server");
            Updater.CleanOld();

            serverBtn = Flat("Start server", new Rectangle(12, 10, 200, 56), Tone.Plain, "server");
            playBtn = Flat("Play", new Rectangle(220, 10, 200, 56), Tone.Main, "play");
            var serverHint = Hint("Hosts for you and friends, no game window", 12, 70, 200);
            var playHint = Hint("Hosts a server on this PC and starts the game", 220, 70, 200);

            // Simulate players (creator 2026-11-16): a box left empty by default, the number beside it; they join this PC's server 3 minutes after it starts
            simBox.Text = "Simulate players"; simBox.AutoSize = true; simBox.Location = new Point(12, 10); simBox.ForeColor = Text1;
            simBox.Checked = store.SimulatePlayers;
            simCount.SetBounds(14, 38, 64, 26);
            simCount.Minimum = 1; simCount.Maximum = Generated.SimPlan.MostPlayers; simCount.Increment = 1;
            simCount.Value = Math.Max(1, Math.Min(Generated.SimPlan.MostPlayers, store.SimulateCount));
            simCount.BackColor = Aero.Input; simCount.ForeColor = Text1;
            var simLabel = new Label { Text = "fake players", ForeColor = Text2, AutoSize = true, Location = new Point(84, 41), BackColor = Color.Transparent };
            var simHint = Hint("Xbox-style fake players join " + Generated.SimPlan.StartDelaySeconds / 60 + " min after the server starts", 12, 70, 208);
            simBox.CheckedChanged += (o, e) => { store.SimulatePlayers = simBox.Checked; store.Save(); };
            simCount.ValueChanged += (o, e) => { store.SimulateCount = (int)simCount.Value; store.Save(); };
            sims = new SimPlayers(line => { try { BeginInvoke((Action)(() => Say(line))); } catch { } });

            var joinLabel = new Label { Text = "The host's IP address or name:", AutoSize = true, Location = new Point(10, 6), BackColor = Color.Transparent };
            address.SetBounds(14, 30, 420, 30);
            address.BackColor = Aero.Input; address.ForeColor = Text1; address.BorderStyle = BorderStyle.FixedSingle;
            address.Font = new Font("Segoe UI", 12f);
            address.Text = store.LastServer;
            joinBtn = Flat("Join", new Rectangle(446, 27, 104, 34), Tone.Main, "join");
            stopBtn = Flat("Stop", new Rectangle(556, 27, 98, 34), Tone.Stop, "stop");
            stopBtn.Enabled = false;

            status.SetBounds(14, 1, 654, 40);
            status.BackColor = Color.Transparent; status.TextAlign = ContentAlignment.MiddleLeft;
            status.Font = new Font("Segoe UI", 10.5f, FontStyle.Bold);
            status.Text = "Ready.";
            log.SetBounds(14, 340, 658, 172);
            log.Multiline = true; log.ReadOnly = true; log.ScrollBars = ScrollBars.Vertical;
            log.BackColor = Aero.Input; log.ForeColor = Text2; log.BorderStyle = BorderStyle.None;
            log.Font = new Font("Consolas", 8.5f);
            Aero.DarkScroll(log);
            header.Controls.AddRange(new Control[] { gear, updateBtn });
            host.Controls.AddRange(new Control[] { serverBtn, playBtn, serverHint, playHint });
            fakes.Controls.AddRange(new Control[] { simBox, simCount, simLabel, simHint });
            guest.Controls.AddRange(new Control[] { joinLabel, address, joinBtn, stopBtn });
            strip.Controls.Add(status);
            Controls.AddRange(new Control[] { header, host, fakes, guest, strip, log });
            patchPanel = new PatchPanel(Flat) { Bounds = new Rectangle(8, 70, 666, 216) };
            Controls.Add(patchPanel);

            serverBtn.Click += (o, e) => StartServerOnly();
            playBtn.Click += (o, e) => Play();
            joinBtn.Click += (o, e) => Join();
            address.KeyDown += (o, e) => { if (e.KeyCode == Keys.Enter) { e.SuppressKeyPress = true; Join(); } };
            stopBtn.Click += (o, e) => StopAll();
            gear.Click += (o, e) => { using (var f = new SettingsForm(store)) f.ShowDialog(this); };
            updateBtn.Click += (o, e) => UpdateGameFiles();
            tail.Tick += (o, e) => TailServerLog();
            FormClosing += OnClosingAsked;
        }

        /// <summary>The Update game files button: downloads what the update server's signed list has newer, then restarts the launcher if it was one of them.</summary>
        void UpdateGameFiles()
        {
            if (game != null && !game.HasExited) { status.Text = "Close the game first, then update."; return; }
            Busy(true);
            stopBtn.Enabled = false;
            updateBtn.Enabled = false;
            status.Text = "Checking for updates…";
            new System.Threading.Thread(() =>
            {
                var r = Updater.Run(line => { try { BeginInvoke((Action)(() => Say(line))); } catch { } });
                BeginInvoke((Action)(() =>
                {
                    status.Text = r.Note;
                    Say(r.Note);
                    updateBtn.Enabled = true;
                    Busy(false);
                    if (r.LauncherChanged)
                    {
                        MessageBox.Show(this, "The Game Launcher was updated. It will open again now.", "PSU Game Launcher");
                        System.Diagnostics.Process.Start(Application.ExecutablePath);
                        Close();
                    }
                }));
            }) { IsBackground = true }.Start();
        }

        static Button Flat(string text, Rectangle r, Tone tone = Tone.Plain, string icon = null)
        {
            var b = new Button { Text = text, Bounds = r, Cursor = Cursors.Hand };
            Aero.Skin(b, tone, icon);
            b.Font = new Font("Segoe UI", 11f, FontStyle.Bold);
            return b;
        }

        static Label Hint(string text, int x, int y, int w) => new Label { Text = text, ForeColor = Text2, Font = new Font("Segoe UI", 8.5f), Bounds = new Rectangle(x, y, w, 34), BackColor = Color.Transparent };

        void Say(string line)
        {
            if (log.TextLength > 60000) log.Text = log.Text.Substring(30000);
            log.AppendText(line + Environment.NewLine);
        }

        void Busy(bool running)
        {
            serverBtn.Enabled = playBtn.Enabled = joinBtn.Enabled = !running;
            simBox.Enabled = simCount.Enabled = !running;
            address.ReadOnly = running;
            stopBtn.Enabled = running;
        }

        /// <summary>The settings go into the files before the emulator reads them.</summary>
        void ApplySettings()
        {
            foreach (var n in Apply.All(store, Runner.EmulatorRunning())) Say(n);
        }

        bool ServerAlreadyHere() => Runner.PortAnswers(Ports.Api);

        void StartServerOnly()
        {
            if (ServerAlreadyHere()) { status.Text = "A server is already running on this PC."; return; }
            try
            {
                Busy(true);
                status.Text = "Starting the server…";
                StartOwnServer();
                WhenServerIsUp(server, () => status.Text = "Server running. Friends join with: " + LocalAddresses());
            }
            catch (Exception e) { status.Text = "Could not start the server: " + e.Message; Busy(false); }
        }

        /// <summary>Waits as long as the server is at work and does ready once it answers. mine: the server this launcher started, null for one that was here. It waited 30 seconds before, and
        /// closed a server that needed 43 (2026-12-31): now only one that has gone, or is not up after save_rules.json server-start-wait, is given up.</summary>
        void WhenServerIsUp(Process mine, Action ready)
        {
            void Here(Action act) { try { BeginInvoke((Action)(() => { if (mine == null || (ownServer && server == mine)) act(); })); } catch { } }      // Stop was pressed or the server went: said already
            new Thread(() =>
            {
                var began = Stopwatch.StartNew();
                while (!ServerAlreadyHere())
                {
                    try { if (mine != null && (server != mine || mine.HasExited)) return; } catch { return; }
                    int s = (int)began.Elapsed.TotalSeconds;
                    if (s >= PsuServer.Generated.Systems.ServerStartSeconds)
                    {
                        Here(() => { StopAll(); status.Text = "The server was not ready after " + s / 60 + " minutes. See the log below."; });
                        return;
                    }
                    if (s >= 3) Here(() => status.Text = "Starting the server… " + s + " seconds" + (s >= 30 ? ". It is still loading, please wait." : ""));
                    Thread.Sleep(500);
                }
                Here(ready);
            }) { IsBackground = true, Name = "server start" }.Start();
        }

        void StartOwnServer()
        {
            try { var back = HostContent.Restore(Paths.GameDir); if (back != null) Say(back); } catch (Exception e) { Say("Could not put your own content back: " + e.Message); }
            server = Runner.StartServer();
            ownServer = true;
            server.EnableRaisingEvents = true;
            server.Exited += (o, e) => BeginInvoke((Action)(() =>
            {
                if (!ownServer) return;
                Say("The server stopped (exit code " + SafeExit(server) + ").");
                ownServer = false;
                sims.Stop();
                if (game == null || game.HasExited) { Busy(false); status.Text = "Server stopped."; }
            }));
            logAt = -1;
            tail.Start();
            Say("Server started from " + Paths.ServerExe);
            StartSims();
        }

        /// <summary>With the box ticked, the fake players connect to this PC's server once its start delay is up.</summary>
        void StartSims()
        {
            if (!simBox.Checked || sims.Running) return;
            sims.Start((int)simCount.Value, "127.0.0.1", PsuServer.Generated.Systems.LoginPort, PsuServer.Generated.Systems.GamePort);
        }

        static string SafeExit(Process p) { try { return p.ExitCode.ToString(); } catch { return "?"; } }

        void Play()
        {
            Busy(true);
            status.Text = "Starting the server…";
            bool already = ServerAlreadyHere();
            try { if (!already) StartOwnServer(); else { Say("Using the server already running on this PC."); StartSims(); } }
            catch (Exception e) { status.Text = "Could not start the server: " + e.Message; Busy(false); return; }
            WhenServerIsUp(already ? null : server, () => LaunchGame("127.0.0.1", "Playing on this PC. Friends join with: " + LocalAddresses()));
        }

        void Join()
        {
            string typed = address.Text.Trim();
            if (typed.Length == 0) { status.Text = "Type the server's IP address first."; address.Focus(); return; }
            string ip;
            try { ip = Runner.Resolve(typed); }
            catch (Exception e) { status.Text = "Could not find " + typed + ": " + e.Message; return; }
            store.LastServer = typed;
            store.Save();
            Busy(true);
            updateCheck = new LocalUpdateCheck();
            if (!updateCheck.Start(Ports.Patch)) { updateCheck = null; Say("The update check is already answered on this PC."); }
            TakePatch(typed, ip);
        }

        /// <summary>The host's patch and content (content_share.json) before the game starts, shown in the patch window; the game starts only when they are complete, or when the
        /// player says so (2026-12-26: it started without the missing files, or after Stop had been pressed).</summary>
        void TakePatch(string typed, string ip)
        {
            status.Text = "Getting the host's game patch…";
            var p = patching = new HostContent.Progress();
            patchPanel.Begin(p, () => { p.Cancel = true; });
            void Stop(string why) { patchPanel.End(); patching = null; StopAll(); status.Text = why; }
            void Go(string line) { patchPanel.End(); patching = null; if (line != null) Say(line); LaunchGame(ip, "Joining " + typed + " (" + ip + ")"); }
            new Thread(() =>
            {
                void Log(string line) { try { BeginInvoke((Action)(() => Say(line))); } catch { } }
                string fixes = TakeHostPatch(ip);
                Log(fixes);
                HostContent.Result r;
                try { r = HostContent.Take(ip, Paths.GameDir, Log, p); }
                catch (Exception e) { r = new HostContent.Result { Note = "Host content: " + e.Message }; r.Missing.Add("the host's files"); }
                if (!r.Unreachable && fixes.StartsWith(NoHostPatch)) r.Missing.Add("the game's fixes");      // the host is there, but its patch file didn't come
                Log(r.Note);
                try
                {
                    BeginInvoke((Action)(() =>
                    {
                        if (p.Cancel || r.Cancelled) { Stop("Stopped. Join again to go on with the patch where it left off."); return; }
                        if (r.Unreachable)
                            patchPanel.Ask("The host doesn't answer", "Nobody answered at " + typed + ". Is the host's server running, and is the address right? Without the host's patch the game could crash.",
                                () => TakePatch(typed, ip), () => Go("Started without an answer from the host."), () => Stop("Ready."));
                        else if (r.Missing.Count > 0)
                            patchPanel.Ask("The game patch isn't complete", r.Missing.Count + (r.Missing.Count == 1 ? " file is" : " files are") + " still missing. The game could crash without " + (r.Missing.Count == 1 ? "it" : "them") + ". Try again: what has arrived already is kept.",
                                () => TakePatch(typed, ip), () => Go("Started with " + r.Missing.Count + " file(s) of the patch missing."), () => Stop("Ready."));
                        else Go(null);
                    }));
                }
                catch (InvalidOperationException) { }      // the launcher was closed
            }) { IsBackground = true }.Start();
        }

        const string NoHostPatch = "Could not get the host's game patch";

        /// <summary>
        /// Before joining, the host's game patch file (its server's psu/game-patch) replaces this PC's, so every player's game has the same
        /// patches as the host's (added 2026-11-15: other players got the grinder's wrong manufacturer error, a patch their copy didn't have yet).
        /// </summary>
        static string TakeHostPatch(string server)
        {
            try
            {
                var req = (System.Net.HttpWebRequest)System.Net.WebRequest.Create("http://" + server + ":" + Ports.Api + "/psu/game-patch");
                req.Timeout = 15000; req.ReadWriteTimeout = 15000;      // 4 seconds were too few for a host far away (2026-12-26)
                string body;
                using (var r = req.GetResponse()) using (var sr = new StreamReader(r.GetResponseStream())) body = sr.ReadToEnd();
                var d = new System.Web.Script.Serialization.JavaScriptSerializer().Deserialize<Dictionary<string, object>>(body);
                if (d == null || !d.TryGetValue("toml64", out var v) || !(v is string b64) || b64.Length == 0) return "The host's server is older and has no game patch to share; using this PC's.";
                var toml = Convert.FromBase64String(b64);
                if (!System.Text.Encoding.UTF8.GetString(toml).Contains("[[patch")) return "The host's game patch looked wrong; using this PC's.";
                string file = Path.Combine(Paths.GameDir, "patches", "534507E9 - PSU Private Server.patch.toml");
                if (File.Exists(file) && File.ReadAllBytes(file).SequenceEqual(toml)) return "Game patch: the same as the host's.";
                Directory.CreateDirectory(Path.GetDirectoryName(file));
                File.WriteAllBytes(file, toml);
                return "Game patch: took the host's.";
            }
            catch (Exception e) { return NoHostPatch + " (" + e.Message + "); using this PC's."; }
        }

        void LaunchGame(string server, string what)
        {
            try
            {
                ApplySettings();
                Say(SaveCopies.Give(server));
                game = Runner.StartGame(server);
                copyServer = server;
                int every = PsuServer.Generated.Systems.CopyEverySeconds * 1000;
                copyTimer = new System.Threading.Timer(_ => SaveCopies.Take(server), null, every, every);
                paletteWatch = PaletteWatch.Start(game, server);
                speedMeter = SpeedMeter.Start(game);
                game.EnableRaisingEvents = true;
                game.Exited += (o, e) => BeginInvoke((Action)GameClosed);
                status.Text = what;
                Say("Game started (server " + server + ").");
            }
            catch (Exception e)
            {
                status.Text = "Could not start the game: " + e.Message;
                StopAll();
            }
        }

        void GameClosed()
        {
            Say("The game closed.");
            game = null;
            StopCopies(true);
            updateCheck?.Stop();
            updateCheck = null;
            // Play started a server just for this game: it goes with it. A server started with "Start server" stays.
            StopAll();
            status.Text = "Ready.";
        }

        /// <summary>Stops fetching copies; when the game just closed, keeps the server's newest ones once more.</summary>
        void StopCopies(bool lastOnce)
        {
            copyTimer?.Dispose();
            copyTimer = null;
            paletteWatch?.Stop();
            paletteWatch = null;
            speedMeter?.Stop();
            speedMeter = null;
            if (lastOnce && copyServer != null)
            {
                int kept = SaveCopies.Take(copyServer);
                if (kept > 0) Say("Save copies: kept the newest of " + kept + " character list(s) on this PC.");
            }
            copyServer = null;
        }

        void StopAll()
        {
            if (patching != null) patching.Cancel = true;
            StopCopies(false);
            sims.Stop();
            if (game != null && !game.HasExited) { try { game.Kill(); } catch { } }
            game = null;
            updateCheck?.Stop();
            updateCheck = null;
            if (ownServer && server != null && !server.HasExited)
            {
                ownServer = false;
                // asked first, so it writes every save before it goes (save_rules.json stop-wait); closed only if it doesn't in time
                bool clean = SaveCopies.AskStop() && server.WaitForExit(PsuServer.Generated.Systems.StopWaitSeconds * 1000);
                if (!clean) { try { server.Kill(); } catch { } }
                Say(clean ? "Server stopped (every save written)." : "Server stopped.");
            }
            ownServer = false;
            server = null;
            tail.Stop();
            Busy(false);
            status.Text = "Ready.";
        }

        void OnClosingAsked(object sender, FormClosingEventArgs e)
        {
            if (patching != null && patchPanel.Visible && !patching.Cancel && MessageBox.Show(this, "The game patch is still downloading. Close the launcher and stop it? What has arrived is kept.", "PSU Game Launcher",
                    MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) { e.Cancel = true; return; }
            bool running = (game != null && !game.HasExited) || (ownServer && server != null && !server.HasExited);
            if (running && MessageBox.Show(this, "Closing the launcher also closes the game and server it started. Close it?", "PSU Game Launcher",
                    MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) { e.Cancel = true; return; }
            StopAll();
        }

        /// <summary>The server's own log, shown as it grows.</summary>
        void TailServerLog()
        {
            string path = Path.Combine(Paths.DataDir, "server.log");
            try
            {
                if (!File.Exists(path)) return;
                using (var fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                {
                    if (logAt < 0 || logAt > fs.Length) logAt = Math.Max(0, fs.Length - 4000);
                    if (fs.Length == logAt) return;
                    fs.Seek(logAt, SeekOrigin.Begin);
                    var bytes = new byte[fs.Length - logAt];
                    int n = fs.Read(bytes, 0, bytes.Length);
                    logAt += n;
                    foreach (var line in Encoding.UTF8.GetString(bytes, 0, n).Split('\n'))
                        if (line.Trim().Length > 0) Say(line.TrimEnd('\r'));
                }
            }
            catch { }
        }

        static string LocalAddresses()
        {
            try
            {
                var ips = NetworkInterface.GetAllNetworkInterfaces()
                    .Where(n => n.OperationalStatus == OperationalStatus.Up && n.NetworkInterfaceType != NetworkInterfaceType.Loopback)
                    .SelectMany(n => n.GetIPProperties().UnicastAddresses)
                    .Where(a => a.Address.AddressFamily == AddressFamily.InterNetwork && !a.Address.ToString().StartsWith("169.254"))
                    .Select(a => a.Address.ToString()).Distinct().ToList();
                return ips.Count > 0 ? string.Join(" or ", ips) : "this PC's IP address";
            }
            catch { return "this PC's IP address"; }
        }
    }
}
