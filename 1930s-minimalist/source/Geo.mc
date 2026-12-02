import Toybox.Lang;
import Toybox.Math;

// All layout values are designed at 454 px (radius 227) and scaled to the screen.
module Geo {
    var r as Float = 227.0;   // screen radius in px
    var s as Float = 1.0;     // scale factor = r / 227

    function setup(width as Number) as Void {
        r = width / 2.0;
        s = r / 227.0;
    }

    function k(v as Numeric) as Float {
        return v * s;
    }

    // Point at radius `rad` (454-units), angle `deg` clockwise from 12 o'clock,
    // around a centre that is `cyOff` (454-units) below the screen centre.
    function polar(rad as Numeric, deg as Numeric, cyOff as Numeric) as Array<Float> {
        var a = Math.toRadians(deg);
        return [r + Math.sin(a) * rad * s, r + cyOff * s - Math.cos(a) * rad * s] as Array<Float>;
    }

    function pen(v as Numeric) as Number {
        var p = Math.round(v * s).toNumber();
        return p < 1 ? 1 : p;
    }
}
