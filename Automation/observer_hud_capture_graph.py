"""Generate the Antenna snapshot and display graphs for Squad's native capture state."""
from observer_combat_graph import (
    ACTOR, GAMEPLAY, MATH, OBJECT, bool_func,
    custom_event, on_true, read_member, store, valid,
)
from observer_hud_scoreboard_graph import (
    BASE_STATE, IMAGE, SQ_FACTION, SQ_PC, SQ_STATE, SQ_TEAM, STRING_LIBRARY, TEXT,
    TEXTURE, TEXT_LIBRARY, SCOREBOARD_CLASS, SCOREBOARD_VAR, string_to_text,
)
from observer_revive_graph import setter
from observer_transport_graph import Graph, script_class
from observer_weapon_source_graph import typed_cast

VECTOR4 = "/Script/CoreUObject.ScriptStruct'/Script/CoreUObject.Vector4'"
CAPTURE_ZONE = script_class("Squad", "SQCaptureZoneComponent")
COMPONENT = script_class("Engine", "ActorComponent")
SIZE_BOX = script_class("UMG", "SizeBox")
SNAPSHOT = "ObserverCaptureSnapshot"
SOURCE = "ObserverCaptureZone"
SAMPLE = "ObserverNextCaptureSample"
FLAG = "CaptureFlagTeam"
CAP_REFRESH = "ApplyAntennaSnapshot"
CAP_CLASS = ("/Script/UMG.WidgetBlueprintGeneratedClass'"
             "/SwagaCup/ObserverHUD/Widgets/WBP_ObserverCaptureProgress.WBP_ObserverCaptureProgress_C'")


def assign(g, label, x, y, key, source=None, category="object", obj=None):
    node = g.node("VariableSet", label, x, y, f'VariableReference=(MemberName="{key}",bSelfContext=True)')
    node.exec_pair()
    p = node.pin(key, category, obj=obj)
    if source:
        source.connect(p)
    return node


def method(g, label, x, y, owner, name, source, category, obj=None, output="ReturnValue", **extra):
    call = g.function(label, x, y, owner, name, pure=True)
    if source:
        call["self"].hidden = False
        source.connect(call["self"])
    return call.pin(output, category, obj=obj, output=True, **extra)


def op(g, label, x, y, name, category, left, right=None, default=None, result=None):
    node = g.function(label, x, y, MATH, name, pure=True)
    args = {"subcategory": "double"} if category == "real" else {}
    left.connect(node.pin("A", category, **args))
    b = node.pin("B", category, default=default, **args) if right or default is not None else None
    if right:
        right.connect(b)
    result = result or category
    return node.pin("ReturnValue", result, output=True, subcategory="double" if result == "real" else "")


def vector(g, label, x, y, make):
    node = g.function(label, x, y, MATH, "MakeVector4" if make else "BreakVector4", pure=True)
    node.pin("ReturnValue" if make else "InVec", "struct", obj=VECTOR4, output=make, reference=not make)
    for field in "XYZW":
        node.pin(field, "real", subcategory="double", output=not make)
    return node


