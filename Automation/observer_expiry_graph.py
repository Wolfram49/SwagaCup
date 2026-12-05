"""Generate native Blueprint fragments for per-entry server expiry."""
from observer_combat_graph import LOOP_REF, bool_func, on_true
from observer_transport_graph import ENTRY, HERE, Graph, script_class

DEADLINES = "ObserverEntryDeadlines"
ARRAY = script_class("Engine", "KismetArrayLibrary")
MATH = script_class("Engine", "KismetMathLibrary")
SYSTEM = script_class("Engine", "KismetSystemLibrary")


def variable(graph, name, label, x, y, category, obj=None, subtype=""):
    node = graph.node("VariableGet", label, x, y, f'VariableReference=(MemberName="{name}",bSelfContext=True)')
    return node.pin(name, category, output=True, obj=obj, container="Array", subcategory=subtype)


def deadlines(graph, label, x, y):
    return variable(graph, DEADLINES, label, x, y, "real", subtype="double")


def array_call(graph, label, x, y, member, source, pure=False, category="real", subtype="double", obj=None):
    node = graph.function(label, x, y, ARRAY, member, pure=pure, kind="CallArrayFunction")
    source.connect(node.pin("TargetArray", category, obj=obj, container="Array", reference=True, subcategory=subtype))
    return node


def now(graph, label, x, y):
    node = graph.function(label, x, y, SYSTEM, "GetGameTimeInSeconds", pure=True)
    node.pin("WorldContextObject", "object", obj="/Script/CoreUObject.Class'/Script/CoreUObject.Object'", hidden=True)
    return node.pin("ReturnValue", "real", output=True, subcategory="double")


def expiry_sidecar():
    graph = Graph()
    items = deadlines(graph, "SidecarTimes", 40, 125)
    seconds = now(graph,"BirthTime",0,240)
    plus = graph.function("DeadlineAfterEight", 230, 215, MATH, "Add_DoubleDouble", pure=True)
    seconds.connect(plus.pin("A", "real", subcategory="double"))
    plus.pin("B", "real", subcategory="double", default="8.000000")
    append = array_call(graph, "AddDeadline", 215, 0, "Array_Add", items)
    plus.pin("ReturnValue", "real", output=True, subcategory="double").connect(
        append.pin("NewItem", "real", reference=True, subcategory="double"))
    append.pin("ReturnValue", "int", output=True)
    remove = array_call(graph, "RemoveOverflowDeadline", 430, 0, "Array_Remove", items)
    remove.pin("IndexToRemove", "int", default="0")
    array_call(graph, "ClearDeadlines", 650, 0, "Array_Clear", items)
    return graph


def expire_tick():
    graph = Graph()
    items = deadlines(graph, "ExpiryTimes", 0, 260)
    buffer = graph.getter("ObserverEntryBuffer", "ExpiryBuffer", 650, 340, ENTRY, "Array")["ObserverEntryBuffer"]
    # The input is an immutable array of six slots, so removal never changes the iteration source.
    slots = graph.node("MakeArray", "SixSlots", 0, 110, "NumInputs=6")
    slots.pin("Array", "int", output=True, container="Array")
    for i in range(6):
        slots.pin(f"[{i}]", "int", default=str(i))
    loop = graph.node("MacroInstance", "ExpireSlots", 200, 0, LOOP_REF)
    loop.pin("Exec", "exec")
    slots["Array"].connect(loop.pin("Array", "int", container="Array"))
    loop.pin("LoopBody", "exec", output=True)
    loop.pin("Array Element", "int", output=True)
    loop.pin("Array Index", "int", output=True)
    loop.pin("Completed", "exec", output=True)
    exists = array_call(graph, "CheckIndex", 200, 240, "Array_IsValidIndex", items, pure=True)
    exists.pin("IndexToTest", "int", default="0")
    gate = on_true(graph, "DeadlinePresent", 430, 0, loop["LoopBody"], exists.pin("ReturnValue", "bool", output=True))
    first = array_call(graph, "OldestDeadline", 430, 240, "Array_Get", items, pure=True)
    first.pin("Index", "int", default="0")
    due = graph.function("DeadlineReached", 650, 220, MATH, "LessEqual_DoubleDouble", pure=True)
    first.pin("Item", "real", output=True, subcategory="double").connect(due.pin("A", "real", subcategory="double"))
    now(graph, "ExpiryNow", 430, 410).connect(due.pin("B", "real", subcategory="double"))
    eligible = on_true(graph, "ExpireIfDue", 650, 0, gate["then"], due.pin("ReturnValue", "bool", output=True))
    remove_time = array_call(graph, "DropExpiredDeadline", 850, 0, "Array_Remove", items)
    remove_time.pin("IndexToRemove", "int", default="0")
    eligible["then"].connect(remove_time["execute"])
    remove_entry = array_call(graph, "DropExpiredEntry", 1050, 0, "Array_Remove", buffer, category="struct", obj=ENTRY, subtype="")
    remove_entry.pin("IndexToRemove", "int", default="0")
    remove_time["then"].connect(remove_entry["execute"])
    publish = graph.setter("ObserverReplicatedEntries", "PublishPruned", 1280, 0, ENTRY, "Array")
    buffer.connect(publish["ObserverReplicatedEntries"])
    remove_entry["then"].connect(publish["execute"])
    return graph


if __name__ == "__main__":
    for label,graph in (("Deadlines",expiry_sidecar()),("Expire",expire_tick())):
        path=HERE/f"SWG_ObserverTransport{label}.txt"
        path.write_text(graph.render(),encoding="utf-8")
        print(path)
