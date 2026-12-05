"""Generate additive graphs for a match-local count of native revive events."""
from observer_combat_graph import (
    EXPORTS, OBJECT, authority, blueprint, game_actor, loop, read_member,
)
from observer_roster_collector_graph import binary, number_string
from observer_roster_transport_graph import ASSET as CONTROLLER
from observer_transport_graph import Graph, new_id

COUNT = "ObserverConfirmedRevives"


def revive_count_comment():
    """Emit the saved green data section using the editor's linear color."""
    return f'''Begin Object Class=/Script/UnrealEd.EdGraphNode_Comment Name="EdGraphNode_Comment_SWG_ReviveCount"
   CommentColor=(R=0.021219,G=0.127438,B=0.066626,A=1.000000)
   bCommentBubbleVisible_InDetailsPanel=False
   NodePosX=-320
   NodePosY=-64
   NodeWidth=1571
   NodeHeight=409
   bCommentBubblePinned=False
   bCommentBubbleVisible=False
   NodeComment="SERVER - Count Confirmed Revives"
   NodeGuid={new_id()}
End Object
'''


def build_match_reset():
    """Prepare a fragment for the parent MatchIsWaitingToStart continuation."""
    graph = Graph()
    server = authority(graph, "ResetMatchRevives", 0, 0, None)
    search = game_actor(
        graph, "FindControllersForReviveReset", 288, 0,
        "GetAllActorsOfClass", CONTROLLER, True,
    )
    server["then"].connect(search["execute"])
    controller_class = search["OutActors"].obj
    players = loop(graph, "VisitControllersForReviveReset", 608, 0, controller_class)
    search["then"].connect(players["Exec"])
    search["OutActors"].connect(players["Array"])
    reset = graph.node(
        "VariableSet", "ResetConfirmedRevives", 912, 0,
        f'VariableReference=(MemberParent="{controller_class}",MemberName="{COUNT}")',
    )
    reset.exec_pair()
    reset.pin(COUNT, "int", default="0")
    players["LoopBody"].connect(reset["execute"])
    players["Array Element"].connect(reset.pin("self", "object", obj=controller_class))
    return graph.render()


def build():
    graph = Graph()
    ctrl = blueprint(CONTROLLER)
    server = authority(graph, "RecordConfirmedRevive", 0, 0, None)
    sequence = graph.node("ExecutionSequence", "RecordReviveThenFeed", -255, 0)
    sequence.pin("execute", "exec")
    sequence.pin("then_0", "exec", output=True).connect(server["execute"])
    sequence.pin("then_1", "exec", output=True)
    revive = graph.node("DynamicCast", "CastReviverController", 225, 0, f'TargetType="{ctrl}"')
    revive.exec_pair()
    revive.pin("CastFailed", "exec", output=True)
    revive.pin("Object", "object", obj=OBJECT)
    server["then"].connect(revive["execute"])
    target = revive.pin("AsBPObserverController", "object", obj=ctrl, output=True)
    current = read_member(graph, "CurrentConfirmedRevives", 460, 180, COUNT, None, ctrl, category="int")
    target.connect(current["self"])
    total = binary(graph, "IncrementConfirmedRevives", "Add_IntInt", current[COUNT], "1")
    total.node.x, total.node.y = 752, 240
    write = graph.node("VariableSet", "StoreConfirmedRevives", 970, 0,
                       f'VariableReference=(MemberParent="{ctrl}",MemberName="{COUNT}")')
    write.exec_pair()
    target.connect(write.pin("self", "object", obj=ctrl))
    total.connect(write.pin(COUNT, "int"))
    revive["then"].connect(write["execute"])
    (EXPORTS / "BP_ObserverKillDeathRuleset.ReviveCount.import.txt").write_text(
        graph.render() + revive_count_comment(), encoding="utf-8"
    )

    graph = Graph()
    current = read_member(graph, "CollectedConfirmedRevives", 0, 0, COUNT, None, ctrl, category="int")
    string = number_string(graph, "CollectedRevivesText", current[COUNT])
    string.node.x = 260
    (EXPORTS / "BP_ObserverController.RosterReviveField.import.txt").write_text(graph.render(), encoding="utf-8")

    (EXPORTS / "BP_ObserverKillDeathRuleset.ReviveReset.import.txt").write_text(
        build_match_reset(), encoding="utf-8"
    )


if __name__ == "__main__":
    build()
