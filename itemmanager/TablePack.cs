using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using NpcViewer;
using PsuServer.Data;

namespace ItemManager
{
    /// <summary>
    /// ga_tbl.nbl, the pack the game reads all its item tables from (added 2026-12-30). ga_ItemParam.nbl holds the same files, but the game never opens it, so an item written there only is
    /// unknown in the game: a weapon is shown as its first sword. Sync copies the item tables over after each change (as tools/item_tables.py does). Replace writes a pack with some
    /// files changed or added and everything else as it was: each entry's kind, and the pictures behind the files (Nbl.Pack knows neither).
    /// </summary>
    static class TablePack
    {
        public const string File = "ga_tbl.nbl";
        const int Head = 0x30, TexHead = 0x20, Entry = 0x60;
        static int Up(int v, int a) => (v + a - 1) & ~(a - 1);
        static uint Be(byte[] b, int o) => (uint)(b[o] << 24 | b[o + 1] << 16 | b[o + 2] << 8 | b[o + 3]);
        static void Be(byte[] b, int o, uint v) { b[o] = (byte)(v >> 24); b[o + 1] = (byte)(v >> 16); b[o + 2] = (byte)(v >> 8); b[o + 3] = (byte)v; }
        static bool Ours(string name) => (name.StartsWith("item") || name.StartsWith("subWeapon")) && name.EndsWith(".ynr");

        /// <summary>The pack written plain (no key, no compression) with these files in place of its own of the same name, new ones at the end.</summary>
        public static byte[] Replace(byte[] d, IList<NblFile> change)
        {
            var files = Importer.ReadNbl(d); int old = files.Count;
            var kinds = new List<byte[]>(); for (int i = 0; i < old; i++) kinds.Add(d.Skip(Head + Entry * i).Take(Entry).ToArray());
            int like = files.FindIndex(f => f.Name.EndsWith(".ynr"));
            foreach (var c in change)
            {
                int i = files.FindIndex(f => f.Name == c.Name);
                if (i >= 0) { files[i] = c; continue; }
                if (like < 0 || !c.Name.EndsWith(".ynr") || c.Name.Length > 0x1F) throw new Exception(c.Name + " can't be added to the pack");
                files.Add(c); kinds.Add((byte[])kinds[like].Clone());
            }
            uint key = Be(d, 0x1C); int comp = (int)Be(d, 20), ptrs = (int)Be(d, 0x18), end = Up((int)Be(d, 8), 0x800);
            end = Up(end + (comp != 0 ? comp : (int)Be(d, 16)), 0x800); if (ptrs != 0) end = Up(end + ptrs, 0x800);
            var tail = d.Skip(end).ToArray();
            if (key != 0 && tail.Length > TexHead && tail[0] == (byte)'T')      // the pictures' names have the pack's key too
            {
                var bf = new Blowfish(key, false);
                for (int i = 0, n = (int)Be(tail, 12); i < n; i++) { var mid = new byte[0x30]; Array.Copy(tail, TexHead + Entry * i + 16, mid, 0, 0x30); bf.Decrypt(mid, 0x30); Array.Copy(mid, 0, tail, TexHead + Entry * i + 16, 0x30); }
            }
            int hdr = Head + Entry * files.Count; var o = new byte[Up(hdr, 0x800)]; Array.Copy(d, o, Head);
            var body = new MemoryStream(); var places = new List<uint>();
            for (int i = 0; i < files.Count; i++)
            {
                var f = files[i]; int pos = (int)body.Length, at = Head + Entry * i, first = places.Count * 4; var b = (byte[])f.Data.Clone();
                foreach (int p in f.Pointers) { Be(b, p, Be(b, p) + (uint)pos); places.Add((uint)(pos + p)); }
                body.Write(b, 0, b.Length); body.Write(new byte[Up(b.Length, 0x20) - b.Length], 0, Up(b.Length, 0x20) - b.Length);
                Array.Copy(kinds[i], 0, o, at, Entry); for (int k = 4; k < 8; k++) o[at + k] = 0; if (i + 1 < files.Count) o[at + 4] = Entry;
                Array.Clear(o, at + 16, 0x20); Encoding.ASCII.GetBytes(f.Name).CopyTo(o, at + 16);
                Be(o, at + 0x30, (uint)pos); Be(o, at + 0x34, (uint)b.Length); Be(o, at + 0x38, (uint)first); Be(o, at + 0x3C, (uint)(f.Pointers.Count * 4));
                if (o[at + 0x40] == 'N' && o[at + 0x41] == 'Y') { Be(o, at + 0x50, (uint)b.Length); Be(o, at + 0x54, (uint)b.Length + 0x20); Be(o, at + 0x58, (uint)Up(f.Pointers.Count * 4 + 0x10, 0x10)); }
            }
            int names = files.Sum(f => f.Name.Length + 1); if ((o[6] << 8 | o[7]) < names) { o[6] = (byte)(names >> 8); o[7] = (byte)names; }
            Be(o, 8, (uint)hdr); Be(o, 12, (uint)files.Count); Be(o, 16, (uint)body.Length); Be(o, 20, 0); Be(o, 0x18, (uint)(places.Count * 4)); Be(o, 0x1C, 0);
            var t = new byte[Up(places.Count * 4, 0x800)]; for (int i = 0; i < places.Count; i++) Be(t, 4 * i, places[i]);
            var all = new MemoryStream(); void Put(byte[] b) { all.Write(b, 0, b.Length); all.Write(new byte[Up(b.Length, 0x800) - b.Length], 0, Up(b.Length, 0x800) - b.Length); }
            Put(o); Put(body.ToArray()); Put(t); all.Write(tail, 0, tail.Length); var made = all.ToArray();
            var back = Importer.ReadNbl(made);
            if (back.Count != files.Count || back.Where((f, i) => !Same(f, files[i])).Any()) throw new Exception("the pack doesn't read back as it was written; nothing changed");
            return made;
        }

        static bool Same(NblFile a, NblFile b) => a.Name == b.Name && a.Data.SequenceEqual(b.Data) && a.Pointers.OrderBy(x => x).SequenceEqual(b.Pointers.OrderBy(x => x));

        /// <summary>The item tables of ga_ItemParam.nbl into the pack the game reads. True when something was written.</summary>
        public static bool Sync(string data)
        {
            string path = Path.Combine(data, File), param = Path.Combine(data, Importer.ParamNbl);
            if (!System.IO.File.Exists(path) || !System.IO.File.Exists(param)) return false;
            var raw = System.IO.File.ReadAllBytes(path); var have = Importer.ReadNbl(raw).ToDictionary(f => f.Name);
            var change = Importer.ReadNbl(System.IO.File.ReadAllBytes(param)).Where(f => Ours(f.Name) && !(have.TryGetValue(f.Name, out var h) && Same(f, h))).ToList();
            if (change.Count == 0) return false;
            var made = Replace(raw, change); Importer.BackupFile(data, File); System.IO.File.WriteAllBytes(path, made); return true;
        }
    }
}
