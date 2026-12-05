"""Exercise the real settings widget bindings in three-client Dedicated Server PIE."""
from observer_roster_pie import local_roster_clients


def assert_settings_absent():
    """Check that a closed camera grants neither the button nor the menu."""
    for controller in local_roster_clients():
        assert not controller.is_admin_camera()
        controller.call_method("OpenObserverSettings")
        assert controller.get_editor_property("ObserverSettingsButton") is None
        assert controller.get_editor_property("ObserverControlPanel") is None


def assert_settings_click_lifecycle():
    """Exercise UMG delegates without injecting mouse or input mode changes."""
    clients = local_roster_clients()
    observer, = [controller for controller in clients if controller.is_admin_camera()]
    for controller in clients:
        if controller != observer:
            assert controller.get_editor_property("ObserverSettingsButton") is None
            controller.call_method("OpenObserverSettings")
            assert controller.get_editor_property("ObserverControlPanel") is None

    opener = observer.get_editor_property("ObserverSettingsButton")
    assert opener is not None and opener.is_in_viewport()
    try_open = opener.get_editor_property("OpenSettingsButton").on_clicked
    try_open.broadcast()
    panel = observer.get_editor_property("ObserverControlPanel")
    assert panel is not None and panel.is_in_viewport()

    try_open.broadcast()
    assert observer.get_editor_property("ObserverControlPanel") == panel
    panel.get_editor_property("CloseSettingsButton").on_clicked.broadcast()
    assert not panel.is_in_viewport()
    try_open.broadcast()
    assert observer.get_editor_property("ObserverControlPanel") == panel
    assert panel.is_in_viewport()