def server():
    g = Graph()
    hook = g.branch("CaptureServerHook", 0, 0)
    has_auth = method(g, "CaptureHasAuthority", 15, 135, ACTOR, "HasAuthority", None, "bool")
    has_auth.connect(hook["Condition"])
    flags = [method(g, name, 230+i*205, 200, SQ_PC, name, None, "bool")
             for i,name in enumerate(("IsAdmin","IsCameraMan","IsAdminCamera"))]
    can_watch = bool_func(g, "CaptureObserverRole", 860, 222, "BooleanAND", flags[0], flags[1])
    active = bool_func(g, "CaptureObserverActive", 1050, 222, "BooleanAND", can_watch, flags[2])
    guard = on_true(g, "AuthorizeCaptureSnapshot", 1250, 0, hook["then"], active)
    stored = read_member(g, "StoredCaptureSnapshot", 1000, 425, SNAPSHOT, VECTOR4, category="struct")[SNAPSHOT]
    prev = vector(g, "PreviousCaptureFields", 1260, 420, False)
    stored.connect(prev["InVec"])
    have_data = op(g, "HadCaptureSnapshot", 1520, 459, "Greater_DoubleDouble", "real", prev["W"], default="0.0", result="bool")
    discard = on_true(g, "DiscardWhenCameraEnds", 1460, 590, guard["else"], have_data)
    clear = assign(g, "ClearCaptureSnapshot", 1710, 590, SNAPSHOT, category="struct", obj=VECTOR4)
    clear[SNAPSHOT].default = "(X=0.0,Y=0.0,Z=0.0,W=0.0)"
    discard["then"].connect(clear["execute"])

    time = g.function("CaptureGameClock", 1470, 215, GAMEPLAY, "GetTimeSeconds", pure=True)
    time.pin("WorldContextObject", "object", obj=OBJECT, hidden=True)
    scaled = op(g, "FiveSamplesPerSecond", 1690, 225, "Multiply_DoubleDouble", "real",
                time.pin("ReturnValue", "real", output=True, subcategory="double"), default="5.0")
    bucket = op(g, "SampleBucket", 1880, 230, "FTrunc", "real", scaled, result="int")
    sampled = read_member(g, "PreviousSampleBucket", 1700, 405, SAMPLE, None, category="int")[SAMPLE]
    due = op(g, "CaptureSampleIsDue", 2070, 230, "NotEqual_IntInt", "int", bucket, sampled, result="bool")
    limited = on_true(g, "SampleAtFiveHertz", 2040, 0, guard["then"], due)
    save_bucket = assign(g, "RememberSampleBucket", 2260, 0, SAMPLE, bucket, "int")
    limited["then"].connect(save_bucket["execute"])

    held = read_member(g, "ReadAntennaComponent", 2250, 440, SOURCE, CAPTURE_ZONE)[SOURCE]
    cached = on_true(g, "HasCachedAntenna", 2480, 0, save_bucket["then"],
                     valid(g, "ValidCachedAntenna", 2470, 250, held))
    find = g.function("FindAntennaActor", 2730, 305, GAMEPLAY, "GetActorOfClass")
    find.pin("WorldContextObject", "object", obj=OBJECT, hidden=True)
    find.pin("ActorClass", "class", obj=ACTOR,
             default_object="/Game/Blueprints/Placeable/CaptureZones/BP_CaptureZone.BP_CaptureZone_C")
    zone = find.pin("ReturnValue", "object", obj=ACTOR, output=True)
    cached["else"].connect(find["execute"])
    found = on_true(g, "AntennaActorExists", 2980, 305, find["then"], valid(g, "FoundAntennaActor", 2970, 470, zone))
    component = g.function("GetAntennaComponent", 3220, 472, ACTOR, "GetComponentByClass", pure=True)
    component["self"].hidden = False
    zone.connect(component["self"])
    component.pin("ComponentClass", "class", obj=COMPONENT, default_object="/Script/Squad.SQCaptureZoneComponent")
    actual = typed_cast(g, "AntennaCaptureComponent", 3440, 305, CAPTURE_ZONE, "AsSQCaptureZoneComponent",
                        component.pin("ReturnValue", "object", obj=CAPTURE_ZONE, output=True), found["then"])
    flag_name = read_member(g, "ReadAntennaName", 3400, 665, "FlagName", None, CAPTURE_ZONE, category="text")
    actual["AsSQCaptureZoneComponent"].connect(flag_name["self"])
    name_matches = g.function("OnlyDepotAntenna", 3690, 665, TEXT_LIBRARY, "EqualEqual_TextText", pure=True)
    flag_name["FlagName"].connect(name_matches.pin("A","text"))
    string_to_text(g,"AntennaName",3430,810,default="Antenna").connect(name_matches.pin("B","text"))
    antenna = on_true(g,"ChooseAntennaOnly",3680,430,actual["then"],name_matches.pin("ReturnValue","bool",output=True))
    cache = assign(g, "RememberAntenna", 3710, 305, SOURCE, actual["AsSQCaptureZoneComponent"], obj=CAPTURE_ZONE)
    antenna["then"].connect(cache["execute"])
    comp = read_member(g, "AntennaForSample", 3690, 800, SOURCE, CAPTURE_ZONE)[SOURCE]
    packet = vector(g, "PackCaptureSnapshot", 4410, 690, True)
    for i,(member, category, field) in enumerate([
        ("CapturePercent","real","X"),("OwningTeam","byte","Y"),
        ("CapturingTeam","byte","Z"),("CapturePercentDirection","int","W"),
    ]):
        read = read_member(g, "Read"+member, 3870, 430+i*179, member, None, CAPTURE_ZONE, category=category)
        comp.connect(read["self"])
        p = read[member]
        if category == "real":
            p.subcategory = "float"
        if category == "byte":
            value = g.function(member+"Int", 4080, 430+i*179, MATH, "Conv_ByteToInt", pure=True)
            p.connect(value.pin("InByte", "byte"))
            p = value.pin("ReturnValue", "int", output=True)
        if category != "real":
            if field == "W":
                p = op(g, "CaptureDirectionAndValidity", 4080, 960, "Add_IntInt", "int", p, default="1")
            number = g.function(member+"Double", 4240, 430+i*179, MATH, "Conv_IntToDouble", pure=True)
            p.connect(number.pin("InInt", "int"))
            p = number.pin("ReturnValue", "real", subcategory="double", output=True)
        p.connect(packet[field])
    diff = g.function("CaptureChanged", 4630, 510, MATH, "NotEqualExactly_Vector4Vector4", pure=True)
    stored.connect(diff.pin("A", "struct", obj=VECTOR4))
    snapshot = packet["ReturnValue"]
    snapshot.connect(diff.pin("B", "struct", obj=VECTOR4))
    new = on_true(g, "SendCaptureOnChange", 4860, 0, cached["then"], diff.pin("ReturnValue", "bool", output=True))
    cache["then"].connect(new["execute"])
    send = assign(g, "PublishOwnerCaptureSnapshot", 5100, 0, SNAPSHOT, snapshot, "struct", VECTOR4)
    new["then"].connect(send["execute"])
    store("BP_ObserverController.Capture", {}, g)


