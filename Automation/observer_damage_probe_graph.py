"""Create a temporary Blueprint binding to the native sparse damage delegate."""
from observer_combat_graph import (
    ACTOR, CONTROLLER, GAMEPLAY, OBJECT, SOLDIER, SYSTEM, ExportedOutput,
    authority, custom_event, loop, on_true, position, store,
)
from observer_transport_graph import Graph, script_class

DAMAGE_TYPE = script_class("Engine", "DamageType")
BOUND = "ObserverDamageProbeBound"


def damage_probe():
    asset = "BP_ObserverFeedManager"
    # Keep the compiled dispatcher from the current editor export.
    from observer_combat_graph import EXPORTS
    import re
    live = (EXPORTS / f"{asset}.EventGraph.txt").read_text(encoding="utf-8-sig")
    nodes = {re.search(r' Name="([^"]+)"', node)[1]: node
             for node in re.findall(r'^Begin Object.*?^End Object', live, re.M | re.S)}
    ticks = [label for label,n in nodes.items()
             if 'EventReference=' in n and 'MemberName="ReceiveTick"' in n]
    assert len(ticks) == 1
    t = ticks[0]
    nodes[t] = position(nodes[t].replace("EnabledState=Disabled",""), 160, 950)
    g = Graph()
    server = authority(g, "DamageObserve", 480, 950, ExportedOutput(nodes,t,"then"))
    list_soldiers = g.function("ListProbeSoldiers", 690,950,GAMEPLAY,"GetAllActorsOfClass")
    server["then"].connect(list_soldiers["execute"])
    list_soldiers.pin("WorldContextObject","object",obj=OBJECT,hidden=True)
    list_soldiers.pin("ActorClass","class",obj=ACTOR,default_object="/Script/Squad.SQSoldier")
    each = loop(g,"FindUnboundSoldier",990,950,SOLDIER)
    list_soldiers["then"].connect(each["Exec"])
    list_soldiers.pin("OutActors","object",output=True,obj=SOLDIER,container="Array").connect(each["Array"])
    bound = g.node("VariableGet","BoundSoldiers",990,1210,f'VariableReference=(MemberName="{BOUND}",bSelfContext=True)')
    targets = bound.pin(BOUND,"object",output=True,obj=SOLDIER,container="Set")
    lib = script_class("Engine","BlueprintSetLibrary")
    contains = g.function("BoundAlready",1210,1170,lib,"Set_Contains",pure=True)
    targets.connect(contains.pin("TargetSet","object",obj=SOLDIER,container="Set",reference=True))
    each["Array Element"].connect(contains.pin("ItemToFind","object",obj=SOLDIER,reference=True))
    known = on_true(g,"OnlyNewSoldiers",1240,950,each["LoopBody"],contains.pin("ReturnValue","bool",output=True))
    add = g.function("TrackBinding",1450,950,lib,"Set_Add")
    known["else"].connect(add["execute"])
    targets.connect(add.pin("TargetSet","object",obj=SOLDIER,container="Set",reference=True))
    each["Array Element"].connect(add.pin("NewItem","object",obj=SOLDIER,reference=True))
    event = custom_event(g,"ObserverBlueprintDamageProbe",720,1510,[
        ("DamagedActor","object",ACTOR),("Damage","real",None),("DamageType","object",DAMAGE_TYPE),
        ("InstigatedBy","object",CONTROLLER),("DamageCauser","object",ACTOR)])
    # Native damage signatures use float even though ordinary UE5 Blueprint real pins default to double.
    event["Damage"].subcategory="float"
    event.properties=[prop.replace('PinCategory="real"','PinCategory="real",PinSubCategory="float"')
                      if 'PinName="Damage"' in prop else prop for prop in event.properties]
    bind = g.node("AddDelegate","BindNativeDamage",1670,950,
                  f'DelegateReference=(MemberParent="{ACTOR}",MemberName="OnTakeAnyDamage")')
    bind.exec_pair()
    add["then"].connect(bind["execute"])
    each["Array Element"].connect(bind.pin("self","object",obj=ACTOR))
    event["OutputDelegate"].connect(bind.pin("Delegate","delegate"))
    owner_ref = each["Array Element"]
    assert owner_ref.links
    lines=[]
    for i,(field,caption) in enumerate([("DamagedActor"," victim="),("InstigatedBy"," attacker="),("DamageCauser"," causer=")]):
        display=g.function(field,1010,1510+160*i,SYSTEM,"GetDisplayName",pure=True)
        event[field].connect(display.pin("Object","object",obj=OBJECT))
        lines.append((caption,display.pin("ReturnValue","string",output=True)))
    strings=script_class("Engine","KismetStringLibrary")
    previous=None
    for i,(caption,value) in enumerate(lines):
        tag=g.function("Tag"+str(i),1260,1510+160*i,strings,"Concat_StrStr",pure=True)
        tag.pin("A","string",default=("SWG-NATIVE-ANY" if not i else "")+caption)
        value.connect(tag.pin("B","string"))
        combined=tag.pin("ReturnValue","string",output=True)
        if previous is not None:
            merge=g.function("Merge"+str(i),1490+220*i,1510,strings,"Concat_StrStr",pure=True)
            previous.connect(merge.pin("A","string"))
            combined.connect(merge.pin("B","string"))
            combined=merge.pin("ReturnValue","string",output=True)
        previous=combined
    out=g.function("LogNativeDamage",2080,1510,SYSTEM,"PrintString")
    event["then"].connect(out["execute"])
    out.pin("WorldContextObject","object",obj=OBJECT,hidden=True)
    previous.connect(out.pin("InString","string"))
    out.pin("bPrintToScreen","bool",default="false")
    out.pin("bPrintToLog","bool",default="true")
    store(asset+".NativeDamageProbe",nodes,g)


if __name__ == "__main__":
    damage_probe()
