import Toybox.Activity;
import Toybox.ActivityMonitor;
import Toybox.Lang;
import Toybox.SensorHistory;
import Toybox.System;
import Toybox.Time;
import Toybox.Time.Gregorian;
import Toybox.UserProfile;
import Toybox.Weather;

module DataSources {
    // subdial (gauge) sources — values match settings.xml
    const G_HEART = 0;
    const G_BATTERY = 1;
    const G_BODYBATT = 2;
    const G_STEPS = 3;
    const G_STRESS = 4;
    const G_FLOORS = 5;
    const G_ACTIVE = 6;
    const G_NONE = 7;

    // text sources (spot at 9)
    const T_VO2 = 0;
    const T_HEART = 1;
    const T_RESTHR = 2;
    const T_STEPS = 3;
    const T_CALORIES = 4;
    const T_ALTITUDE = 5;
    const T_SUN = 6;
    const T_TEMP = 7;
    const T_NOTIF = 8;
    const T_BATTERY = 9;
    const T_BODYBATT = 10;
    const T_NONE = 11;

    // date window
    const W_DAY = 0;
    const W_WEEKDAY = 1;
    const W_NONE = 2;

    const WEEKDAYS = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"];

    // ---------- pure helpers (unit tested) ----------

    // Fraction 0..1 of the subdial scale, or null when there is no data.
    function gaugeFraction(kind as Number, value as Numeric?, goal as Numeric?) as Float? {
        if (value == null) {
            return null;
        }
        var full = 100.0;
        if (kind == G_HEART) {
            full = 200.0;
        } else if (kind == G_STEPS || kind == G_FLOORS || kind == G_ACTIVE) {
            if (goal == null || goal <= 0) {
                return null;
            }
            full = goal.toFloat();
        }
        var f = value.toFloat() / full;
        if (f < 0.0) { f = 0.0; }
        if (f > 1.0) { f = 1.0; }
        return f;
    }

    // Labels around the subdial: [top, right (3 o'clock), left (9 o'clock)]
    function gaugeScale(kind as Number) as Array<String> {
        if (kind == G_HEART) {
            return ["200", "50", "150"] as Array<String>;
        }
        return ["100", "25", "75"] as Array<String>;
    }

    function fmt(v as Numeric?) as String {
        return v == null ? "--" : v.toNumber().format("%d");
    }

    // ---------- device readings ----------

    function heartRate() as Number? {
        var info = Activity.getActivityInfo();
        if (info != null && info.currentHeartRate != null) {
            return info.currentHeartRate;
        }
        if (ActivityMonitor has :getHeartRateHistory) {
            var sample = ActivityMonitor.getHeartRateHistory(1, true).next();
            if (sample != null && sample.heartRate != null && sample.heartRate != ActivityMonitor.INVALID_HR_SAMPLE) {
                return sample.heartRate;
            }
        }
        return null;
    }

    function battery() as Number {
        return System.getSystemStats().battery.toNumber();
    }

    function sensorLatest(which as Symbol) as Numeric? {
        if (!(Toybox has :SensorHistory)) {
            return null;
        }
        var it = null;
        if (which == :body && (SensorHistory has :getBodyBatteryHistory)) {
            it = SensorHistory.getBodyBatteryHistory({:period => 1});
        } else if (which == :stress && (SensorHistory has :getStressHistory)) {
            it = SensorHistory.getStressHistory({:period => 1});
        }
        if (it == null) {
            return null;
        }
        var sample = it.next();
        return sample != null ? sample.data : null;
    }

    // [fraction (Float or null), text under the subdial centre]
    function gaugeReading(kind as Number) as Array {
        var am = ActivityMonitor.getInfo();
        if (kind == G_HEART) {
            var hr = heartRate();
            return [gaugeFraction(kind, hr, null), "♥ " + fmt(hr)];
        } else if (kind == G_BATTERY) {
            var b = battery();
            return [gaugeFraction(kind, b, null), b.format("%d") + "%"];
        } else if (kind == G_BODYBATT) {
            var bb = sensorLatest(:body);
            return [gaugeFraction(kind, bb, null), "BB " + fmt(bb)];
        } else if (kind == G_STEPS) {
            return [gaugeFraction(kind, am.steps, am.stepGoal), fmt(am.steps)];
        } else if (kind == G_STRESS) {
            var st = sensorLatest(:stress);
            return [gaugeFraction(kind, st, null), "STR " + fmt(st)];
        } else if (kind == G_FLOORS) {
            var fl = (am has :floorsClimbed) ? am.floorsClimbed : null;
            var flGoal = (am has :floorsClimbedGoal) ? am.floorsClimbedGoal : null;
            return [gaugeFraction(kind, fl, flGoal), "FL " + fmt(fl)];
        } else if (kind == G_ACTIVE) {
            var total = null;
            var goal = null;
            if ((am has :activeMinutesWeek) && am.activeMinutesWeek != null) {
                total = am.activeMinutesWeek.total;
                goal = am.activeMinutesWeekGoal;
            }
            return [gaugeFraction(kind, total, goal), "AM " + fmt(total)];
        }
        return [null, ""];
    }

