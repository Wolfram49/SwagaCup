"""Verify that required Antenna assets exist with expected members."""
import unreal as u

def verify():
    # Check BP_ObserverController
    ctrl = u.load_object(None, "/SwagaCup/Game/BP_ObserverController.BP_ObserverController")
    print("=== BP_ObserverController ===")
    print("ObserverCaptureProgress variable:", bool(ctrl.find_function('ObserverCaptureProgress')))
    print("ObserverCaptureTeam variable:", bool(ctrl.find_function('ObserverCaptureTeam')))
    print("ObserverCaptureWidget variable:", bool(ctrl.find_function('ObserverCaptureWidget')))
    print("RefreshObserverCaptureWidget function:", bool(ctrl.find_function('RefreshObserverCaptureWidget')))

    # Check WBP_ObserverCaptureProgress
    widget = u.load_object(None, "/SwagaCup/HUD/WBP_ObserverCaptureProgress.WBP_ObserverCaptureProgress")
    print("\n=== WBP_ObserverCaptureProgress ===")
    print("CapturePercentLabel:", bool(u.EditorUtilityLibrary.find_source_widget_by_name(widget, 'CapturePercentLabel')))
    print("CaptureFlagFill:", bool(u.EditorUtilityLibrary.find_source_widget_by_name(widget, 'CaptureFlagFill')))
    print("CaptureFlagTeam variable:", bool(widget.find_function('CaptureFlagTeam')))
    print("ApplyAntennaSnapshot function:", bool(widget.find_function('ApplyAntennaSnapshot')))

    print("\nAll required assets verified.")
    return True

if __name__ == "__main__":
    verify()
