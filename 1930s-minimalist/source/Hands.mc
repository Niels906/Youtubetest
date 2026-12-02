import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;

// Slim lancet hands as in the reference photo (see mockups/mockup.py:hand).
module Hands {
    const SAMPLES = 12;

    // Polygon of a hand pointing at `deg` (clockwise from 12), centred on (cx, cy).
    // length / width / bulge in 454-units; bulge 0 = minute hand.
    function lancet(cx as Float, cy as Float, deg as Float, length as Float, width as Float, bulge as Float) as Array {
        var a = Math.toRadians(deg);
        var ux = Math.sin(a);
        var uy = -Math.cos(a);
        var nx = -uy;
        var ny = ux;
        var s = Geo.s;
        var w0 = width / 2.0;
        var start = bulge > 0 ? 0.62 : 0.70;
        var wmax = bulge > 0 ? bulge : w0 * 1.9;
        var left = [] as Array;
        var right = [] as Array;
        left.add([cx + (ux * -16 + nx * w0) * s, cy + (uy * -16 + ny * w0) * s]);
        right.add([cx + (ux * -16 - nx * w0) * s, cy + (uy * -16 - ny * w0) * s]);
        for (var i = 0; i <= SAMPLES; i++) {
            var u = i.toFloat() / SAMPLES;
            var along = length * (start + (1 - start) * u);
            var w = 0.0;
            if (i < SAMPLES) {
                var base = w0 * (1 - u);
                w = base + (wmax - base) * Math.pow(Math.sin(Math.PI * u), 0.9);
            }
            left.add([cx + (ux * along + nx * w) * s, cy + (uy * along + ny * w) * s]);
            right.add([cx + (ux * along - nx * w) * s, cy + (uy * along - ny * w) * s]);
        }
        var poly = left;
        for (var j = right.size() - 1; j >= 0; j--) {
            poly.add(right[j]);
        }
        return poly;
    }

    function offset(poly as Array, dx as Float, dy as Float) as Array {
        var out = [] as Array;
        for (var i = 0; i < poly.size(); i++) {
            var p = poly[i] as Array;
            out.add([(p[0] as Float) + dx, (p[1] as Float) + dy]);
        }
        return out;
    }

    function outline(dc as Graphics.Dc, poly as Array) as Void {
        var n = poly.size();
        for (var i = 0; i < n; i++) {
            var p = poly[i] as Array;
            var q = poly[(i + 1) % n] as Array;
            dc.drawLine(p[0], p[1], q[0], q[1]);
        }
    }

    // Hour + minute hand and centre cap. `aod` draws outlines only.
    function drawMain(dc as Graphics.Dc, hour as Number, minute as Number, cx as Float, cy as Float,
                      t as Dictionary, aod as Boolean) as Void {
        var hourDeg = ((hour % 12) + minute / 60.0) * 30.0;
        var minDeg = minute * 6.0;
        var hourPoly = lancet(cx, cy, hourDeg, 122.0, 2.4, 4.6);
        var minPoly = lancet(cx, cy, minDeg, 204.0, 2.0, 0.0);
        if (aod) {
            dc.setColor(0xAAAAAA, Graphics.COLOR_TRANSPARENT);
            dc.setPenWidth(Geo.pen(1.6));
            outline(dc, hourPoly);
            outline(dc, minPoly);
            dc.drawCircle(cx, cy, Geo.k(6));
            return;
        }
        var hand = t[:hand] as Number;
        var edge = t[:edge] as Number;
        var polys = [hourPoly, minPoly];
        for (var i = 0; i < polys.size(); i++) {
            var p = polys[i] as Array;
            dc.setColor(Theme.alpha(0x000000, 90), Graphics.COLOR_TRANSPARENT);
            dc.fillPolygon(offset(p, Geo.k(2.5), Geo.k(3.5)));
            dc.setColor(hand, Graphics.COLOR_TRANSPARENT);
            dc.fillPolygon(p);
            dc.setColor(edge, Graphics.COLOR_TRANSPARENT);
            dc.setPenWidth(1);
            outline(dc, p);
        }
        dc.setColor(hand, Graphics.COLOR_TRANSPARENT);
        dc.fillCircle(cx, cy, Geo.k(7));
        dc.setColor(edge, Graphics.COLOR_TRANSPARENT);
        dc.setPenWidth(1);
        dc.drawCircle(cx, cy, Geo.k(7));
        dc.fillCircle(cx, cy, Geo.k(2.5));
    }

    // Small hand inside a subdial; fraction 0..1 of a full turn.
    function drawSub(dc as Graphics.Dc, cx as Float, cy as Float, fraction as Float, color as Number, capInner as Number) as Void {
        var a = Math.toRadians(fraction * 360.0);
        var sx = Math.sin(a);
        var sy = -Math.cos(a);
        dc.setColor(color, Graphics.COLOR_TRANSPARENT);
        dc.setPenWidth(Geo.pen(2.2));
        dc.drawLine(cx - sx * Geo.k(10), cy - sy * Geo.k(10), cx + sx * Geo.k(50), cy + sy * Geo.k(50));
        dc.fillCircle(cx, cy, Geo.k(4));
        dc.setColor(capInner, Graphics.COLOR_TRANSPARENT);
        dc.fillCircle(cx, cy, Geo.k(1.5));
    }
}
