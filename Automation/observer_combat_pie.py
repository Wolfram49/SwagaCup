"""Load in the Squad Editor Python session to run a guarded Depot PIE probe."""
import unreal as u

ROOT = "/SwagaCup/Killfeed/"
DEPOT = "/SwagaCup/Maps/6x6/Gameplay_Layers/Depot/SWG_Depot_6x6"
ENTRY_FIELDS = {
    "id": "EntryId_2_4C2AA88F41E6B1A9513D87BA9C72BEA2",
    "killer": "KillerName_23_E16253E04E12F6EC81ED30911E5F5640",
    "victim": "VictimName_22_0C3C0550464861F57B3A2A95E2CF16FD",
    "killer_team": "KillerTeam_13_DD92AE204540A445EEBF53BF2F71820E",
    "victim_team": "VictimTeam_15_31D795FB4D491CF081A383BA646DA495",
    "has_killer": "HasKiller_18_E6D70B6A44D93391993E4B9A555A33B6",
    "weapon": "WeaponClass_28_F5809F21438DADD569B9678DD4A1AB24",
}
M4 = "/Game/Blueprints/Items/Rifles/BP_M4A1.BP_M4A1_C"


def log(*values):
    u.log("SWG-COMBAT " + " ".join(map(str, values)))


def name(obj):
    return obj.get_name() if obj else "None"


def flag(obj, member):
    attr = getattr(obj, member)
    return attr() if callable(attr) else attr


def snapshot(controller):
    entries = controller.get_editor_property("ObserverReplicatedEntries")
    return tuple((str(e.get_editor_property(ENTRY_FIELDS["killer"])),
                  str(e.get_editor_property(ENTRY_FIELDS["victim"])),
                  e.get_editor_property(ENTRY_FIELDS["killer_team"]),
                  e.get_editor_property(ENTRY_FIELDS["victim_team"])) for e in entries)


def widget_rows(controller):
    feed = controller.get_editor_property("ObserverFeed")
    panel = feed.get_editor_property("FeedRows") if feed else None
    result = []
    library = u.get_default_object(u.load_class(None, "/Script/UMG.WidgetBlueprintLibrary"))
    for row in panel.get_all_children() if panel else []:
        victim = str(row.get_editor_property("VictimLabel").get_text())
        image = row.get_editor_property("WeaponImage")
        unknown = row.get_editor_property("UnknownWeaponLabel")
        brush = image.get_editor_property("brush")
        texture = library.call_method("GetBrushResourceAsTexture2D", (brush,))
        result.append((victim, name(texture), str(image.get_visibility()), str(unknown.get_visibility())))
    return tuple(result)


