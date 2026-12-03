import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;
import Toybox.WatchUi;

// Everything that only changes with the settings: dial texture, minute/hour dots,
// numerals, subdial rings, ticks and scale labels, date-window frame.
// Rendered once into a BufferedBitmap; onUpdate just blits it.
module StaticLayer {
    const SUB_Y = 85;        // subdial centre offset from screen centre (454-units)
    const SUB_R = 60;        // subdial radius
    const WIN_X = 140;       // date window centre x offset

    function windowHalfWidth(windowKind as Number) as Float {
        return Geo.k(windowKind == DataSources.W_WEEKDAY ? 25 : 15);
    }

    function build(width as Number, themeId as Number, topKind as Number, bottomKind as Number,
                   windowKind as Number) as Graphics.BufferedBitmapReference {
        var ref = Graphics.createBufferedBitmap({:width => width, :height => width});
        var bmp = ref.get() as Graphics.BufferedBitmap;
        var dc = bmp.getDc();
        dc.setAntiAlias(true);
        var t = Theme.get(themeId);
        var ink = t[:ink] as Number;
        var r = Geo.r;

        // dial
        if (t[:light] as Boolean) {
            dc.drawBitmap(0, 0, WatchUi.loadResource(Rez.Drawables.DialSand) as Graphics.BitmapType);
        } else {
            dc.drawBitmap2(0, 0, WatchUi.loadResource(Rez.Drawables.DialDark) as Graphics.BitmapType,
                           {:tintColor => t[:tint] as Number});
        }

        // minute dots
        dc.setColor(Theme.alpha(ink, 200), Graphics.COLOR_TRANSPARENT);
        for (var i = 0; i < 60; i++) {
            if (i % 5 != 0) {
                var p = Geo.polar(214, i * 6, 0);
                dc.fillCircle(p[0], p[1], Geo.k(1.3));
            }
        }

        // hour dots + numerals
        var numFont = WatchUi.loadResource(Rez.Fonts.Numerals) as Graphics.FontType;
        dc.setColor(ink, Graphics.COLOR_TRANSPARENT);
        for (var h = 1; h <= 12; h++) {
            var d = Geo.polar(212, h * 30, 0);
            dc.fillCircle(d[0], d[1], Geo.k(4.2));
            var n = Geo.polar(186, h * 30, 0);
            dc.drawText(n[0], n[1], numFont, h.format("%d"),
                        Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
        }

        // subdials
        if (topKind != DataSources.G_NONE) {
            drawSubdial(dc, -SUB_Y, ink, DataSources.gaugeScale(topKind));
        }
        if (bottomKind != DataSources.G_NONE) {
            drawSubdial(dc, SUB_Y, ink, DataSources.gaugeScale(bottomKind));
        }

        // date window frame (the number itself is drawn every update)
        if (windowKind != DataSources.W_NONE) {
            var hw = windowHalfWidth(windowKind);
            var wx = r + Geo.k(WIN_X);
            dc.setColor(t[:frame] as Number, Graphics.COLOR_TRANSPARENT);
            dc.fillRectangle(wx - hw, r - Geo.k(17), hw * 2, Geo.k(34));
            dc.setColor(0xEEEEEC, Graphics.COLOR_TRANSPARENT);
            dc.fillRectangle(wx - hw + Geo.k(2), r - Geo.k(15), hw * 2 - Geo.k(4), Geo.k(30));
            dc.setColor(0x787C84, Graphics.COLOR_TRANSPARENT);
            dc.setPenWidth(1);
            dc.drawRectangle(wx - hw + Geo.k(2), r - Geo.k(15), hw * 2 - Geo.k(4), Geo.k(30));
        }
        return ref;
    }

    function drawSubdial(dc as Graphics.Dc, cyOff as Number, ink as Number, labels as Array<String>) as Void {
        var cx = Geo.r;
        var cy = Geo.r + Geo.k(cyOff);
        dc.setColor(Theme.alpha(ink, 110), Graphics.COLOR_TRANSPARENT);
        dc.setPenWidth(1);
        dc.drawCircle(cx, cy, Geo.k(SUB_R));
        for (var i = 0; i < 60; i++) {
            var mid = (i % 5 == 0);
            var r1 = (i % 15 == 0) ? 49 : (mid ? 52 : 55);
            dc.setColor(Theme.alpha(ink, mid ? 255 : 150), Graphics.COLOR_TRANSPARENT);
            dc.setPenWidth(Geo.pen(mid ? 1.6 : 0.8));
            var a = Geo.polar(r1, i * 6, cyOff);
            var b = Geo.polar(58, i * 6, cyOff);
            dc.drawLine(a[0], a[1], b[0], b[1]);
        }
        var tiny = WatchUi.loadResource(Rez.Fonts.TinyFont) as Graphics.FontType;
        dc.setColor(Theme.alpha(ink, 235), Graphics.COLOR_TRANSPARENT);
        var angles = [0, 90, 270];
        for (var j = 0; j < 3; j++) {
            var p = Geo.polar(38, angles[j], cyOff);
            dc.drawText(p[0], p[1], tiny, labels[j], Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
        }
    }
}
