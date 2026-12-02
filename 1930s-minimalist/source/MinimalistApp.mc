import Toybox.Application;
import Toybox.Lang;
import Toybox.WatchUi;

class MinimalistApp extends Application.AppBase {
    private var _view as MinimalistView? = null;

    function initialize() {
        AppBase.initialize();
    }

    function getInitialView() as [WatchUi.Views] or [WatchUi.Views, WatchUi.InputDelegates] {
        _view = new MinimalistView();
        return [_view];
    }

    // Called when the user changes settings in Garmin Connect
    function onSettingsChanged() as Void {
        if (_view != null) {
            _view.loadSettings();
        }
        WatchUi.requestUpdate();
    }
}