def widget():
    g = Graph()
    pulse = custom_event(g, CAP_REFRESH, 500, 680, [("Snapshot", "struct", VECTOR4)])
    fields = vector(g, "UnpackCaptureSnapshot", 765, 880, False)
    pulse["Snapshot"].connect(fields["InVec"])
    synced = op(g, "CaptureDataIsReady", 995, 880, "Greater_DoubleDouble", "real", fields["W"], default="0.0", result="bool")
    show = on_true(g, "OnlyShowValidCaptureData", 1010, 680, pulse["then"], synced)
    ratio = fields["X"]
    full = op(g,"CaptureFromFraction",1240,1730,"Multiply_DoubleDouble","real",ratio,default="100.0")
    integer = op(g,"CapturePercentage",1620,1740,"FTrunc","real",full,result="int")
    digits = g.function("CapturePercentString",1840,1710,STRING_LIBRARY,"Conv_IntToString",pure=True)
    integer.connect(digits.pin("InInt","int"))
    append = g.function("CapturePercentSign",2080,1710,STRING_LIBRARY,"Concat_StrStr",pure=True)
    digits.pin("ReturnValue","string",output=True).connect(append.pin("A","string"))
    append.pin("B","string",default="%")
    percent = string_to_text(g,"CapturePercentText",2290,1700,append.pin("ReturnValue","string",output=True))
    pct_label = read_member(g,"PercentLabel",2070,1010,"CapturePercentLabel",TEXT)["CapturePercentLabel"]
    write_pct = setter(g,"SetNativePercentage",2340,680,TEXT,"SetText",pct_label,show["then"])
    percent.connect(write_pct.pin("InText","text"))
    fill = read_member(g,"FlagFillSize",2320,1110,"CaptureFlagFill",SIZE_BOX)["CaptureFlagFill"]
    width = op(g,"FlagPixelWidth",2420,1240,"Multiply_DoubleDouble","real",ratio,default="506.0")
    write_fill = setter(g,"ClipFlagToControl",2580,680,SIZE_BOX,"SetWidthOverride",fill,write_pct["then"])
    width.connect(write_fill.pin("InWidthOverride","real",subcategory="float"))

    direction = op(g,"DecodeCaptureDirection",2620,1190,"Subtract_DoubleDouble","real",fields["W"],default="1.0")
    team = op(g,"CaptureFlagTeamId",2820,1190,"FTrunc","real",direction,result="int")
    previous = read_member(g,"PreviousFlagTeam",2830,1380,FLAG,None,category="int")[FLAG]
    changed = op(g,"CaptureFactionChanged",3060,1180,"NotEqual_IntInt","int",team,previous,result="bool")
    set_flag = on_true(g,"RefreshOnlyNewFaction",2850,680,write_fill["then"],changed)
    match = g.function("FactionGameState",3080,980,GAMEPLAY,"GetGameState",pure=True)
    match.pin("WorldContextObject","object",obj=OBJECT,hidden=True)
    state = typed_cast(g,"FactionSquadGameState",3090,680,SQ_STATE,"AsSQGameState",
                       match.pin("ReturnValue","object",obj=BASE_STATE,output=True),set_flag["then"])
    ts = g.function("ControlFactionTeamState",3330,975,SQ_STATE,"TryGetTeamState",pure=True)
    ts["self"].hidden=False
    state["AsSQGameState"].connect(ts["self"])
    team.connect(ts.pin("TeamId","int"))
    ok = on_true(g,"ControlFactionKnown",3370,680,state["then"],ts.pin("ReturnValue","bool",output=True))
    faction = method(g,"ControlFaction",3600,975,SQ_TEAM,"GetFaction",
                     ts.pin("OutTeamState","object",obj=SQ_TEAM,output=True),"object",SQ_FACTION)
    ready = on_true(g,"ControlFactionValid",3600,680,ok["then"],valid(g,"FactionAvailable",3820,1030,faction))
    icon = g.function("CaptureFactionFlag",3820,680,SQ_FACTION,"TryGetMediumSizeFlagExec")
    icon["self"].hidden=False
    faction.connect(icon["self"])
    ready["then"].connect(icon["execute"])
    found = on_true(g,"CaptureFactionFlagReady",4050,680,icon["then"],icon.pin("ReturnValue","bool",output=True))
    image = read_member(g,"CaptureFlag",4040,1040,"CaptureFlagImage",IMAGE)["CaptureFlagImage"]
    brush = setter(g,"UseOriginalCaptureFlag",4300,680,IMAGE,"SetBrushFromSoftTexture",image,found["then"])
    brush.pin("bMatchSize","bool",default="true")
    icon.pin("OutTexture","softobject",obj=TEXTURE,output=True).connect(brush.pin("SoftTexture","softobject",obj=TEXTURE))
    remember = assign(g,"RememberCaptureFlagTeam",4550,680,FLAG,team,"int")
    brush["then"].connect(remember["execute"])
    store("WBP_ObserverCaptureProgress", {}, g)


