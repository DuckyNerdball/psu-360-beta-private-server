using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Threading;

namespace PsuServer
{
    /// <summary>
    /// The server alone, for a Linux machine without a screen (Mono). psu-server.sh starts, watches and stops it. The server is the Windows one's code; only this start is its own.
    /// It writes its log to server.log and, with --console, to the terminal too. Added 2026-12-31.
    /// </summary>
    static class Program
    {
        static int Main(string[] args)
        {
            string version = typeof(Program).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion ?? "?";
            if (args.Contains("--version")) { Console.WriteLine(version); return 0; }
            var settings = Settings.Load(args);
            if (args.Contains("--console")) Log.Line += Console.WriteLine;
            Log.Open(Path.Combine(settings.DataDir, "server.log"));
            Log.Info("PSU Private Server " + version + " for Linux, data in " + settings.DataDir + ", game folder " + settings.GameDir);
            Melty.Init(settings.DataDir);
            var host = new ServerHost(settings);
            try { host.Start(); }
            catch (System.Net.Sockets.SocketException e)
            {
                Log.Warn("a port of the server is already taken, or not allowed: " + e.Message);
                Log.Flush();
                Console.Error.WriteLine("Could not open the server's ports: " + e.Message + ". Is another server running?");
                return 2;
            }
            Log.Info("Friends join with: " + string.Join(" or ", NetUtil.AllAddresses().Where(a => !a.StartsWith("127."))));

            var end = new ManualResetEvent(false);
            Console.CancelKeyPress += (o, e) => { e.Cancel = true; end.Set(); };      // Ctrl+C
            new Thread(() => { if (WaitForTerm()) end.Set(); }) { IsBackground = true, Name = "stop signal" }.Start();
            end.WaitOne();
            Log.Info("asked to stop: writing every save first");
            host.Stop();
            host.Storage.Flush();
            Log.Flush();
            Environment.Exit(0);
            return 0;
        }

        /// <summary>Waits for the signal a shutdown or systemd sends (SIGTERM). By name, so this also builds where Mono isn't; false when there is no Mono.Posix.</summary>
        static bool WaitForTerm()
        {
            try
            {
                var posix = Assembly.Load("Mono.Posix, Version=4.0.0.0, Culture=neutral, PublicKeyToken=0738eb9f132ed756");
                var signum = posix.GetType("Mono.Unix.Native.Signum", true);
                var signal = (WaitHandle)Activator.CreateInstance(posix.GetType("Mono.Unix.UnixSignal", true), Enum.Parse(signum, "SIGTERM"));
                return signal.WaitOne();
            }
            catch (Exception e) { Log.Info("no stop signal here (" + e.GetType().Name + "); psu-server.sh stop works all the same"); return false; }
        }
    }
}
