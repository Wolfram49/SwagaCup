"""Stage the local Killfeed row entrance and exit opacity graph.

Import requires a Double member named ObserverRowBirthTime on the row.
The feed still owns removal, so the fade finishes at its eight-second deadline.
"""
import re

from observer_combat_graph import MATH, connect_export, serialized_pin, store
from observer_expiry_graph import now
from observer_suicide_graph import live_graph
from observer_transport_graph import Graph, script_class

ASSET = "WBP_ObserverFeedRow"
BIRTH = "ObserverRowBirthTime"
WIDGET = script_class("UMG", "Widget")


def fade(graph, label, x, elapsed, start, end, first, last):
    node = graph.function(label, x, 1700, MATH, "MapRangeClamped", pure=True)
    elapsed.connect(node.pin("Value", "real", subcategory="double"))
    for name, value in zip(("InRangeA", "InRangeB", "OutRangeA", "OutRangeB"), (start, end, first, last)):
        node.pin(name, "real", subcategory="double", default=str(value))
    return node.pin("ReturnValue", "real", output=True, subcategory="double")


def generate():
    nodes = live_graph(ASSET)
    for key in ("K2Node_Event_1", "K2Node_Event_2"):
        if "LinkedTo=" in serialized_pin(nodes[key], "then"):
            raise RuntimeError("The row lifecycle already has logic")
        nodes[key] = re.sub(r"^   (EnabledState|bCommentBubblePinned|bCommentBubbleVisible|NodeComment)=.*\n",
                            "", nodes[key], flags=re.M)
    graph = Graph()
    start = graph.node("VariableSet", "StoreRowBirth", 860, 1088,
                       f'VariableReference=(MemberName="{BIRTH}",bSelfContext=True)')
    start.exec_pair()
    connect_export(nodes, "K2Node_Event_1", "then", start["execute"])
    now(graph, "RowBirthClock", 635, 1210).connect(start.pin(BIRTH, "real", subcategory="double"))
    start.pin("Output_Get", "real", output=True, subcategory="double")
    initial = graph.function("InitializeRowOpacity", 1090, 1088, WIDGET, "SetRenderOpacity")
    start["then"].connect(initial["execute"])
    initial.pin("InOpacity", "real", subcategory="float", default="0.0")

    birth = graph.node("VariableGet", "ReadRowBirth", 610, 1470,
                       f'VariableReference=(MemberName="{BIRTH}",bSelfContext=True)')
    elapsed = graph.function("RowAge", 830, 1450, MATH, "Subtract_DoubleDouble", pure=True)
    now(graph, "RowAnimationClock", 600, 1580).connect(elapsed.pin("A", "real", subcategory="double"))
    birth.pin(BIRTH, "real", output=True, subcategory="double").connect(elapsed.pin("B", "real", subcategory="double"))
    age = elapsed.pin("ReturnValue", "real", output=True, subcategory="double")
    enter = fade(graph, "RowFadeIn", 1050, age, 0, 0.2, 0, 1)
    leave = fade(graph, "RowFadeOut", 1300, age, 7.75, 8, 1, 0)
    multiply = graph.function("RowOpacity", 1540, 1620, MATH, "Multiply_DoubleDouble", pure=True)
    enter.connect(multiply.pin("A", "real", subcategory="double"))
    leave.connect(multiply.pin("B", "real", subcategory="double"))
    opacity = graph.function("AnimateRowOpacity", 1740, 1300, WIDGET, "SetRenderOpacity")
    connect_export(nodes, "K2Node_Event_2", "then", opacity["execute"])
    multiply.pin("ReturnValue", "real", output=True, subcategory="double").connect(
        opacity.pin("InOpacity", "real", subcategory="float"))
    store(ASSET + ".Fade", nodes, graph)


if __name__ == "__main__":
    generate()

