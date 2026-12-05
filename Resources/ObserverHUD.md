# SWAGA CUP Observer HUD V2

## Match Scoreboard

`/SwagaCup/ObserverHUD/Widgets/WBP_ObserverScoreboard` размещён вверху по центру. Локальный наблюдатель видит реальные тикеты обеих команд, время матча HH:MM:SS, названия и флаги игровых фракций. Источники SDK включают `SQGameState.TryGetTeamState`, `SQTeamState.Tickets`, `SQGameState.GetRemainingTimeSpan`, `SQTeamState.GetFaction` и `SQFaction.TryGetMediumSizeFlagExec`. Флаги обновляются по смене фракции. Панель читает штатные реплицируемые значения матча.

## Antenna

`WBP_ObserverCaptureProgress` размещён под верхней панелью как отдельный виджет. Показывает название, фактический процент и флаг в полосе. Текстовые обозначения состояния убраны по запросу. Флаг имеет фиксированную геометрию. Процент управляет обрезкой полосы, а не размером изображения.

В Depot центральной точкой управляет актор `06-AskariHill_0` класса `BP_CaptureZone_C`, компонент `SQCaptureZoneComponent`. На сервере подтверждены `CapturePercent` от 0 до 1, `OwningTeam`, `CapturingTeam` и `CapturePercentDirection`. При нейтрализации флаг остаётся флагом владельца до нуля, после чего используется флаг захватывающей фракции.

`BP_ObserverController` читает только Antenna, кэширует компонент и формирует снимок до пяти раз в игровую секунду. `ObserverCaptureSnapshot` имеет RepNotify и Owner Only, обновляется при изменении и очищается при выходе из Admin Camera либо утрате прав. Сервер проверяет HasAuthority, IsAdmin, IsCameraMan и IsAdminCamera. Клиент проверяет IsLocalController, права и камеру перед созданием или обновлением виджетов.

## Killfeed

Используются прежние `WBP_ObserverFeed` и `WBP_ObserverFeedRow`. Панель размещена отдельно слева сверху с отступами 24 и 120. Панели чёрные полупрозрачные. Панель матча использует масштаб 88%. Полоса Antenna имеет ширину 506, строка Killfeed уменьшена до 386×30. Действующая обработка оружия и транспорт Killfeed описаны в `ObserverKillfeed.md`.

## Автоматизация

Редакторские генераторы `observer_hud_designer.py`, `observer_hud_scoreboard_graph.py` и `observer_hud_capture_graph.py` находятся в `Automation`. Экспорты актуальных графов приведены в `Resources/BlueprintExports`. Эти скрипты используются только в редакторе. Игровая версия состоит из Blueprint и ассетов SwagaCup.


## Составы команд

Шаблоны WBP_ObserverTeamRoster и WBP_ObserverPlayerRow созданы и сохранены. Данные и размещение в матче ещё не подключены. Контрольная точка содержит подтверждённые источники статистики и состояний.

События SetRosterPlayer и SetRosterHeader проверены с тестовыми данными в Dedicated Server PIE. Таблица DT_ObserverRoleIcons содержит 18 штатных иконок настроенных ролей CAF/USA. Подключение живых составов, размещение в матче и передача данных ещё открыты.

Панель состава проверена с ограничением до шести строк и очисткой. Для локальных параметров создан BP_ObserverHUDPreferences. Загрузка и запись слота, меню и применение настроек в матче ещё открыты.

В обоих нижних углах проверено позиционирование тестовых экземпляров составов в Dedicated Server PIE. Добавлены шаблоны меню и отдельной кнопки HUD SETTINGS. F10 используется Squad для Seat9, выбор и проверка альтернативной клавиши ещё открыты.

Проверен отдельный транспорт составов ObserverRosterSnapshot через RepNotify Owner Only. Публикация выполняется только после серверной проверки, при выходе из камеры снимок очищается. Подключение источника и отрисовки остаётся открытым.

В панели управления проверено переключение пяти вкладок через штатные OnClicked. Привязка открытия, закрытия и применения настроек ещё открыта.

Клиентский приём снимка состава подключён к двум панелям. В Dedicated Server PIE проверены сортировка тестовых записей по командам, лимит строк, иконки и очистка при выходе из Admin Camera. Автоматическая публикация живых данных остаётся открытой.

Живые составы теперь публикуются автоматически раз в секунду после серверной проверки наблюдателя. В Dedicated Server PIE подтверждены появление, обновление после ранения и очистка при выходе.

При пустой текущей роли живой состав использует назначенную роль развёртывания. Отображение штатной иконки через этот путь подтверждено в Dedicated Server PIE.

Панели состава показывают заполненность из шести и итоги ALIVE, WOUNDED и DEAD. Итоги по живому ранению проверены в Dedicated Server PIE.

## Editable-source quality standard

Audit all mod-owned editable assets and sources using SwagaCup_CodeQuality_Audit.md. Keep execution left to right, use consistent spacing and group data near its consumers. Verify references before deleting nodes or changing public names. Preserve parent calls, event order, lifecycle, widget bindings, and replication conditions. Keep widget hierarchies and categories descriptive. Update generators alongside maintained layouts.

Use saved Blueprint Comment boxes for meaningful blocks, with descriptive English titles and clean, non-overlapping bounds. Palette in sRGB: lifecycle #245A86, authority #825024, replication #65448D, data #286449, UI #266A70, settings #846820, cleanup #843D46, utilities #515963.

Before edits, verify backups and stop PIE. For changed Blueprints, compile, save, inspect persisted layout and colors, export the current graph and run relevant regressions. The final gate includes the project-wide review, SDK validation, Dedicated Server PIE and Windows/WindowsServer Cooking after the last change.

## Broadcast geometry and native statistics

The approved 768 x 432 inner viewport is the reference at 100% HUD scale. These rectangles describe proportions, with actual pixels derived through the native DPI curve.

| Module | X | Y | Width | Height |
|---|---:|---:|---:|---:|
| Match scoreboard | 196 | 9 | 375 | 42 |
| Antenna | 281 | 54 | 206 | 28 |
| Killfeed row | 9 | 57 | 170 | 17 |
| Left roster | 9 | 265 | 219 | 157 |
| Right roster | 539 | 265 | 219 | 157 |
| HUD SETTINGS | 625 | 9 | 133 | 24 |

Use absolute reference defaults and scale each module once. Antenna moves temporarily during staging. Native statistics temporarily suppress only Antenna and the two rosters, using actual local widget visibility. Hidden modules continue to receive authorized updates and restore according to saved preferences. The native Tab binding stays in place.
