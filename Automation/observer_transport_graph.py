"""Generate clipboard fragments for the Observer transport Blueprint."""
from pathlib import Path
from uuid import uuid4

HERE = Path(__file__).resolve().parent
ENTRY = "/Script/CoreUObject.UserDefinedStruct'/SwagaCup/Killfeed/ST_ObserverFeedEntry.ST_ObserverFeedEntry'"
GUID = "/Script/CoreUObject.ScriptStruct'/Script/CoreUObject.Guid'"
ENTRY_ID = "EntryId_2_4C2AA88F41E6B1A9513D87BA9C72BEA2"


def new_id():
    return uuid4().hex.upper()


def script_class(module, name):
    return f"/Script/CoreUObject.Class'/Script/{module}.{name}'"


class Pin:
    def __init__(self, node, name, category, output=False, obj=None,
                 container="None", default=None, reference=False, hidden=False,
                 subcategory="", default_object=None):
        self.node, self.name, self.category = node, name, category
        self.output, self.obj, self.container = output, obj, container
        self.default, self.reference, self.hidden = default, reference, hidden
        self.subcategory, self.default_object = subcategory, default_object
        self.id, self.links = new_id(), []

    def connect(self, other):
        if self.output == other.output:
            raise ValueError("Pin directions must differ")
        self.links.append(other)
        other.links.append(self)

    def render(self):
        values = [f'PinId={self.id}', f'PinName="{self.name}"']
        if self.output:
            values.append('Direction="EGPD_Output"')
        obj = f'"{self.obj}"' if self.obj else 'None'
        values += [
            f'PinType.PinCategory="{self.category}"',
            f'PinType.PinSubCategory="{self.subcategory}"',
            f'PinType.PinSubCategoryObject={obj}',
            f'PinType.ContainerType={self.container}',
            f'PinType.bIsReference={str(self.reference)}',
            f'bHidden={str(self.hidden)}',
        ]
        if self.default is not None:
            values.append(f'DefaultValue="{self.default}"')
        if self.default_object:
            values.append(f'DefaultObject="{self.default_object}"')
        if self.links:
            links = "".join(f'{pin.node.name} {pin.id},' for pin in self.links)
            values.append(f'LinkedTo=({links})')
        return "   CustomProperties Pin (" + ",".join(values) + ",)"


class Graph:
    def __init__(self):
        self.nodes = []

    def node(self, kind, label, x, y, *properties):
        node = Node(kind, label, x, y, properties)
        self.nodes.append(node)
        return node

    def function(self, label, x, y, owner, member, pure=False, kind="CallFunction"):
        node = self.node(kind, label, x, y,
                         f'FunctionReference=(MemberParent="{owner}",MemberName="{member}")',
                         f'bDefaultsToPureFunc={str(pure)}')
        node.pin("self", "object", obj=owner, hidden=True)
        if not pure:
            node.exec_pair()
        return node

    def branch(self, label, x, y):
        node = self.node("IfThenElse", label, x, y)
        node.exec_pair()
        node.pin("Condition", "bool", default="true")
        node.pin("else", "exec", output=True)
        return node

    def getter(self, var, label, x, y, obj, container):
        node = self.node("VariableGet", label, x, y, f'VariableReference=(MemberName="{var}",bSelfContext=True)')
        node.pin(var, "struct", output=True, obj=obj, container=container)
        return node

    def setter(self, var, label, x, y, obj, container):
        node = self.node("VariableSet", label, x, y, f'VariableReference=(MemberName="{var}",bSelfContext=True)')
        node.exec_pair()
        node.pin(var, "struct", obj=obj, container=container)
        node.pin("Output_Get", "struct", output=True, obj=obj, container=container)
        return node

    def render(self):
        return "\n".join(node.render() for node in self.nodes) + "\n"


class Node:
    def __init__(self, kind, label, x, y, properties):
        self.kind = "K2Node_" + kind
        self.name = self.kind + "_SWG_" + label
        self.x, self.y, self.properties = x, y, properties
        self.pins = {}

    def pin(self, name, category, **kwargs):
        pin = Pin(self, name, category, **kwargs)
        self.pins[name] = pin
        return pin

    def exec_pair(self):
        self.pin("execute", "exec")
        self.pin("then", "exec", output=True)

    def __getitem__(self, pin):
        return self.pins[pin]

    def render(self):
        lines = [
            f'Begin Object Class=/Script/BlueprintGraph.{self.kind} Name="{self.name}"',
            f'   NodePosX={self.x}',
            f'   NodePosY={self.y}',
            f'   NodeGuid={new_id()}',
        ]
        lines += ["   " + prop for prop in self.properties]
        lines += [pin.render() for pin in self.pins.values()]
        return "\n".join(lines + ["End Object"])


