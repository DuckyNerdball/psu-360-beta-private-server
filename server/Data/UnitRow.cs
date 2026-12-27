namespace PsuServer.Data
{
    /// <summary>What one step of a unit gives, a row of sheets/line_units.json (Zones.LineUnits). A file of its own because the Mission Importer shares Zones.g.cs (added 2026-12-26).</summary>
    public static partial class Units
    {
        public sealed class Row { public int Slot, Rank, Tp, Mst, TechArea = 10, TechPp, TechSpeed, Atp, Ata, BlowReach = 10, SkillPp, ShotRange = 10, BulletPp, ShotSpeed, Dfp, Evp, Element, Sta, Luck, HpStep, PpBack, Glow; public string Bytes; }
    }
}