def notify():
    g = Graph()
    gate = g.branch("CaptureLocalHook", 0, 0)
    local = method(g,"LocalCaptureObserver",0,160,script_class("Engine","Controller"),
                   "IsLocalController",None,"bool")
    local.connect(gate["Condition"])
    admin = method(g,"CaptureClientAdmin",200,105,SQ_PC,"IsAdmin",None,"bool")
    cam_man = method(g,"CaptureClientCameraMan",200,275,SQ_PC,"IsCameraMan",None,"bool")
    camera = method(g,"CaptureClientInCamera",200,440,SQ_PC,"IsAdminCamera",None,"bool")
    lawful = bool_func(g,"CaptureClientRights",430,170,"BooleanAND",admin,cam_man)
    can_view = bool_func(g,"CaptureClientMode",635,225,"BooleanAND",lawful,camera)
    verified = on_true(g,"MayUpdateCaptureWidget",630,0,gate["then"],can_view)
    score = read_member(g,"CaptureScoreboard",825,245,SCOREBOARD_VAR,SCOREBOARD_CLASS)[SCOREBOARD_VAR]
    has_score = on_true(g,"HasCaptureScoreboard",870,0,verified["then"],valid(g,"CaptureScoreboardExists",1050,310,score))
    mod = read_member(g,"ChildCaptureModule",1080,180,"CaptureModule",CAP_CLASS,SCOREBOARD_CLASS)
    score.connect(mod["self"])
    child=mod["CaptureModule"]
    present = on_true(g,"HaveAntennaWidget",1240,0,has_score["then"],valid(g,"AntennaWidgetExists",1300,300,child))
    push = setter(g,"RefreshAntennaFromSnapshot",1450,0,CAP_CLASS,CAP_REFRESH,child,present["then"])
    state = read_member(g,"ReadPrivateCaptureSnapshot",1410,210,SNAPSHOT,VECTOR4,category="struct")[SNAPSHOT]
    state.connect(push.pin("Snapshot","struct",obj=VECTOR4))
    store("BP_ObserverController.OnRepCapture", {}, g)


if __name__ == "__main__":
    server()
    widget()
    notify()
