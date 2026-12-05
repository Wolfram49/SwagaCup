"""Generate menu tab handlers from the SDK's native component binding format."""
from observer_combat_graph import EXPORTS, read_member
from observer_transport_graph import Graph, script_class

SWITCHER = script_class("UMG", "WidgetSwitcher")
WIDGET = script_class("UMG", "Widget")
PANEL = "WBP_ObserverControlPanel"


def button_clicked(graph, label, button, x, y, index, widget=PANEL):
    event = graph.node(
        "ComponentBoundEvent", label, x, y,
        'DelegatePropertyName="OnClicked"',
        'DelegateOwnerClass="/Script/CoreUObject.Class\'/Script/UMG.Button\'"',
        f'ComponentPropertyName="{button}"',
        'EventReference=(MemberParent="/Script/CoreUObject.Package\'/Script/UMG\'",MemberName="OnButtonClickedEvent__DelegateSignature")',
        "bInternalEvent=True",
        f'CustomFunctionName="BndEvt__{widget}_{button}_K2Node_ComponentBoundEvent_{index}_OnButtonClickedEvent__DelegateSignature"',
    )
    event.pin("OutputDelegate", "delegate", output=True)
    return event.pin("then", "exec", output=True)


def close_panel_fragment():
    """Close this menu instance using the native widget button delegate."""
    graph = Graph()
    clicked = button_clicked(graph, "CloseObserverSettings", "CloseSettingsButton", 0, 0, 5)
    remove = graph.function("RemoveObserverSettingsPanel", 400, 0, WIDGET, "RemoveFromParent")
    clicked.connect(remove["execute"])
    return graph.render()


def build():
    graph = Graph()
    pages = read_member(graph, "SettingsPageSwitcher", 300, 640, "ControlPages", SWITCHER)["ControlPages"]
    for index, tab in enumerate(("General", "Killfeed", "Appearance", "Teams", "Layout")):
        button = tab + "TabButton"
        y = 160 + index * 145
        clicked = button_clicked(graph, tab + "SettingsTab", button, 0, y, index)
        select = graph.function(tab + "SettingsPage", 385, y, SWITCHER, "SetActiveWidgetIndex")
        select["self"].hidden = False
        pages.connect(select["self"])
        select.pin("Index", "int", default=str(index))
        clicked.connect(select["execute"])
    (EXPORTS / (PANEL + ".Navigation.import.txt")).write_text(graph.render(), encoding="utf-8")
    (EXPORTS / (PANEL + ".Close.import.txt")).write_text(close_panel_fragment(), encoding="utf-8")


if __name__ == "__main__":
    build()
