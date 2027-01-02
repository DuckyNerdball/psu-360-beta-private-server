using PsuServer.Generated;
using PsuServer.Net;

namespace PsuServer.Data
{
    /// <summary>
    /// The highest number a weapon may have (added 2026-12-30). A weapon's code is 01, its type, its number, its maker. The game's tables hold the numbers 00 to 0D for each maker, and the game doesn't
    /// look whether a number is higher: for 0E it takes the next maker's first weapon, further on whatever stands there. AOTI has 57 weapons past 0D; until the game is made to know them
    /// nobody gets one: not from a shop, a creature or box, synthesis, the casino, a gift, another player's shop. The sheet says how high it goes (sheets/unused_weapons.json
    /// last_number). What already lies in a bag or a storage is never touched here.
    /// From 2026-12-30 the game knows those of the sheet by name (tools/weapon_more.py: a file of their own, and the patch rows weapon-more-*): UnusedWeaponRows.Past. Any other is still refused.
    /// </summary>
    public static class WeaponNumbers
    {
        public static bool TooHigh(uint code) => code >> 24 == BagFile.WeaponType && (code >> 8 & 0xFF) > UnusedWeaponRows.LastNumber && !UnusedWeaponRows.Past.Contains(code & Plain);
        const uint Plain = 0xFFFFFF3F;      // without the game's own mark on the last byte

        /// <summary>TooHigh, with a line in the log: something is set up wrongly when this happens.</summary>
        public static bool Refused(uint code, string name, string where)
        {
            if (!TooHigh(code)) return false;
            Log.Warn(where + ": " + (string.IsNullOrEmpty(name) ? "a weapon" : name) + " (" + code.ToString("x8") + ") is not given: the game knows weapon numbers up to " + UnusedWeaponRows.LastNumber.ToString("X2") + " only");
            return true;
        }
    }
}
