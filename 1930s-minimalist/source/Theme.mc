import Toybox.Graphics;
import Toybox.Lang;

module Theme {
    const GOLD = 0xD6A22C;
    const SAND = 4;

    // :tint = dial base colour x 1.35 (the grey texture is luminance / 1.35)
    // :ink  = numerals, dots, text   :hand = main hands   :edge = hand outline
    // :sub  = subdial base colour (used for the date window frame and hand caps)
    function get(id as Number) as Dictionary {
        if (id == 1) {
            return {:tint => 0x1E1F24, :ink => 0xECECEC, :hand => 0xD6DAE0, :edge => 0x3C4048, :sub => 0x101114, :light => false};
        } else if (id == 2) {
            return {:tint => 0x1E4C3B, :ink => 0xECF0EA, :hand => 0xD6DAE0, :edge => 0x3C4048, :sub => 0x112D23, :light => false};
        } else if (id == 3) {
            return {:tint => 0x711E2E, :ink => 0xF4ECEA, :hand => 0xD6DAE0, :edge => 0x3C4048, :sub => 0x44111B, :light => false};
        } else if (id == SAND) {
            return {:tint => 0xDED2BA, :ink => 0x26282E, :hand => 0x343A48, :edge => 0x141822, :sub => 0xD0C3AA, :light => true};
        }
        // 0 = midnight blue (default)
        return {:tint => 0x203669, :ink => 0xECEEF2, :hand => 0xD6DAE0, :edge => 0x3C4048, :sub => 0x142140, :light => false};
    }

    function alpha(color as Number, a as Number) as Number {
        return Graphics.createColor(a, (color >> 16) & 0xFF, (color >> 8) & 0xFF, color & 0xFF);
    }
}