def server_queue():
    graph = Graph()
    array_lib = script_class("Engine", "KismetArrayLibrary")
    buffer = graph.getter("ObserverEntryBuffer", "Buffer", 0, 180, ENTRY, "Array")["ObserverEntryBuffer"]
    add = graph.function("Enqueue", 240, 0, array_lib, "Array_Add", kind="CallArrayFunction")
    buffer.connect(add.pin("TargetArray", "struct", obj=ENTRY, container="Array", reference=True))
    add.pin("NewItem", "struct", obj=ENTRY, reference=True)
    index = add.pin("ReturnValue", "int", output=True)
    limit = graph.function("QueueOverLimit", 450, 170, script_class("Engine", "KismetMathLibrary"), "Greater_IntInt", pure=True)
    index.connect(limit.pin("A", "int"))
    limit.pin("B", "int", default="5")
    branch = graph.branch("CheckQueueSize", 450, 0)
    limit.pin("ReturnValue", "bool", output=True).connect(branch["Condition"])
    add["then"].connect(branch["execute"])
    remove = graph.function("DropOldest", 640, -60, array_lib, "Array_Remove", kind="CallArrayFunction")
    buffer.connect(remove.pin("TargetArray", "struct", obj=ENTRY, container="Array", reference=True))
    remove.pin("IndexToRemove", "int", default="0")
    branch["then"].connect(remove["execute"])
    for label, preceding, y in [("PublishTrimmed", remove["then"], -60), ("Publish", branch["else"], 120)]:
        set_snapshot = graph.setter("ObserverReplicatedEntries", label, 900, y, ENTRY, "Array")
        preceding.connect(set_snapshot["execute"])
        buffer.connect(set_snapshot["ObserverReplicatedEntries"])
    return graph


def client_dedup():
    graph = Graph()
    row_nodes = (HERE / "SWG_ObserverFeedRowNames.txt").read_text(encoding="utf-8")
    show_pins = []
    for line in row_nodes.splitlines():
        if "ShowPinForProperties(" in line:
            if len(show_pins) == 9:
                break
            prop = line.strip().replace("bShowPin=True", "bShowPin=False")
            if f'PropertyName="{ENTRY_ID}"' in prop:
                prop = prop.replace("bShowPin=False", "bShowPin=True")
            show_pins.append(prop)
    if len(show_pins) != 9:
        raise ValueError("Expected all nine reflected entry properties")
    split = graph.node("BreakStruct", "ReadEntryId", 0, 165,
                       f'StructType="{ENTRY}"', "bMadeAfterOverridePinRemoval=True", *show_pins)
    split.pin("ST_ObserverFeedEntry", "struct", obj=ENTRY)
    guid = split.pin(ENTRY_ID, "struct", output=True, obj=GUID)
    seen = graph.getter("ObserverSeenEntries", "Seen", 0, 290, GUID, "Set")["ObserverSeenEntries"]
    set_lib = script_class("Engine", "BlueprintSetLibrary")
    contains = graph.function("SeenAlready", 260, 155, set_lib, "Set_Contains", pure=True)
    add = graph.function("MarkSeen", 510, 0, set_lib, "Set_Add")
    for node in (contains, add):
        seen.connect(node.pin("TargetSet", "struct", obj=GUID, container="Set", reference=True))
    guid.connect(contains.pin("ItemToFind", "struct", obj=GUID, reference=True))
    guid.connect(add.pin("NewItem", "struct", obj=GUID, reference=True))
    duplicate = graph.branch("SkipSeenEntry", 295, 0)
    contains.pin("ReturnValue", "bool", output=True).connect(duplicate["Condition"])
    duplicate["else"].connect(add["execute"])
    return graph


def reset_inactive():
    graph = Graph()
    authority = graph.function("ResetAuthority", 0, 165, script_class("Engine", "Actor"), "HasAuthority", pure=True)
    camera = graph.function("ResetCamera", 200, 165, script_class("Squad", "SQPlayerController"), "IsAdminCamera", pure=True)
    authority_branch = graph.branch("ResetOnServer", 0, 0)
    camera_branch = graph.branch("KeepInCamera", 200, 0)
    authority.pin("ReturnValue", "bool", output=True).connect(authority_branch["Condition"])
    authority_branch["then"].connect(camera_branch["execute"])
    camera.pin("ReturnValue", "bool", output=True).connect(camera_branch["Condition"])
    items = graph.getter("ObserverEntryBuffer", "ResetBuffer", 90, 315, ENTRY, "Array")["ObserverEntryBuffer"]
    array_lib = script_class("Engine", "KismetArrayLibrary")
    length = graph.function("ResetBufferLength", 290, 290, array_lib, "Array_Length", pure=True, kind="CallArrayFunction")
    items.connect(length.pin("TargetArray", "struct", obj=ENTRY, container="Array", reference=True))
    nonempty = graph.function("ResetNonempty", 465, 290, script_class("Engine", "KismetMathLibrary"), "Greater_IntInt", pure=True)
    length.pin("ReturnValue", "int", output=True).connect(nonempty.pin("A", "int"))
    nonempty.pin("B", "int", default="0")
    gate = graph.branch("ResetIfNonempty", 410, 0)
    camera_branch["else"].connect(gate["execute"])
    nonempty.pin("ReturnValue", "bool", output=True).connect(gate["Condition"])
    clear = graph.function("ClearBuffer", 625, 0, array_lib, "Array_Clear", kind="CallArrayFunction")
    items.connect(clear.pin("TargetArray", "struct", obj=ENTRY, container="Array", reference=True))
    gate["then"].connect(clear["execute"])
    publish = graph.setter("ObserverReplicatedEntries", "PublishEmpty", 820, 0, ENTRY, "Array")
    clear["then"].connect(publish["execute"])
    items.connect(publish["ObserverReplicatedEntries"])
    return graph


if __name__ == "__main__":
    for name, graph in (("Queue", server_queue()), ("Dedup", client_dedup()), ("Reset", reset_inactive())):
        output = HERE / f"SWG_ObserverTransport{name}.txt"
        output.write_text(graph.render(), encoding="utf-8")
        print(output)
