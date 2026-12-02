import Toybox.Lang;
import Toybox.Test;

// Run in VS Code: "Monkey C: Run Tests"

(:test)
function testHeartRateFraction(logger as Test.Logger) as Boolean {
    var f = DataSources.gaugeFraction(DataSources.G_HEART, 64, null);
    return f != null && ((f as Float) - 0.32).abs() < 0.001;
}

(:test)
function testBatteryFraction(logger as Test.Logger) as Boolean {
    var f = DataSources.gaugeFraction(DataSources.G_BATTERY, 78, null);
    return f != null && ((f as Float) - 0.78).abs() < 0.001;
}

(:test)
function testStepsClampAboveGoal(logger as Test.Logger) as Boolean {
    var f = DataSources.gaugeFraction(DataSources.G_STEPS, 14000, 8000);
    return f != null && (f as Float) == 1.0;
}

(:test)
function testStepsWithoutGoalIsNull(logger as Test.Logger) as Boolean {
    return DataSources.gaugeFraction(DataSources.G_STEPS, 5000, 0) == null;
}

(:test)
function testMissingValueIsNull(logger as Test.Logger) as Boolean {
    return DataSources.gaugeFraction(DataSources.G_HEART, null, null) == null
        && DataSources.fmt(null).equals("--");
}

(:test)
function testScaleLabels(logger as Test.Logger) as Boolean {
    var hr = DataSources.gaugeScale(DataSources.G_HEART);
    var pct = DataSources.gaugeScale(DataSources.G_BATTERY);
    return hr[0].equals("200") && hr[1].equals("50") && pct[0].equals("100") && pct[2].equals("75");
}
