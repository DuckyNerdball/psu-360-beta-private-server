using System;
using System.Collections.Generic;
using System.Linq;
using PsuServer.Data;
using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Servers
{
    /// <summary>A player's, computer partner's or mag's technic on a creature or boss (added 2026-12-26): the sum is in TechnicHits.</summary>
    public sealed partial class Lobby
    {
        /// <summary>Null: not a technic (or damage_rules technics_count 0), and the hit is worked out as any other.</summary>
        Combat.Outcome TechnicBlow(Fighter a, Fighter t, uint weapon, bool timed)
        {
            if (combat.Rule("technics_count") == 0 || a.Player == null || t.Row == null) return null;
            var s = a.Player;
            var thrown = TechnicHits.Of(s.Character, weapon, HitCast(s, weapon, "damage"), s.CastLevel, s.CastMore);      // CastLevel: a computer partner's or mag's, 0 for a player
            if (thrown == null) return null;
            var target = StatsOf(t, 0);
            target.Mst = MstOf(t);
            var drain = DrainOf(a, weapon);
            return TechnicHits.Hit(combat, s.Character, thrown, TpTimes(a), target, dice, power => Drains.Stronger(drain, power, a.Hp, a.MaxHp), timed);
        }

        /// <summary>The level of the technic a hit on a friend is of: a mag's from her weapon, else the caster's own.</summary>
        static int BoostLevel(Session s, uint weapon) { var cast = HitCast(s, weapon, "boost"); return s.CastLevel > 0 ? s.CastLevel : cast == null ? 1 : BagFile.LevelOfTechnic(s.Character, cast); }

        /// <summary>A healing technic on a player (TechnicHeals); null: another technic.</summary>
        Combat.Outcome HealOf(Fighter a, Fighter t, Zones.PhotonArt cast, uint weapon)
        {
            var s = a.Player;
            return TechnicHeals.On(combat, s.Character, TechnicHeals.With(s.Character, weapon, s.CastBy), cast, s.CastLevel, TpTimes(a), t.Hp, t.MaxHp, dice);
        }

        /// <summary>Whether a healing technic has anything to do for them: hurt, fallen and it raises, or ill and it cures. Called with the gate held.</summary>
        static bool Needs(Fighter f, Zones.PhotonArt technic) =>
            TechnicHeals.Is(technic) && (TechnicHeals.OnlyCures(technic) ? f.Hp > 0 && f.Ail != null && (f.Ail.Word & Ailments.Bad) != 0 : f.Hp > 0 ? f.Hp < f.MaxHp : TechnicHeals.RaisesFallen(technic));

        /// <summary>A mag's or story partner's stance, sent by their owner's game under their number: on a rod it says which pair of technics is up (added 2026-12-27; until then a mag's second pair counted as her first).</summary>
        void PartnerStance(Session owner, byte[] p)
        {
            uint who = p.Length < 0x38 ? owner.Gid : R.U32(p, ActionWhoAt);
            if (who == owner.Gid) return;
            lock (gate)
            {
                var one = magPartners.TryGetValue(owner, out var mag) && mag.Gid == who ? mag : storyMates.TryGetValue(owner, out var mates) ? mates.FirstOrDefault(m => m.Gid == who) : null;
                if (one != null) one.GunDrawn = (Generated.PlayerStance.Flags(p) & GunDrawnBit) != 0;
            }
        }

        static int ButtonOf(Session who, byte kind)
        {
            var weapon = who.Character.Items.FirstOrDefault(i => i.Equipped != 0 && i.Type == BagFile.WeaponType);
            return weapon == null ? kind - SwingKind : BagFile.PartnerButton((uint)weapon.Code, kind, who.GunDrawn);
        }

        /// <summary>
        /// A mag's technic that strengthens or heals (added 2026-12-27): no game reports whom it reaches, so the server lands it on the players near where she cast it, as a story partner's heal (story_partners.json heal_reach). helped: them.
        /// False: another technic. At the level it has on her weapon. Called with the gate held.
        /// </summary>
        bool MagHelps(Session owner, Session mag, Zones.PhotonArt technic, byte kind, float x, float z, DateTime now, List<uint> helped)
        {
            bool heals = combat.Rule("heals_count") != 0 && TechnicHeals.Is(technic);
            if (!heals && (combat.Rule("technic_boosts") == 0 || !Generated.TechnicBoostRows.Rows.ContainsKey(technic.Code))) return false;
            if (lastMagSwing.TryGetValue(owner, out var last) && (now - last).TotalMilliseconds < Generated.MagActs.PartySwingMinMs) return true;
            lastMagSwing[owner] = now;
            if (magLinks.TryGetValue(owner, out var links)) CastAtLinks(mag, links, kind);
            foreach (var s in players)
            {
                var c = s.Character;
                var me = c == null ? null : FighterFor(s.Lid);
                if (me != null && (heals ? Needs(me, technic) : me.Hp > 0) && Math.Sqrt((c.X - x) * (c.X - x) + (c.Z - z) * (c.Z - z)) <= Generated.StoryPartners.HealReach) helped.Add(s.Lid);
            }
            if (heals) helped.AddRange(PartnersInNeed(owner, technic, x, z).Select(m => (uint)m.Lid));      // the other partners, and herself (added 2026-12-27)
            return true;
        }

        /// <summary>
        /// Whether a hit teaches the art it was made with (added 2026-12-27): Sega's server does when it did something (823A5E30): it hurt a creature or gave it a status, or it healed, cured, strengthened or shielded a player, the caster too. Before,
        /// only hits on creatures taught, so Resta and all other technics for friends stayed at level 1; and one that only lowers taught even where it didn't take. damage_rules support_learns 0: so.
        /// </summary>
        bool Teaches(Fighter t, Combat.Outcome hit, uint ailed, bool friendly)
        {
            if (combat.Rule("support_learns") == 0) return t.Enemy.Length > 0 && (hit.Damage > 0 || hit.Lands);
            if (t.Enemy.Length > 0) return hit.Damage > 0 || (ailed & Took) != 0;
            return friendly && (hit.Healed > 0 || (ailed & (Took | UsedItems.Cured | UsedItems.Raised)) != 0);
        }

        static double TpTimes(Fighter f) { return f.Ail == null || (f.Ail.Word & (Ailments.Downs | Ailments.Ups)) == 0 ? 1 : f.Ail.Times(2); }

        /// <summary>A creature's defence against technics, with what lowers or raises it now.</summary>
        int MstOf(Fighter t)
        {
            var boss = t.Type < 0 ? Zones.Bosses.FirstOrDefault(b => b.Id == t.Row.Id) : null;
            int level = boss == null ? t.Level : ZoneFiles.EnemyLevelOf(map.Quest) + boss.LevelBonus;
            return (int)(TechnicHits.Mst(t.Type, level, boss?.Moves, t.Row.DfpRate) * (t.Marks?[EnemyMarks.Mst] ?? 1) * TpTimes(t));
        }
    }
}
