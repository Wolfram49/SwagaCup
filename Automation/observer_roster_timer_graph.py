"""Generate a one-second server timer for the live roster collector."""
from observer_combat_graph import EXPORTS, OBJECT, SYSTEM, authority
from observer_hud_scoreboard_graph import SQ_PC
from observer_transport_graph import Graph


def build():
    graph = Graph()
    gate = authority(graph, "StartLiveRosterClock", 0, 0, None)
    timer = graph.function("ScheduleLiveRosterCollection", 295, 0, SYSTEM, "K2_SetTimer")
    context = graph.node("Self", "LiveRosterTimerContext", 85, 235)
    context.pin("self", "object", obj=SQ_PC, output=True).connect(timer.pin("Object", "object", obj=OBJECT))
    gate["then"].connect(timer["execute"])
    timer.pin("FunctionName", "string", default="CollectObserverRosterSnapshot")
    timer.pin("Time", "real", subcategory="float", default="1.0")
    timer.pin("bLooping", "bool", default="true")
    timer.pin("bMaxOncePerFrame", "bool", default="true")
    timer.pin("InitialStartDelay", "real", subcategory="float", default="0.0")
    timer.pin("InitialStartDelayVariance", "real", subcategory="float", default="0.0")
    (EXPORTS / "BP_ObserverController.RosterTimer.import.txt").write_text(graph.render(), encoding="utf-8")


if __name__ == "__main__":
    build()
