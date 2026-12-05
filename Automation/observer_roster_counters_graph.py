"""Generate team counters from the roster rows actually rendered."""
from observer_combat_graph import EXPORTS, MATH, custom_event, loop, read_member
from observer_hud_capture_graph import assign, method
from observer_hud_scoreboard_graph import STRING_LIBRARY, TEXT_LIBRARY, string_to_text
from observer_roster_collector_graph import binary, number_string, select
from observer_roster_presentation_graph import TEXT, set_text
from observer_roster_rows_graph import BOX, PANEL, ROW, WIDGET
from observer_transport_graph import Graph
from observer_weapon_source_graph import typed_cast

ASSET = "WBP_ObserverTeamRoster"
STATUSES = ("ALIVE", "WOUNDED", "DEAD")


def variable(status):
    return "Roster" + status.title() + "Total"


def append(graph, label, start, suffix):
    node = graph.function(label, 0, 0, STRING_LIBRARY, "Concat_StrStr", pure=True)
    start.connect(node.pin("A", "string"))
    target = node.pin("B", "string")
    if isinstance(suffix, str):
        target.default = suffix
    else:
        suffix.connect(target)
    return node.pin("ReturnValue", "string", output=True)


def build():
    g = Graph()
    event = custom_event(g, "UpdateRosterStatusTotals", 0, 0, [])
    start = event["then"]
    counters = []
    for status in STATUSES:
        key = variable(status)
        reset = assign(g, "Reset"+key, 0, 0, key, category="int")
        reset[key].default = "0"
        start.connect(reset["execute"])
        start = reset["then"]
        counters.append(read_member(g, "Read"+key, 0, 0, key, None, category="int")[key])
    box = read_member(g, "CountedRosterRows", 0, 0, "RosterRows", BOX)["RosterRows"]
    children = method(g, "RenderedRosterRows", 0, 0, PANEL, "GetAllChildren", box, "object", WIDGET, container="Array")
    listing = loop(g, "CountRenderedRosterRows", 0, 0, WIDGET)
    start.connect(listing["Exec"])
    children.connect(listing["Array"])
    row = typed_cast(g, "ReadRosterRowForCount", 0, 0, ROW, "AsWBPObserverPlayerRow", listing["Array Element"], listing["LoopBody"])
    label = read_member(g, "RosterCountStatusLabel", 0, 0, "StatusLabel", TEXT, ROW)
    row["AsWBPObserverPlayerRow"].connect(label["self"])
    value = method(g, "RosterCountStatusText", 0, 0, TEXT, "GetText", label["StatusLabel"], "text")
    start = row["then"]
    for status, count in zip(STATUSES, counters):
        key = variable(status)
        compare = g.function("Is"+key, 0, 0, TEXT_LIBRARY, "EqualEqual_TextText", pure=True)
        value.connect(compare.pin("A", "text"))
        string_to_text(g, "Match"+key, 0, 0, default=status).connect(compare.pin("B", "text"))
        delta = select(g, "Delta"+key, "SelectInt", "int", compare.pin("ReturnValue", "bool", output=True), "1", "0")
        total = binary(g, "Count"+key, "Add_IntInt", count, delta)
        store = assign(g, "Save"+key, 0, 0, key, total, "int")
        start.connect(store["execute"])
        start = store["then"]
    rendered = method(g, "RenderedRosterSize", 0, 0, PANEL, "GetChildrenCount", box, "int")
    header = append(g, "RosterSizeCaption", number_string(g, "RosterSizeNumber", rendered), "/6")
    start = set_text(g, "HeaderCounts", 0, listing["Completed"], string_to_text(g, "RosterSizeText", 0, 0, value=header))
    footer = None
    for status, count in zip(STATUSES, counters):
        part = append(g, status+"RosterCaption", number_string(g, status+"RosterDigits", count), " "+status)
        if footer is None:
            footer = part
        else:
            footer = append(g, status+"JoinRosterFooter", append(g, status+"RosterDivider", footer, "   /   "), part)
    set_text(g, "RosterTotals", 0, start, string_to_text(g, "RosterFooterText", 0, 0, value=footer))
    for index, node in enumerate(g.nodes):
        node.x = (index % 9) * 290
        node.y = (index // 9) * 240
    (EXPORTS / (ASSET+".StatusTotals.import.txt")).write_text(g.render(), encoding="utf-8")


if __name__ == "__main__":
    build()
