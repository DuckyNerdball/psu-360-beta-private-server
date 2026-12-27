using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Data;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Servers
{
    /// <summary>
    /// Diverse, a technic of Phantasy Star Portable 2 Infinity (sheets/pspi_technics.json, added 2026-12-26). It does no harm: while it is held, every enemy it touches gives the caster PP, at each beat up to as many as its row says.
    /// Infinity's rule (0881ECB0 flags 20D, 08B13988, 08A149A0): the row's power at the technic's level, flat, never above full PP; nothing from one that is dead. The game sends an ordinary hit for each (0E00); the answer is a
    /// hit of 0, and the PP go to the caster alone as an addition (0105 action 0A, +37 0), since only his game knows what the held technic has used up meanwhile (game patch rows technics-diverse-*).
    /// </summary>
    public sealed partial class Lobby
    {
        const uint DiverseCode = 0x06040600;
        const byte PpIsAdded = 0;
        const double BeatsApart = 0.7, DrawnSeconds = 2;      // a beat may come a little early; its own rise of PP waits so long after the last one

        /// <summary>A hit of Diverse: answered here, true; anything else false.</summary>
        bool DrawsPp(Session s, byte[] p, int at, byte[] results, int to, List<Action> landed)
        {
            uint from = R.U32(p, at + 0xC), target = R.U32(p, at + 0x10), word = R.U32(p, at + HitWeaponAt);
            if (from != s.Lid || s.Character == null || target == from) return false;
            var technic = BagFile.HitTechnic(s.Character, word, null);
            if (technic == null || technic.Code != DiverseCode) return false;
            var a = FighterFor(from);
            var t = TrapNumber(target) ? null : FighterFor(target);
            results[to] = 1;
            W.U32(results, to + 0x14, from);
            W.U32(results, to + 0x18, target);
            W.U32(results, to + 0x28, a?.Ail?.Word ?? 0);
            W.U32(results, to + 0x2C, (uint)Math.Max(0, a?.Hp ?? 1));
            W.U32(results, to + 0x34, t != null && t.Hp == 0 ? Dead : 0);
            W.U32(results, to + 0x38, t?.Ail?.Word ?? 0);
            W.U32(results, to + 0x3C, (uint)Math.Max(0, t?.Hp ?? 1));
            Buffer.BlockCopy(p, at + 0x2C, results, to + 0x44, 0x10);
            Buffer.BlockCopy(p, at + 0x3C, results, to + HitFlagsAt, 0x14);
            if (a == null || a.Hp <= 0 || t == null || t.Hp <= 0 || t.Player != null || t.Enemy.Length == 0) return true;
            var weapon = s.Character.Items.FirstOrDefault(i => (uint)i.Id == (word & 0x1FFFFFFF) && i.Type == BagFile.WeaponType);
            int level = BagFile.LevelOfTechnic(s.Character, technic);
            var row = BagFile.TechnicRow(technic, level);
            var now = DateTime.UtcNow;
            s.PpDrawn.RemoveAll(x => (now - x).TotalSeconds >= row.Every / 30.0 * BeatsApart);
            if (weapon == null || s.PpDrawn.Count >= row.Targets) return true;
            s.PpDrawn.Add(now);
            s.PpDrawnAt = now;
            weapon.PpUsed = Math.Max(0, weapon.PpUsed - row.Power);
            var data = new byte[BagFile.EquipBytes];
            W.U32(data, 0, (uint)row.Power);
            s.Conn.Send(ItemActionReply.Build(s.Lid, s.Gid, s.Gid, s.Lid, 0, ActPp, 0, PpIsAdded, (uint)weapon.Id, data));
            Log.Info("Diverse draws " + row.Power + " PP from " + target.ToString("X"));
            Melty.Pass("diverse-draws-pp");
            landed.Add(() => ArtExp(s, word));
            return true;
        }
    }
}