class CombatProbe:
    def __init__(self, icon_fixture=True):
        self.editor = u.get_editor_subsystem(u.LevelEditorSubsystem)
        if self.editor.is_in_play_in_editor():
            raise RuntimeError("End existing PIE before changing the test map settings")
        assets = u.get_editor_subsystem(u.EditorAssetSubsystem)
        self.controller = assets.load_blueprint_class(ROOT + "BP_ObserverController")
        self.manager = assets.load_blueprint_class(ROOT + "BP_ObserverFeedManager")
        self.ruleset = assets.load_blueprint_class(ROOT + "BP_ObserverKillDeathRuleset")
        self.guid_library = u.get_default_object(u.load_class(None, "/Script/Engine.KismetGuidLibrary"))
        self.weapon = u.load_object(None, M4)
        self.icon_fixture = icon_fixture
        self.world_settings = None
        self.defaults = None
        self.settings_before = None
        self.observed = {}
        self.soldier_handlers = {}
        self.fixture_recipients = set()
        self.instigators = set()
        self.handle = None
        self.ready_clients = None
        self.elapsed = 0
        self.elapsed_poll = 0

    def start(self):
        world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
        assert world.get_path_name().startswith(DEPOT + ".")
        assert len(u.GameplayStatics.get_all_actors_of_class(world, self.manager)) == 1
        ws = u.GameplayStatics.get_actor_of_class(world, u.WorldSettings.static_class())
        mode = u.get_default_object(ws.get_editor_property("default_game_mode"))
        original_controller = mode.get_editor_property("player_controller_class")
        rules = list(mode.get_editor_property("rule_set_classes"))
        extra = list(ws.get_editor_property("map_rulesets"))
        replace = [i for i, rule in enumerate(rules) if rule.get_name() == "BP_KillDeathRuleset_C"]
        assert len(replace) == 1 or self.ruleset in rules
        self.world_settings, self.defaults = ws, mode
        if replace or original_controller != self.controller or self.ruleset in extra:
            self.settings_before = original_controller, list(rules), extra
        for index in replace:
            rules[index] = self.ruleset
        try:
            if self.settings_before is not None:
                mode.set_editor_property("player_controller_class", self.controller)
                mode.set_editor_property("rule_set_classes", rules)
                ws.set_editor_property("map_rulesets", [rule for rule in extra if rule != self.ruleset])
            else:
                self.world_settings = None
                self.defaults = None
            self.handle = u.register_slate_post_tick_callback(self.tick)
            self.editor.editor_request_begin_play()
        except Exception:
            self.stop()
            raise

    def restore_editor(self):
        if self.settings_before is None:
            return
        pc, rules, extra = self.settings_before
        self.defaults.set_editor_property("player_controller_class", pc)
        self.defaults.set_editor_property("rule_set_classes", rules)
        self.world_settings.set_editor_property("map_rulesets", extra)
        self.settings_before = None
        self.world_settings = None
        self.defaults = None

    def stop(self):
        self.restore_editor()
        for path, attrs in list(self.soldier_handlers.items()):
            soldier = u.find_object(None, path)
            if soldier:
                for attr, callback in attrs.items():
                    try: soldier.get_editor_property(attr).remove_callable(callback)
                    except Exception as error: log("detach", attr, repr(error))
        self.soldier_handlers.clear()
        if self.handle is not None:
            u.unregister_slate_post_tick_callback(self.handle)
            self.handle = None

    def observe_soldier(self, soldier):
        if not soldier:
            return
        path = soldier.get_path_name()
        if path in self.soldier_handlers:
            return

        def any_damage(victim, amount, damage_type, attacker, causer):
            weapon = causer.get_weapon() if isinstance(causer, u.SQProjectile) else (
                causer if isinstance(causer, u.SQEquipableItem) else None)
            log("AnyDamage", "victim=" + name(victim), "controller=" + name(victim.get_controller()),
                "attacker=" + name(attacker), "causer=" + name(causer),
                "weapon=" + name(weapon), "type=" + name(damage_type), "amount=" + str(amount),
                "wounded=" + str(flag(victim,"is_wounded")), "alive=" + str(flag(victim,"is_soldier_alive")))

        def wound():
            log("SoldierWound", path)

        def death():
            log("SoldierDeath", path)

        def revive():
            log("SoldierRevive", path)

        handlers = {
            "on_take_any_damage": any_damage,
            "on_wound_event": wound,
            "on_death_event": death,
            "on_revived_event": revive,
        }
        attached = self.soldier_handlers[path] = {}
        for attr, callback in handlers.items():
            try:
                soldier.get_editor_property(attr).add_callable(callback)
                attached[attr] = callback
            except Exception as error:
                log("bind unavailable", path, attr, repr(error))
        log("bound", path)

    def observe_attacker(self, controller):
        path = controller.get_path_name()
        if path in self.instigators:
            return
        self.instigators.add(path)
        def damage(amount, damage_type, victim, causer):
            item = causer.get_weapon() if isinstance(causer, u.SQProjectile) else (
                causer if isinstance(causer, u.SQEquipableItem) else None)
            log("InstigatedDamage", "attacker=" + path, "victim=" + name(victim),
                "amount=" + str(amount), "type=" + name(damage_type), "causer=" + name(causer),
                "weapon=" + (item.get_class().get_path_name() if item else "None"),
                "wounded=" + str(flag(victim,"is_wounded") if isinstance(victim,u.SQSoldier) else None))
        name_ = "on_instigated_any_damage"
        try:
            controller.get_editor_property(name_).add_callable(damage)
            self.soldier_handlers[path] = {name_: damage}
        except Exception as error:
            log("attacker bind unavailable",path,repr(error))

    def send_fixture(self, controller):
        assert controller.has_authority() and not controller.is_local_controller()
        assert controller.is_admin() and controller.is_camera_man() and controller.is_admin_camera()
        entry = u.get_default_object(self.manager).get_editor_property("PendingObserverEntry")
        for field, value in {
            "id": self.guid_library.call_method("NewGuid"),
            "killer": u.Text("SWG-M4-A1"),
            "victim": u.Text("SWG-M4-TEST"),
            "killer_team": 1,
            "victim_team": 2,
            "has_killer": True,
            "weapon": self.weapon,
        }.items():
            entry.set_editor_property(ENTRY_FIELDS[field], value)
        controller.call_method("Server_SendObserverEntry", (entry,))
        log("M4 fixture", controller.get_path_name())

    def tick(self, delta):
        self.elapsed += delta
        self.elapsed_poll += delta
        if self.elapsed_poll < 0.2:
            return
        self.elapsed_poll = 0
        try:
            if not self.editor.is_in_play_in_editor():
                if self.elapsed > 25 or self.ready_clients is not None:
                    self.stop()
                return
            server = {}
            clients = {}
            for pc in u.ObjectIterator(u.SQPlayerController):
                if pc.get_class() != self.controller or "UEDPIE_" not in pc.get_path_name():
                    continue
                state = pc.get_editor_property("player_state")
                if not state:
                    continue
                player = state.get_player_name()
                if u.SystemLibrary.is_dedicated_server(pc) and pc.has_authority():
                    server[player] = pc
                    self.observe_attacker(pc)
                    self.observe_soldier(pc.get_soldier())
                elif pc.is_local_controller() and not pc.has_authority():
                    clients[player] = pc
            common = server.keys() & clients.keys()
            if len(common) >= 3 and self.ready_clients is None:
                self.ready_clients = len(common)
                self.restore_editor()
                pc = next(iter(server.values()))
                world_mode = u.GameplayStatics.get_game_mode(pc)
                rules = [rule.get_class().get_name() for rule in world_mode.get_editor_property("rule_sets")]
                log("ready", "Dedicated", "clients=" + str(self.ready_clients), "rules=" + str(rules),
                    "server_managers=" + str(len(u.GameplayStatics.get_all_actors_of_class(pc, self.manager))))
            for player in common:
                a, c = server[player], clients[player]
                flags = a.is_admin(), a.is_camera_man(), a.is_admin_camera(), c.is_admin_camera()
                if self.icon_fixture and all(flags) and player not in self.fixture_recipients:
                    self.send_fixture(a)
                    self.fixture_recipients.add(player)
                try:
                    current_rows = widget_rows(c)
                except Exception as error:
                    current_rows = ("UI probe error", repr(error))
                current = flags, snapshot(c), current_rows
                try:
                    deadlines = len(a.get_editor_property("ObserverEntryDeadlines"))
                except Exception:
                    deadlines = None
                if self.observed.get(player) != current:
                    self.observed[player] = current
                    stats = c.get_editor_property("player_state")
                    score = stats.get_editor_property("score")
                    counters = stats.get_num_deaths(), stats.get_num_wounded()
                    log("client", player, c.get_path_name(), "auth/cam=" + str(flags),
                        "snapshot=" + str(current[1]), "rows=" + str(current[2]),
                        "score=" + str(score), "death/wound=" + str(counters), "deadlines=" + str(deadlines))
        except Exception:
            import traceback
            u.log_error("SWG-COMBAT " + traceback.format_exc())
            self.stop()