    // [label line, value line] for the text spot at 9 o'clock
    function textReading(kind as Number) as Array<String> {
        var ds = System.getDeviceSettings();
        if (kind == T_VO2) {
            var p = UserProfile.getProfile();
            var v = null;
            if (p has :vo2maxRunning) { v = p.vo2maxRunning; }
            if (v == null && (p has :vo2maxCycling)) { v = p.vo2maxCycling; }
            return ["VO2 MAX", v == null ? "--" : fmt(v) + " ml/kg/min"] as Array<String>;
        } else if (kind == T_HEART) {
            var hr = heartRate();
            return ["HEART RATE", hr == null ? "--" : hr.format("%d") + " bpm"] as Array<String>;
        } else if (kind == T_RESTHR) {
            var p2 = UserProfile.getProfile();
            var rhr = (p2 has :restingHeartRate) ? p2.restingHeartRate : null;
            return ["RESTING HR", rhr == null ? "--" : fmt(rhr) + " bpm"] as Array<String>;
        } else if (kind == T_STEPS) {
            return ["STEPS", fmt(ActivityMonitor.getInfo().steps)] as Array<String>;
        } else if (kind == T_CALORIES) {
            var c = ActivityMonitor.getInfo().calories;
            return ["CALORIES", c == null ? "--" : fmt(c) + " kcal"] as Array<String>;
        } else if (kind == T_ALTITUDE) {
            var info = Activity.getActivityInfo();
            var alt = info != null ? info.altitude : null;
            if (alt == null) { return ["ALTITUDE", "--"] as Array<String>; }
            if (ds.elevationUnits == System.UNIT_STATUTE) {
                return ["ALTITUDE", fmt(alt * 3.28084) + " ft"] as Array<String>;
            }
            return ["ALTITUDE", fmt(alt) + " m"] as Array<String>;
        } else if (kind == T_SUN) {
            return sunReading(ds);
        } else if (kind == T_TEMP) {
            var cc = (Toybox has :Weather) ? Weather.getCurrentConditions() : null;
            var t = cc != null ? cc.temperature : null;
            if (t == null) { return ["TEMPERATURE", "--"] as Array<String>; }
            if (ds.temperatureUnits == System.UNIT_STATUTE) {
                return ["TEMPERATURE", fmt(t * 9.0 / 5.0 + 32) + "°F"] as Array<String>;
            }
            return ["TEMPERATURE", fmt(t) + "°C"] as Array<String>;
        } else if (kind == T_NOTIF) {
            return ["NOTIFICATIONS", fmt(ds.notificationCount)] as Array<String>;
        } else if (kind == T_BATTERY) {
            return ["BATTERY", battery().format("%d") + "%"] as Array<String>;
        } else if (kind == T_BODYBATT) {
            return ["BODY BATTERY", fmt(sensorLatest(:body))] as Array<String>;
        }
        return ["", ""] as Array<String>;
    }

    function sunReading(ds as System.DeviceSettings) as Array<String> {
        if (!(Toybox has :Weather) || !(Weather has :getSunrise)) {
            return ["SUNSET", "--"] as Array<String>;
        }
        var cc = Weather.getCurrentConditions();
        var loc = cc != null ? cc.observationLocationPosition : null;
        if (loc == null) {
            return ["SUNSET", "--"] as Array<String>;
        }
        var now = Time.now();
        var rise = Weather.getSunrise(loc, now);
        var set = Weather.getSunset(loc, now);
        if (rise != null && now.lessThan(rise)) {
            return ["SUNRISE", clock(rise, ds)] as Array<String>;
        }
        if (set != null && now.lessThan(set)) {
            return ["SUNSET", clock(set, ds)] as Array<String>;
        }
        var tomorrow = Weather.getSunrise(loc, now.add(new Time.Duration(86400)));
        return ["SUNRISE", tomorrow == null ? "--" : clock(tomorrow, ds)] as Array<String>;
    }

    function clock(m as Time.Moment, ds as System.DeviceSettings) as String {
        var i = Gregorian.info(m, Time.FORMAT_SHORT);
        var h = i.hour as Number;
        if (!ds.is24Hour) {
            h = h % 12;
            if (h == 0) { h = 12; }
        }
        return h.format("%d") + ":" + (i.min as Number).format("%02d");
    }

    function windowText(kind as Number) as String {
        var i = Gregorian.info(Time.now(), Time.FORMAT_SHORT);
        if (kind == W_WEEKDAY) {
            return WEEKDAYS[(i.day_of_week as Number) - 1] as String;
        }
        return (i.day as Number).format("%d");
    }
}
