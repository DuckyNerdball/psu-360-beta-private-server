// The server's judge of a timed blow by itself (added 2026-12-30): a block, an art's own rows, women, six in a row. csc -r:PSUPrivateServer.exe Judge.cs, beside the exe
using System; using PsuServer.Data;
static class Judge
{
    static int bad; static void Ok(string what, bool good) { if (!good) bad++; Console.WriteLine((good ? "ok   " : "BAD  ") + what); }
    const uint M = TimedHits.Mark;
    static bool After(double seconds, int weapon, bool woman, int kind, int step, int art) { var t = new TimedHits(); t.Blow(100, weapon, woman, kind, step, art); t.Blow(100 + seconds, weapon, woman, 2, 0x11, -1); return t.Believe(M); }
    static bool Block(double seconds) { var t = new TimedHits(); t.Blocked(100); t.Blow(100 + seconds, 9, false, 2, 0x11, -1); return t.Believe(M); }
    static int Main()
    {
        Ok("out of a block at once: a quarter second yes, one second no", Block(.25) && !Block(1));
        var t = new TimedHits(); t.Blocked(100); t.Blow(100.25, 9, false, 2, 0x11, -1); bool one = t.Believe(M); t.Blow(100.5, 9, false, 2, 0x12, -1); Ok("one block, one blow", one && !t.Believe(M));
        Ok("a first blow is not timed", !new Func<bool>(() => { var x = new TimedHits(); x.Blow(5, 9, false, 2, 0x11, -1); return x.Believe(M); })());
        Ok("Gravity Strike's first part (mark 55): 1.75 s yes, 2.6 s no", After(1.75, 9, false, 3, 0x21, 0) && !After(2.6, 9, false, 3, 0x21, 0));
        Ok("its second (mark 79): 2.6 s yes, 1.75 s no", After(2.6, 9, false, 3, 0x31, 0) && !After(1.75, 9, false, 3, 0x31, 0));
        Ok("Rising Strike stands in row 39 (mark 52): 1.65 s yes, 1 s no", After(1.65, 9, false, 3, 0x21, 6) && !After(1, 9, false, 3, 0x21, 6));
        Ok("no art on it, no window", !After(1.75, 9, false, 3, 0x21, -1));
        Ok("a rod has none", !After(.8, 24, false, 2, 0x11, -1));
        Ok("without the bit nothing", !new Func<bool>(() => { var x = new TimedHits(); x.Blow(5, 9, false, 2, 0x11, -1); x.Blow(5.8, 9, false, 2, 0x12, -1); return x.Believe(0); })());
        var r = new TimedHits(); r.Blow(0, 9, false, 2, 0x11, -1); string s = ""; for (int i = 1; i < 10; i++) { r.Blow(i * .8, 9, false, 2, 0x11, -1); s += r.Believe(M) && r.Believe(M) ? "T" : "."; } Ok("six, not the seventh, then again: " + s, s == "TTTTTT.TT");
        Console.WriteLine(bad == 0 ? "ALL PASS" : bad + " BAD"); return bad;
    }
}
