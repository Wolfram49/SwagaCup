# Проверенный рабочий процесс Squad SDK

Источник: архив 12.zip, 11 сессий Codex; главная сессия `12/02/rollout-2026-12-02T19-12-48-01a237be-9d13-76d3-b07a-d6097b89e6f5.jsonl` (2140 вызовов exec, 2166 вызовов всех типов). Версия редактора, указанная ответами remote discovery: 5.7.4-687969+//Squad/v10.6.0_ModSDK. Номера в таблице ниже — индексы вызовов в извлечённом списке function_call/custom_tool_call, начиная с 0; это не номера строк исходного JSONL.

## Подключение

Из корня мода: `../../../../UnrealEngine/Engine/Plugins/Experimental/PythonScriptPlugin/Content/Python/remote_execution.py`. В истории использовался стандартный `remote_execution.RemoteExecution()`, `start()`, обнаружение ровно одного узла, `open_command_connection(node_id)`, `run_command(code, unattended=True, exec_mode=MODE_EXEC_FILE)`, `stop()` в finally. Сначала Codex использовал discovery 3 с, затем примерно 0.7–1.4 с; это наблюдение, не универсальная рекомендация. В этом комплекте `sdk_probe.py` использует discovery 3 с и только проверку состояния. Старая настройка MCP ссылалась на `C:/Tools/unreal-remote-mcp/.venv/Scripts/python.exe`, который в одном вызове отсутствовал. Не копировать тот путь без проверки.

```powershell
# Из корня SwagaCup; probe после копирования комплекта в Automation/AgentKit
python -B Automation/AgentKit/sdk_probe.py --project-root .
python -B Automation/squad_editor_ui.py list
# HWND брать из свежего вывода, не из логов
python -B Automation/squad_editor_ui.py focus --handle <HWND>
python -B Automation/squad_editor_ui.py screenshot --handle <HWND> --file Automation/editor-check.png
```

API внутри редактора (примеры только чтения):
```python
import unreal as u
assets = u.get_editor_subsystem(u.EditorAssetSubsystem)
level = u.get_editor_subsystem(u.LevelEditorSubsystem)
print('PIE', level.is_in_play_in_editor())
print('dirty', [p.get_name() for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
bp = assets.load_asset('/SwagaCup/Killfeed/BP_ObserverController')
print(u.BlueprintEditorLibrary.find_graph(bp, 'RefreshObserverCaptureWidget'))
```

Для изменений: `BlueprintEditorLibrary.find_event_graph` / `find_graph`, `AssetExportTask` + `ObjectExporterT3D` + `Exporter.run_asset_export_task`, `BlueprintEditorLibrary.compile_blueprint`, `EditorAssetSubsystem.save_loaded_asset`. Подробный пример экспорта и проверки в вызове 60. Для Designer проверять имеющиеся `Automation/*designer.py`, `EditorUtilityLibrary.find_source_widget_by_name`. Уточнять доступность API и свойства у live SDK, не предполагать, что все UE C++ функции экспортированы в Python.

## Графы Blueprint / UMG

1. Экспорт существующего графа в T3D; сохранить baseline и backup файла. T3D в сессии встречается в UTF-16, в зависимости от экспорта проверять BOM.
2. Найти существующий генератор: `observer_combat_graph.py`, `observer_hud_scoreboard_graph.py`, `observer_hud_capture_graph.py`, `observer_roster_receiver_graph.py`, `observer_settings_lifecycle_graph.py` и другие. Для каждой операции читать фактический код; не предполагать универсальный CLI.
3. Генераторы делают текст `Begin Object Class=/Script/BlueprintGraph.K2Node_...` с GUID нод/пинов и `LinkedTo`. Проверить двусторонние связи и типы пинов, отсутствие неожиданных удалений. Старый граф лучше менять минимально.
4. Открыть конкретный ассет через AssetEditorSubsystem. Найти живое окно через `Automation/squad_editor_ui.py list`; проверить HWND/PID/foreground и нужную вкладку графа. Использовать `Editor.capture()`, PyAutoGUI и Pyperclip только при визуально подтверждённом состоянии. Старые координаты/дескрипторы непереносимы. Вставить фрагмент Ctrl+V и восстановить буфер обмена. Проверить фактический результат через новый экспорт, а не только факт изменения скриншота.
5. Компиляция, сохранение целевого ассета, повторный экспорт, проверка dirty packages и логов. Не принимать прежние warnings за новые; сравнить baseline.

## Проверки PIE

Карта из исторических тестов: `/SwagaCup/Maps/6x6/Gameplay_Layers/Depot/SWG_Depot_6x6`. Использовались `observer_combat_pie.py`, `observer_weapon_pie.py`, `observer_roster_pie.py`, `observer_settings_pie.py`. Перед их запуском прочитать код, проверить зависимости, настройки PIE и отсутствие предыдущей сессии. Не запускать без контроля ресурсов. В истории использовались `server_players()`, `local_roster_clients()` и `toggle_first_camera()`; существование и сигнатуры в текущих скриптах перепроверить. Для проверки Admin Camera Codex инжектировал реальные `IA_ToggleAdminCamChord` и `IA_ToggleAdminCam` через локальный EnhancedInput subsystem и затем проверял серверное и локальное состояние. Не использовать это как универсальный сценарий для всех режимов. `editor_request_end_play()` не заменяет проверку, что PIE действительно завершён.

## Доказательства из истории

| Вызов | Что установлено |
|---|---|
| 5 | успешный прямой Python Remote Execution после отсутствующего venv |
| 60, 76 | экспорт графа, проверка связей, компиляция/сохранение |
| 134, 137 | генератор K2Node и вставка через clipboard с визуальной проверкой |
| 1954 | проверены 22 ноды и внутренние ссылки; генератор готов, ассет тогда ещё не изменён |
| 1978 | live ReconcileRosterMount найден, dirty []; в записи прогресса описана успешная первая активация, выход и повторный вход в PIE |
| 2000 | сохранена запись о CloseSettingsButton, исходные 5 вкладок сохранены; F10 занят IA_Seat9 |
| 2037 | запись о проверке открытия/закрытия HUD SETTINGS, повторном открытии и очистке на выходе |
| 2107 | запись о физических кликах по меню и staging clearance |
| 2127 | записан master checklist и референсная геометрия |
| 2161 | live вывод: клиенты 1 и 2 в камере, snapshot.w=1.0, 0%; клиент 3 вне камеры, snapshot.w=0.0, виджет отсутствует |
| 2165 | live вывод PIE False, dirty []; обновлены progress-файлы; не нейтральный capture и явный remount ещё открыты |

Записи прогресса — отчёты самого Codex, а не независимая проверка всего мода. В последующей FCC-сессии 12/05 12:46:43 команда view_image была отклонена из-за отсутствия поддержки изображений — одного CLI-флага недостаточно для UI-задач.
