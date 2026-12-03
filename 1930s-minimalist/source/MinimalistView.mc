import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.System;
import Toybox.WatchUi;

class MinimalistView extends WatchUi.WatchFace {
    private var _static as Graphics.BufferedBitmapReference? = null;
    private var _sleeping as Boolean = false;
    private var _theme as Number = 0;
    private var _top as Number = DataSources.G_HEART;
    private var _bottom as Number = DataSources.G_BATTERY;
    private var _window as Number = DataSources.W_DAY;
    private var _text as Number = DataSources.T_VO2;
    private var _labelFont as Graphics.FontType? = null;
    private var _valueFont as Graphics.FontType? = null;
    private var _dateFont as Graphics.FontType? = null;

    function initialize() {
        WatchFace.initialize();
        loadSettings();
    }

    function onLayout(dc as Graphics.Dc) as Void {
        Geo.setup(dc.getWidth());
        _labelFont = WatchUi.loadResource(Rez.Fonts.LabelFont) as Graphics.FontType;
        _valueFont = WatchUi.loadResource(Rez.Fonts.ValueFont) as Graphics.FontType;
        _dateFont = WatchUi.loadResource(Rez.Fonts.DateFont) as Graphics.FontType;
    }

    function loadSettings() as Void {
        _theme = readProp("Theme", 0);
        _top = readProp("TopDial", DataSources.G_HEART);
        _bottom = readProp("BottomDial", DataSources.G_BATTERY);
        _window = readProp("Window", DataSources.W_DAY);
        _text = readProp("TextSpot", DataSources.T_VO2);
        _static = null;   // rebuild static layer with the new settings
    }

    private function readProp(key as String, fallback as Number) as Number {
        var v = Application.Properties.getValue(key);
        return (v instanceof Number) ? v : fallback;
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        var clock = System.getClockTime();
        dc.setAntiAlias(true);
        if (_sleeping) {
            drawAlwaysOn(dc, clock);
            return;
        }
        var bmp = (_static != null) ? _static.get() : null;
        if (bmp == null) {
            _static = StaticLayer.build(dc.getWidth(), _theme, _top, _bottom, _window);
            bmp = _static.get();
        }
        if (bmp != null) {
            dc.drawBitmap(0, 0, bmp);
        }

        var t = Theme.get(_theme);
        var ink = t[:ink] as Number;
        var r = Geo.r;

        // date window
        if (_window != DataSources.W_NONE) {
            dc.setColor(0x282A30, Graphics.COLOR_TRANSPARENT);
            dc.drawText(r + Geo.k(StaticLayer.WIN_X), r + Geo.k(1), _dateFont, DataSources.windowText(_window),
                        Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
        }

        // text spot at 9 o'clock
        if (_text != DataSources.T_NONE) {
            var lines = DataSources.textReading(_text);
            var x = r - Geo.k(112);
            dc.setColor(ink, Graphics.COLOR_TRANSPARENT);
            drawSpaced(dc, x, r - Geo.k(10), _labelFont, lines[0], Geo.k(1.6));
            dc.setColor(Theme.alpha(ink, 215), Graphics.COLOR_TRANSPARENT);
            dc.drawText(x, r + Geo.k(12), _labelFont, lines[1], Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
        }

        // subdial values + hands
        drawGauge(dc, _top, -StaticLayer.SUB_Y, t[:hand] as Number, t, ink);
        drawGauge(dc, _bottom, StaticLayer.SUB_Y, t[:accent] as Number, t, ink);

        // main hands
        Hands.drawMain(dc, clock.hour, clock.min, r, r, t, false);
    }

    private function drawGauge(dc as Graphics.Dc, kind as Number, cyOff as Number, handColor as Number,
                               t as Dictionary, ink as Number) as Void {
        if (kind == DataSources.G_NONE) {
            return;
        }
        var reading = DataSources.gaugeReading(kind);
        var cx = Geo.r;
        var cy = Geo.r + Geo.k(cyOff);
        dc.setColor(ink, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx, cy + Geo.k(30), _valueFont, reading[1] as String,
                    Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
        if (reading[0] != null) {
            Hands.drawSub(dc, cx, cy, reading[0] as Float, handColor, t[:sub] as Number);
        }
    }

    // Centred text with extra letter spacing. Spacing shrinks (down to 0) for long labels
    // so the text never runs into numeral 9 or the subdials: max width 118 (454-units).
    private function drawSpaced(dc as Graphics.Dc, cx as Float, cy as Float, font as Graphics.FontType,
                                text as String, spacing as Float) as Void {
        var chars = text.toCharArray();
        var total = 0.0;
        var widths = [] as Array<Number>;
        for (var i = 0; i < chars.size(); i++) {
            var w = dc.getTextWidthInPixels(chars[i].toString(), font);
            widths.add(w);
            total += w;
        }
        var gaps = chars.size() - 1;
        var maxWidth = Geo.k(118);
        if (gaps > 0 && total + spacing * gaps > maxWidth) {
            spacing = (maxWidth - total) / gaps;
            if (spacing < 0.0) { spacing = 0.0; }
        }
        total += spacing * gaps;
        var x = cx - total / 2.0;
        for (var j = 0; j < chars.size(); j++) {
            dc.drawText(x, cy, font, chars[j].toString(), Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
            x += widths[j] + spacing;
        }
    }

    // Always-on: black, 12 small dots, outline hands; shifted a little each minute against burn-in.
    private function drawAlwaysOn(dc as Graphics.Dc, clock as System.ClockTime) as Void {
        dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_BLACK);
        dc.clear();
        var shift = 0;
        var ds = System.getDeviceSettings();
        if ((ds has :requiresBurnInProtection) && ds.requiresBurnInProtection) {
            shift = (clock.min % 5) - 2;
        }
        dc.setColor(0x6E6E6E, Graphics.COLOR_TRANSPARENT);
        for (var h = 0; h < 12; h++) {
            var p = Geo.polar(212, h * 30, 0);
            dc.fillCircle(p[0] + shift, p[1] + shift, Geo.k(2.2));
        }
        Hands.drawMain(dc, clock.hour, clock.min, Geo.r + shift, Geo.r + shift, Theme.get(_theme), true);
    }

    function onEnterSleep() as Void {
        _sleeping = true;
        WatchUi.requestUpdate();
    }

    function onExitSleep() as Void {
        _sleeping = false;
        WatchUi.requestUpdate();
    }
}
