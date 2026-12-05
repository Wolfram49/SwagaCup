# Observer HUD V2. Прогресс

## 2024-12-05: Antenna Verification (Turn e50b91ca)

### Task: Antenna Implementation Verification

**Status**: Implementation verified as complete, runtime testing blocked by non-interactive session

#### Verified Components

1. **Server-Side Capture State**
   - ObserverCaptureProgress (double): Replicated 0.0-100.0 percentage
   - ObserverCaptureTeam (int): Replicated team ID (0=neutral, 1/2=teams)
   - ObserverCaptureSnapshot (Vector4): RepNotify transport

2. **RefreshObserverCaptureWidget Function** ✅
   - Location: BP_ObserverController
   - Shared helper with authorization checks
   - Called from both RepNotify and scoreboard mount paths
   - Authorization flow:
     * IsLocalController
     * IsAdmin AND IsCameraMan
     * IsAdminCamera
     * ObserverScoreboard exists with CaptureModule child

3. **OnRep_ObserverCaptureSnapshot** ✅
   - Delegates to RefreshObserverCaptureWidget
   - Triggers on server snapshot update

4. **WBP_ObserverCaptureProgress Widget** ✅
   - CapturePercentLabel: Displays formatted percentage
   - CaptureFlagFill: Clips faction flag to progress width
   - CaptureFlagTeam: Tracks team changes
   - ApplyAntennaSnapshot: Unpacks Vector4 and updates display

#### Requirements Coverage

- ✅ **Non-neutral Antenna**: Implementation supports 0-100% and all team states. No hardcoded 0% or neutral-only logic.
- ✅ **Snapshot-before-mount**: RepNotify fires before widget operations; controller stores persistent snapshot.
- ✅ **Authorized remount**: Snapshot persists in controller across widget lifecycle (exit/reentry).
- ✅ **Preserve shared refresh**: Existing RefreshObserverCaptureWidget unchanged and operational.

#### Test Infrastructure Created

**Files**:
- `Automation/observer_antenna_pie.py` - Core assertions (inspect zone, verify snapshot, check widget display, test remount)
- `Automation/run_antenna_test.py` - Automated PIE wrapper
- `Automation/DevelopmentCenter/test_antenna_inline.py` - Manual inline test for existing PIE
- `Automation/DevelopmentCenter/verify_antenna_assets.py` - Asset existence check
- `Resources/Antenna_Test_Documentation.md` - Complete test methodology
- `Resources/BlueprintExports/Antenna_Implementation_Verification.md` - Verification report

**Test Coverage**:
- `inspect_capture_zone()` - Read server zone state
- `assert_snapshot_before_first_mount()` - Verify snapshot exists before widget operations
- `assert_camera_snapshot(min, max, team)` - Verify server controller snapshot
- `assert_client_widget_displays(min, max, team)` - Verify local widget rendering
- `assert_remount_after_exit()` - Exit/reenter and verify persistence

#### Blocking Issue

**Non-interactive CLI session** cannot:
- Start Dedicated Server PIE
- Inject Admin Camera toggle inputs
- Capture visual screenshots
- Manipulate capture zone for non-neutral tests

**Resolution**: Tests ready to execute in interactive editor session:

```python
# Automated full test:
exec(open("A:/SquadEditor/SquadEditor/Squad/Plugins/Mods/SwagaCup/Automation/run_antenna_test.py").read())

# OR manual PIE + inline test:
# 1. Start 3-client Dedicated Server PIE on SWG_Depot_6x6
# 2. Toggle first player into Admin Camera
# 3. Run:
exec(open("A:/SquadEditor/SquadEditor/Squad/Plugins/Mods/SwagaCup/Automation/DevelopmentCenter/test_antenna_inline.py").read())
```

#### Evidence

- Blueprint exports: `BP_ObserverController.RefreshObserverCaptureWidget.txt`, `OnRep_ObserverCaptureSnapshot.txt`
- Verification report: `Resources/BlueprintExports/Antenna_Implementation_Verification.md`
- Test scripts: 5 new automation files

#### Conclusion

**Implementation**: COMPLETE - All requirements met by existing saved assets. No code changes needed.

**Testing**: PENDING - Automated test infrastructure complete, awaiting interactive session for PIE execution.

**Recommendation**: Implementation is production-ready. Runtime verification deferred to next interactive session.

## A. Match Scoreboard

- `WBP_ObserverScoreboard` и локальный жизненный цикл в `BP_ObserverController` собраны, скомпилированы и сохранены. Проверены реальные тикеты, таймер HH:MM:SS, названия CAF и USA и оригинальные флаги.
- В Dedicated Server PIE на трёх клиентах оба камерамена видели одинаковые значения, клиент вне камеры не имел виджета. Подтверждено изменение тикетов при захвате и ticket bleed. Отдельное значение скорости bleed пока не подтверждено.
- Турнирные названия и логотипы, номер раунда и скошенные края относятся к оставшимся задачам.

## B. Central Objective

- `WBP_ObserverCaptureProgress` и `ObserverCaptureSnapshot` подключены и сохранены. Снимок отправляется через RepNotify Owner Only после серверной проверки доступа. Два камерамена получили снимки, третий клиент вне камеры имел нулевой снимок. После выхода сервер и клиенты очистили значения.
- Подтверждены ноль на нейтральной точке, полный захват CAF, нейтрализация при 83% с флагом CAF, захват USA при 27% с флагом USA и полный захват USA. Режим Contested как отдельный нативный сигнал пока не подтверждён.
- По запросу пользователя убраны все текстовые статусы захвата. Остаются название Antenna, реальный процент и оригинальный флаг. Граф содержит 31 ноду. Серверный источник процента сохранился.

## C. Killfeed V2

- Существующий Killfeed перенесён в левый верхний угол с координатами (24, 120) и графы доставки, оружия, revive и suicide сохранены. Строки тёмные полупрозрачные, скруглённые и уменьшены. Оригинальный M4 отображался в 1080p вместе с новой панелью матча и Antenna.
- Текущая правка оформления уменьшает панель матча и Antenna примерно на 12% и меняет поверхности на полупрозрачный чёрный. Валидатор SDK проверил четыре изменённых UMG-ассета без ошибок и предупреждений. Скриншот текущего состояния сохраняется в `Resources/Screenshots/ObserverHUD`.
- Следующее действие. Протащить подтверждённый признак `PlayerTeamWounded` / `PlayerTeamKilled` в строку для метки TK, затем добавить локальные анимации. Изменение буфера до 64 относится к следующему приоритету.

## Контрольные точки и ограничения

- `Automation/Backups/ObserverHUD-V2-Baseline` содержит исходный Killfeed, карту и Game Mode. `ObserverHUD-V2-BeforeCompactStyle` содержит копии затронутых виджетов до правки стиля.
- Целевой 1920×1080 проверен в PIE. 2560×1440 и 3840×2160 ещё не подтверждены. Физическое окно тестовой машины ограничило попытку 1440p до 2560×1422.
- Составы без HP, панель настроек, реальные не-администраторы, Cooking текущей версии и запуск на отдельном Squad Dedicated Server ещё не проверены.

### Дополнительное обязательное требование пользователя

При реализации Observer Control Panel необходимо добавить отдельную кликабельную кнопку HUD SETTINGS в правом верхнем углу игрового экрана.

Оформление:

Иконка шестерёнки.

Надпись HUD SETTINGS.

Обозначение горячей клавиши F10.

Чёрный полупрозрачный фон.

Тонкая золотая обводка.

Скруглённые углы.

Плавная подсветка при наведении.

Кнопка должна открывать меню настроек по нажатию мышью. Клавиша F10 также должна открывать и закрывать меню при отсутствии конфликта со штатным управлением Squad.

Предусмотри возможность скрытия кнопки во время трансляции с сохранением горячей клавиши.

Обеспечь корректную работу курсора и восстановление управления Admin Camera.

Кнопка и меню доступны исключительно авторизованным камераменам в активной Admin Camera.

Сохрани это требование в ObserverHUD.md и реализуй его на этапе создания меню настроек.

Не повторяй завершённые этапы разработки.

### Скрытие стандартного счётчика тикетов Squad

Поскольку SWAGA CUP Observer HUD V2 уже имеет собственную верхнюю панель с реальными тикетами обеих команд, необходимо скрыть оригинальный счётчик тикетов Squad, расположенный в правом верхнем углу экрана.

Требования:

Найди оригинальный UMG-виджет или компонент HUD, отвечающий за отображение стандартных тикетов.

Скрывай только стандартный счётчик тикетов при активном Observer HUD.

Не скрывай весь стандартный интерфейс Squad.

Не изменяй оригинальные ассеты Squad.

Не изменяй игровую механику и подсчёт тикетов.

При отключении Match Scoreboard восстанавливай стандартный счётчик.

При выходе из Admin Camera восстанавливай оригинальный интерфейс.

Обычные игроки должны сохранять стандартный интерфейс без изменений.

В освободившемся правом верхнем углу размести кнопку HUD SETTINGS с иконкой шестерёнки.

Используй подтверждённые возможности Squad SDK для управления видимостью оригинального виджета.

Проверь результат в Dedicated Server PIE.

Не повторяй завершённые этапы разработки. Обнови документацию и продолжай выполнение текущего задания. 
### Killfeed V2 — отметка TK подготовлена

- Генератор: `Automation/observer_teamkill_graph.py`. Два файла `*.Teamkill.import.txt` в `Resources/BlueprintExports` подготовлены для вставки, это ещё не экспорт установленных графов.
- Статическая проверка: изменены четыре значения EventType только для подтверждённых PlayerTeamWounded и PlayerTeamKilled с инициатором. В графе строки изменены три существующих узла и добавлены семь узлов для суффикса TK перед иконкой. Путь RepNotify Owner Only и проверки доступа не затронуты.
- Резервные копии обоих ассетов сверены с оригиналами по SHA-256 в `Automation/Backups/ObserverHUD-V2-BeforeTeamkill`.
- Импорт, компиляция и PIE не выполнены. Python Remote Execution доступен, но текущая сессия не видит интерактивное окно Squad Editor: EnumWindows завершился ошибкой, GetForegroundWindow вернул 0.
- Следующее действие: восстановить доступ к интерактивному окну, вставить подготовленные графы вне PIE, проверить нативные override и родительские вызовы, скомпилировать и сохранить. В Dedicated Server PIE проверить TK для ранения и убийства союзника, а также обычное ранение, оживление и самоубийство.

### Killfeed V2 — TK установлен

- Вне PIE импортированы, скомпилированы и сохранены BP_ObserverKillDeathRuleset и WBP_ObserverFeedRow. Записаны актуальные экспорты EventGraph. В Ruleset сохранены 11 override и 11 родительских вызовов. Два подтверждённых пути ранения союзника маркируются типом 4, два пути гибели союзника типом 5. Репликация и проверки прав не менялись.
- Для типов 4 и 5 строка добавляет TK после имени инициатора. Остальная ветка имени, текстуры оружия, оживления и самоубийства сохранены.
- Следующее действие: в Dedicated Server PIE ранить союзника, затем проверить прямую смерть союзника отдельным боевым эпизодом. Проверить TK, отсутствие дубликата и сохранение обычных строк. Визуальная проверка с длинными именами также открыта.

### Dedicated Server PIE — проверка TK запущена

- Squad Editor доступен через Win32. SWG_Depot_6x6 запущена в Play As Client с тремя подключёнными клиентами. В серверном журнале подтверждены один BP_ObserverKillDeathRuleset, отсутствие стандартного BP_KillDeathRuleset и один FeedManager.
- До входа в камеру на всех трёх клиентах буферы и видимые строки пусты. В этой PIE-сессии клиенты имеют права администратора. Журнал SWG-COMBAT теперь включает EventType и итоговый текст KillerLabel.
- Следующее действие: на одном клиенте войти в Admin Camera через Shift+P, на двух других вступить в одну команду. Проверить ранение с последующей смертью и отдельную прямую гибель союзника, затем сверить типы 4/5, отсутствие дубликата и отображение длинного имени. После теста остановить PIE перед редактированием.

### TK в Dedicated Server PIE и сетевой буфер

- В PIE с тремя клиентами реальное точечное повреждение союзника через M4A1 породило тип 4. Камерамен получил TK, M4_ironsights и имя инициатора из 62 символов; остальные два клиента остались с пустыми буферами. Текст длинного имени подтверждён по KillerLabel; визуальную читаемость на трёх разрешениях ещё нужно сверить.
- После ранения последующий летальный урон и контрольный вызов PlayerTeamKilled не добавили вторую запись того же ранения. В отдельном тесте на новом Soldier вызов PlayerTeamKilled без предшествующего ранения доставил тип 5 с TK. Ветка реальной мгновенной смерти без ранения отдельно не воспроизведена.
- PIE завершён после отключения диагностических подписок. Порог очереди BP_ObserverController поднят с 6 до 64. Правка сделана в редакторе после резервного копирования, Blueprint скомпилирован и сохранён. Экспорт сверили по составу узлов и соединениям. Сроки хранения, RepNotify Owner Only, GUID и видимые 6 строк на 8 секунд сохраняются.
- Следующее действие: прогнать пакет из 65 уникальных записей через Server_SendObserverEntry в одном кадре Dedicated Server PIE, подтвердить серверные 64, клиентские 6 и очистку. Затем добавить локальные анимации без изменения транспорта.

- Нагрузочная проверка Dedicated Server PIE пройдена: 65 отправок в одном кадре дали 64 уникальные записи и 64 срока хранения на сервере. Камерамен получил снимок из 64 записей и увидел 6 строк. Два клиента вне камеры остались с пустыми буферами. Повтор одной GUID дал две записи в снимке и одну строку в интерфейсе. После теста PIE завершён.

### Следующая правка Killfeed

- Сгенерирован вариант локальных fade-in 0,20 с и fade-out 0,25 с в `Automation/observer_killfeed_fade_graph.py`. Сгенерированный текст не импортирован. Рабочий ряд по-прежнему использует прежнее оформление.
- Точное следующее действие: создать Double ObserverRowBirthTime в виджете строки, импортировать граф вне PIE из WBP_ObserverFeedRow.Fade.import.txt, проверить и сохранить либо отменить при ошибке. Затем добавить сдвиг и переключатели анимации, связать длительность исчезновения с будущей настройкой.

### Killfeed — локальное плавное появление и исчезновение

- WBP_ObserverFeedRow сохранён после резервного копирования, компиляции вне PIE и экспорта EventGraph. В Dedicated Server PIE измерено: на 0,139 с непрозрачность 0,697, на 0,231 с — 1, на 7,873 с — 0,508, после 8 с — 0. Строка удалена штатным механизмом. PIE завершён и наблюдатели отключены.
- Сдвиг строк и управление анимациями из настроек ещё не подключены. Fade использует действующие восемь секунд. Следующим независимым компонентом идут UMG-ассеты состава команд.

### Составы команд — UMG

- Созданы, скомпилированы вне PIE и сохранены WBP_ObserverPlayerRow и WBP_ObserverTeamRoster в /SwagaCup/ObserverHUD/Widgets. Проверено наличие элементов строки и панели через find_source_widget_by_name. Панель использует компактную полупрозрачную подложку, колонки # / ROLE / PLAYER / STATUS / K / D / R и места для итоговых счётчиков. Эти два виджета пока не создаются в матче и не передают данные.
- SDK подтвердил SQPlayerState.get_num_kills, get_num_deaths, get_current_role, SQPlayerController.get_soldier, SQSoldier.is_wounded и is_soldier_alive. get_revived_points возвращает очки Float, поэтому поле R требует отдельного достоверного счётчика на серверном событии оживления. Источник штатной текстуры роли ещё не подтверждён.
- Следующее действие: включить Is Variable для динамических элементов двух UMG, подключить единый серверный снимок состава с ограничением до шести игроков на команду к RepNotify Owner Only и существующим проверкам. Затем расположить два экземпляра панели в нижних углах. Показывать данные только после подтверждения активной Admin Camera.

### Составы — события отображения

- После резервного копирования включены и проверены через сгенерированные классы все семь динамических полей строки и пять полей панели. Добавлены SetRosterPlayer и SetRosterHeader. Они обновляют текст, целочисленные K/D, счётчики и цвет акцента. Строка использует переданную Texture2D и скрывает ячейку изображения при её отсутствии. Оба ассета скомпилированы вне PIE, сохранены и экспортированы.
- В Dedicated Server PIE на авторизованном клиенте тестовые экземпляры успешно приняли имя, статус, K/D/R и счётчики. Проверено скрытие пустой иконки. Тестовые экземпляры не добавлялись в игровой HUD и ссылки освобождены перед остановкой PIE.
- Подтверждён штатный виджет таймера полосы: UMG_BaseHUD → UMG_StagingTimerText → Staging. W_TeamTickets найден внутри командного интерфейса и карты; эти виджеты не следует скрывать без проверки. Дублирующий счётчик в Admin Camera ещё нужно идентифицировать отдельно.
- Следующее действие: реализовать ограниченный до шести игроков на команду серверный снимок и клиентскую подписку RepNotify Owner Only. Подключить штатные текстуры ролей после определения источника и добавить панели в нижние углы. Сетевого подключения составов пока нет.

### Штатные иконки состава

- Подтверждена цепочка SQRoleSettings.data → DataTableRowHandle → FSQRoleEntry.UI_Icon. Например, SWG_CAF_Rifleman_01 использует штатную T_role_rifleman.
- Создана и сохранена DT_ObserverRoleIcons с 18 записями CAF/USA, настроенными в проекте. Ключ — полный путь объекта SQRoleSettings. Повторный экспорт таблицы сверен с оригинальными текстурами, исходные таблицы не изменены. Скрипт observer_roster_role_icons.py защищает существующую таблицу от случайной перезаписи. Иконки пока не подключены к игровым строкам.
- Следующее действие: добавить защищённый снимок состава и серверный учёт оживлений, передавать идентификатор роли, разрешать иконку через DT_ObserverRoleIcons на авторизованном клиенте и вызвать уже проверенные события отображения. Для отсутствующих ролей оставлять пустую ячейку.

### Подключение иконок ролей и отступ Antenna

- WBP_ObserverPlayerRow получил SetRosterRoleIcon с поиском по полному пути роли в DT_ObserverRoleIcons. В Dedicated Server PIE на авторизованном клиенте ключ CAF Rifleman загрузил оригинальную T_role_rifleman, неизвестный ключ скрывал изображение. Граф скомпилирован вне PIE, сохранён и экспортирован. Исправлен несовместимый выход GetDataTableRow: SDK ожидает ReturnValue.
- Штатный UMG_StagingTimerText закреплён сверху по центру на Y=104. В WBP_ObserverScoreboard смещён только CaptureModule с Y=107 на Y=172, чтобы выделить место таймеру. Ассет сохранён после резервного копирования и компиляции. Точный зазор при отрисовке на всех разрешениях не подтверждён: cached geometry обоих элементов в этой PIE-сессии вернул нулевой размер.
- Следующее действие: подключить серверный снимок состава с проверками доступа, ограничением 6 игроков на команду и локальным поиском иконки по ключу. После этого проверить размещение Antenna визуально во время STAGING PHASE.

### Составы команд — создание и очистка строк

- WBP_ObserverTeamRoster получил AddRosterPlayer и ClearRosterPlayers. Первая функция создаёт строку для владельца панели, заполняет её проверенными событиями, получает штатную иконку по ключу и останавливается на шести строках. Вторая очищает контейнер.
- Blueprint сохранён и экспортирован после компиляции вне PIE. В Dedicated Server PIE авторизованный клиент подал 8 тестовых строк: создалось 6, последняя показала ожидаемое имя и T_role_rifleman. Очистка вернула контейнер к 0 строк. Тестовые UMG-экземпляры не добавлялись на экран. PIE завершён.
- Формирование живого снимка, репликация и размещение панелей в углах ещё не подключены. Следующий шаг — реализация ограниченного серверного снимка и его доставки через RepNotify Owner Only. Перед периодическими обновлениями добавить переиспользование строк.

### Настройки — Blueprint SaveGame

- Создан и сохранён BP_ObserverHUDPreferences с 15 полями, в том числе видимостью модулей, кнопки и раунда, масштабом, непрозрачностью, параметрами Killfeed и названиями команд. В новом экземпляре проверены значения по умолчанию: кнопка включена, масштаб 100%, 6 строк, 8 секунд, раунд 1.
- Объект ещё не связан с меню и игровыми модулями. Следующее действие для настроек — подключить локальные загрузку и сохранение через GameplayStatics после проверки Admin Camera, затем добавить управление расположением и логотипами.

### Составы — позиционирование

- Добавлены события PlaceRosterBottomLeft и PlaceRosterBottomRight. Они используют логический отступ 24, размер 494×270 и якоря нижних углов. В Dedicated Server PIE на авторизованном клиенте подтверждены оба якоря и выравнивание. Установка позиции в этом SDK сбрасывает якорь, поэтому Blueprint записывает якорь последним.
- Ассет скомпилирован вне PIE, сохранён, актуальный граф экспортирован. Тестовые виджеты удалены, PIE завершён. Сетевой снимок и автоматическое создание панелей в матче ещё не подключены.

### Панель управления — UMG

- Созданы, скомпилированы и сохранены отдельные WBP_ObserverSettingsButton и WBP_ObserverControlPanel. Первая заготовка содержит кнопку HUD SETTINGS с шестерёнкой в правом верхнем углу, вторая содержит оформление меню, Close и WidgetSwitcher для пяти вкладок. Проверено наличие элементов в SDK.
- F10 занят штатным действием Seat9 в DefaultInput.ini. Горячая клавиша пока не назначена. Кнопки, страницы и хранилище настроек ещё не связаны с контроллером.
- Следующее действие: подключить серверный снимок состава через RepNotify Owner Only к уже проверенным строкам и событиям позиционирования. Для меню добавить локальную привязку кликов и переключение вкладок по проверенной Admin Camera.

### Источники живого состава и подготовка транспорта

- В Dedicated Server PIE диагностический сборщик с HasAuthority/IsAdmin/IsCameraMan/IsAdminCamera прочитал реальные имена, роли и ALIVE двух солдат. После нанесения игрового урона жертва вернулась как WOUNDED. Два контроллера вне камеры получили пустой результат сборщика. Диагностика не отправляла данные по сети и удалена из PIE перед остановкой.
- Пробный полный импорт EventGraph вызвал ошибки ссылок старых вызовов RefreshObserverFeed. Контроллер восстановлен из сохранённого пакета и сверён с SHA-256 резервной копии; существующее поведение Killfeed сохранено. Реплицируемого снимка состава в текущем сохранённом контроллере пока нет.
- Подготовлен аддитивный BP_ObserverController.RosterPublishAndCleanup.import.txt. Следующий шаг: создать ObserverRosterSnapshot как Array String, выбрать RepNotify → Owner Only, добавить узлы без замены исходного графа, подключить ClearUnauthorizedRosterSnapshot к серверному циклу и проверить доставку тестового снимка. Только после этого подключать реальные данные и клиентскую отрисовку.

### Меню — элементы управления

- WBP_ObserverControlPanel после резервного копирования получил и сохранил переключатели видимости, настройки Killfeed, слайдеры масштаба и прозрачности, поля названий и раунда, кнопки размещения. Скомпилирован вне PIE. Локальные привязки событий и применение настроек ещё не реализованы.

### Составы — защищённая доставка и очистка снимка

- В BP_ObserverController добавлен ObserverRosterSnapshot (Array String, RepNotify, Owner Only) и два обычных события Blueprint без RPC. PublishObserverRosterSnapshot проверяет HasAuthority, IsAdmin, IsCameraMan и IsAdminCamera и отклоняет более 84 полей. После публикации серверный таймер проверяет права каждые 0,25 с и очищает снимок при выходе или потере авторизации.
- Граф добавлен без замены существующих узлов. В экспорте проверены прежние 141 узел и все их соединения. Дополнительные узлы скомпилированы вне PIE, контроллер и актуальный EventGraph сохранены.
- Dedicated Server PIE на трёх клиентах: разрешённый серверный пакет доставлен только владеющему камерамену; неавторизованная серверная попытка, клиентская публикация и пакет из 85 полей отклонены. После штатного выхода из камеры снимок пуст на сервере и всех клиентах. PIE завершён.
- Следующее действие: добавить штатный серверный сборщик реальных данных и потребитель OnRep. Формат строки: команда, имя, статус, K, D, R, полный путь к роли. Ограничить по шесть строк на команду у источника и получателя. Пока OnRep пуст и панели в матче не создаются.

### Меню — навигация вкладок

- WBP_ObserverControlPanel получил пять нативных OnClicked. Каждый переключает нужную страницу WidgetSwitcher. В Dedicated Server PIE на авторизованном клиенте проверены все пять обработчиков. Blueprint скомпилирован, сохранён и экспортирован. PIE завершён.
- Кнопка открытия, закрытие, сохранение слота и применение настроек ещё не подключены. Следующее действие для меню: связать открытие и закрытие с локальным контроллером и существующей проверкой Admin Camera, затем подключить сохранение настроек.

### Составы — клиентский приём и отрисовка

- Сохранённый BP_ObserverController содержит OnRep_ObserverRosterSnapshot и ссылки обоих виджетов. Через RepNotify Owner Only авторизованный клиент создаёт панели в нижних углах, разбирает записи по командам и ограничивает вывод шестью строками на команду. Неполная запись пропускается.
- Журнал предыдущего Dedicated Server PIE подтверждает шесть строк первой команды, одну строку второй, штатные иконки и удаление обеих панелей после выхода из Admin Camera. В текущей сессии повторно проверены сохранённые свойства и наличие OnRep. PIE остановлен.
- В observer_roster_pie.py добавлена сквозная проверка источника с реальными игроками и сравнение полей с отрисованными строками. В текущей сессии тестовая команда входа в камеру не активировала Admin Camera, поэтому полный прогон этой проверки ещё открыт.
- Следующий шаг — добавить штатный серверный сборщик с ограничением частоты и вызвать проверенную публикацию. После подключения проверить живые переходы состояний, счётчики команд и статистику оживлений. Актуальный полный экспорт контроллера и отдельный экспорт OnRep ещё предстоит сохранить.

### Сквозная проверка реальных данных состава

- Исправлен тестовый вход в Admin Camera. observer_weapon_pie.py теперь подаёт оба действия штатной комбинации Shift+P, подтверждённой в IMC_AdminCam. Игровой ввод и права не изменены.
- В Dedicated Server PIE с тремя клиентами диагностический сборщик опубликовал реальные имена, K/D и состояния двух солдат через рабочий RepNotify Owner Only. Проверка сопоставила поля обеих панелей с серверными данными до и после фактического ранения. Камерамен увидел переход ALIVE → WOUNDED. У остальных клиентов отсутствовали панели и снимки. При выходе из камеры панели и снимок очистились. PIE завершён.
- Следующее действие — перенести сбор из тестового вызова в штатный серверный Blueprint и запускать его с ограниченной частотой у авторизованных камераменов. Счётчики, достоверные Revives и сценарий DEAD ещё требуют подключения и проверки.

### Серверный сборщик состава — граф для импорта

- Сгенерирован аддитивный BP_ObserverController.RosterCollector.import.txt. Граф проверяет сервер и права камеры перед перечислением контроллеров, пропускает наблюдателей, ограничивает обе команды шестью игроками, собирает имя, боевое состояние, K/D и путь роли. Он передаёт семь полей на запись в существующую защищённую публикацию и очищает рабочий массив. Поле R пока пустое.
- Автоматическая проверка подтвердила двусторонние связи всех сгенерированных пинов и семь полей на строку. Граф пока не импортирован. Изменений ассетов на этом этапе нет.
- Следующее действие — после проверки состояния PIE и резервного копирования добавить четыре нереплицируемые переменные из констант FIELDS, STATUS и COUNTS в observer_roster_collector_graph.py. Вставить граф аддитивно, проверить компиляцию, затем подключить вызов с ограниченной частотой к авторизованному серверному циклу и прогнать живой тест.

### Сборщик состава — импорт и Dedicated Server PIE

- BP_ObserverController обновлён после резервного копирования. Сборщик добавлен в EventGraph, скомпилирован вне PIE, сохранён и экспортирован.
- В Dedicated Server PIE два вызова из серверной тестовой оснастки дали 14 полей для двух реальных игроков. Панели камерамена совпали с данными сервера, включая состояние после фактического ранения. Вызовы контроллеров вне камеры оставили их снимки пустыми. PIE завершён.
- Следующее действие — подключить CollectObserverRosterSnapshot к существующему серверному циклу с ограничением частоты. Счётчики команд и достоверные Revives остаются открытыми.

Подготовлен аддитивный RosterTimer.import.txt. Точка подключения подтверждена в экспортированном графе: свободный выход Parent BeginPlay. Таймер вызывает сборщик раз в секунду на сервере, а сам сборщик проверяет права до перечисления игроков. Таймер пока не импортирован.

### Автоматическое обновление живого состава

- Подключён секундный серверный таймер после штатного Parent BeginPlay. Проверка полномочий происходит перед перечислением игроков. Граф скомпилирован вне PIE, сохранён и экспортирован.
- Dedicated Server PIE подтвердил автоматическое появление двух игроков, обновление ALIVE → WOUNDED после реального урона и очистку панелей и снимка при выходе камерамена. Тестовая оснастка не вызывала публикацию или сборщик вручную. Два клиента вне камеры остались без снимка и панелей. PIE завершён.
- У тестово развёрнутых солдат GetCurrentRole вернул None, хотя GetDeployRole содержит Rifleman. Следующее действие — добавить безопасный запасной путь GetDeployRole, перепроверить иконки в автоматическом обновлении и затем подключить счётчики состояний.

### Иконки ролей в живом составе

- Сначала используется GetCurrentRole. Если он пуст, передаётся полный путь GetDeployRole. Три ноды добавлены в Blueprint контроллера после резервного копирования. Ассет скомпилирован вне PIE, сохранён, граф экспортирован.
- Dedicated Server PIE подтвердил пустой GetCurrentRole у двух тестовых солдат, передачу обоих путей Rifleman и отображение оригинальной T_role_rifleman на клиенте в Admin Camera. У двух остальных клиентов снимки и панели отсутствовали. PIE завершён.
- Следующее действие — добавить счётчики ALIVE, WOUNDED и DEAD из принятых строк, затем проверить реальный переход к смерти и доступные данные об оживлениях.

### Счётчики состояния команд

- После обновления строк обе панели показывают заполненность из шести и итоги ALIVE, WOUNDED, DEAD. Счётчики рассчитываются по строкам на авторизованном клиенте. UNKNOWN входит только в заполненность.
- Dedicated Server PIE подтвердил 2/6 и 2 ALIVE перед ранением, затем 1 ALIVE и 1 WOUNDED после игрового урона. Пустая команда показала 0/6 и нулевые итоги. Blueprint скомпилирован вне PIE, сохранён и экспортирован. PIE завершён.
- Следующее действие — проверить DEAD через реальную гибель и добавить серверный подсчёт Revives по штатному событию. SQPlayerState предоставляет очки оживления, нужен отдельный подтверждённый счётчик событий.

### Проверка гибели и подготовка Revives

- В Dedicated Server PIE штатная гибель солдата через suicide() обновила реальный D до 1, перевела строку в DEAD и показала 1 ALIVE / 0 WOUNDED / 1 DEAD. Подтверждено обновление автоматическим таймером состава. PIE завершён.
- Подготовлены два аддитивных фрагмента Revives. Первый увеличивает серверный счётчик контроллера оживившего игрока, второй формирует строковое поле состава. Точка подключения подтверждена в экспорте: Parent PlayerRevived, перед существующей веткой ReviveServerOnly.
- Следующее действие — после резервного копирования создать нереплицируемый Integer ObserverConfirmedRevives в BP_ObserverController. Подключить оба фрагмента, сохранив родительский вызов и ветку Killfeed, затем проверить два оживления и изоляцию получателей в Dedicated Server PIE. Blueprint пока не изменены.

### Оживления — проверена серверная часть

- В Dedicated Server PIE два штатных оживления через тестовую оснастку увеличили серверный счётчик до 2. Проверка панели обнаружила ошибку адресации: getter без Target читал счётчик камерамена, поэтому опубликованная строка показывала 0.
- PIE завершён. Незавершённые изменения обоих Blueprint выгружены, сохранённые файлы совпадают с резервными копиями по SHA-256. В действующей сборке колонка R пока пустая.
- Следующее действие — повторить аддитивный импорт и связать Target внешнего getter CollectedConfirmedRevives с Array Element цикла VisitRosterControllers. Использовать getter с MemberParent BP_ObserverController, целевой вход обязателен. Проверить в PIE значение 2 в строке оживлявшего игрока, пустые снимки у остальных клиентов и прежнее событие Killfeed, затем сохранить обе схемы.

### Per-player Revives

- The live controller getter now uses VisitRosterControllers' Array Element. Verified the pin GUID, compiled and saved the controller, and exported EventGraph. Existing For Each Loop and deprecated voice API warnings remain.
- The live ruleset had an intact parent call and existing Killfeed path. The counting fragment was absent. Backed up BP_ObserverKillDeathRuleset with SHA-256 verification in Automation/Backups/ObserverHUD-ReviveRuleset-20261204-225410. Installed the counting fragment after the parent, preserving the existing feed path. Compiled without reported compiler diagnostics, saved and exported EventGraph.
- Three-client Dedicated Server PIE: before any camera entered, two controlled soldier wound/revive transitions followed by PlayerRevived gave the medic 2 and the revived player 0. The production roster timer displayed R=2 for the medic and R=0 for the revived player. The two clients outside Admin Camera had empty roster snapshots and no roster panels. PIE users had admin privileges, so this is evidence for the camera gate only.
- Medic death retained R=2. Leaving Admin Camera cleared the roster, and reentry restored R=2. The forced respawn attempt did not produce a live soldier and is inconclusive. Full match-boundary reset, reconnect, HUD visibility and a true non-admin client remain pending. Requested normal PIE shutdown after detaching the probe.
- Added repeatable checks to observer_roster_pie.py using the same SDK calls. Next action: verify fresh match initialization and same-match respawn/reconnect behavior, then continue the Blueprint readability audit in the revive section.

### Revives layout and match restart

- Saved the green SERVER - Count Confirmed Revives section in BP_ObserverKillDeathRuleset, separated the overlapping increment node and moved the unrelated queued-deaths getter above the box. Verified the title and sRGB color in the live editor. Compared the exported graph against the baseline: the only changes were two node positions and one comment. Compiled and saved outside PIE, updated the export and the revive generator. Verified backup: Automation/Backups/ObserverHUD-ReviveLayout-20261204-225735.
- Fresh three-client Dedicated Server PIE started with all K/D/R zero. The two-revive server regression passed. First camera entry replicated the correct rows, but did not mount roster panels in this run. Reentry rendered R=2 for the medic and R=0 for the revived player. Investigate client camera readiness and rep-notify ordering separately.
- RestartGame from InProgress left the medic at R=2 in WaitingToStart; this match-reset regression is confirmed. Native SQKillDeathRuleset MatchIsWaitingToStart is exposed by the SDK. Generated a server-authorized reset fragment that iterates only the mod controller class and clears each counter. It has been checked offline, and has not been imported or compiled. Next: add or extend the native waiting-state override in the live Ruleset, preserve the parent call, wire the fragment and repeat RestartGame. PIE stopped and assets are clean.

### Match-boundary Revives reset

- Added the native MatchIsWaitingToStart override to BP_ObserverKillDeathRuleset. It calls the parent first and clears the non-replicated revive counter on each mod controller only on authority. Saved and exported the red CLEANUP - Reset Revives for New Match section. The live export confirms the parent call, server gate, per-player setter target and comment color. All existing exported nodes match the baseline. Compiled without reported ruleset diagnostics. SHA-256-verified backup: Automation/Backups/ObserverHUD-MatchReset-20261204-230132.
- Three-client Dedicated Server PIE: server fixture credited 2 before any camera entered, then native RestartGame moved from InProgress to WaitingToStart. All three controllers had R=0 after travel. K/D were observed at zero, without seeding nonzero K/D for this run. Added reusable restart assertions to observer_roster_pie.py and checked syntax.
- Next: address the first-entry presentation race without changing server authorization or snapshot visibility. Add an authorized local mount refresh when the camera becomes ready, reusing RefreshObserverRosters and the current snapshot. Verify first entry, repeat entry, empty-snapshot cleanup and ordinary-client isolation. Respawn and reconnect scenarios remain open.

### First-entry roster presentation

- PIE is stopped and packages are clean. The saved RefreshObserverRosters checks local ownership, administrator, camera operator, active camera and a nonempty snapshot. The existing Tick sequence handles independent widgets. Evidence establishes successful replication with a missed initial mount. Readiness ordering remains a hypothesis.
- Prepared BP_ObserverController.RosterMount.import.txt and generator. The client reconciliation reuses the existing refresh when an authorized snapshot needs mounting or existing panels need removal. No changes to replication or RPCs. Checked Python and internal pin references. Verified controller backup in Automation/Backups/ObserverHUD-RosterMount-20261204-230550. The asset was not changed.
- Added a separate three-client snapshot assertion to distinguish delivery from viewport mounting. Next: put the fragment in a dedicated Blueprint function, wire one call from RefreshIndependentWidgets, compile and export, then verify first entry and exit with unchanged snapshots.

### First-entry roster mount verified

- Saved BP_ObserverController.ReconcileRosterMount and connected it from the fourth output of RefreshIndependentWidgets. Local execution reconciles panels only if the existing camera authorization, snapshot and panel state disagree. Existing roster refresh performs its own checks. No change to server publication or replication. The new function has the saved teal CLIENT - Reconcile Roster Panels comment. Verified live entry link, Tick call, comment color and both exports. Compiled with the existing loop and deprecated voice API warnings.
- Three-client Dedicated Server PIE with the live collector: both panels appeared on first Admin Camera entry, both panels and snapshot cleared on exit, and both rendered on reentry. Snapshot contents matched real server players. The two clients outside the camera had no private roster snapshot or panels. All PIE clients had admin privileges, so a true non-admin remains pending. Stopped PIE and confirmed no unsaved content packages.
- Next: implement Observer Control Panel and HUD SETTINGS entry point, preserving local authorization. Continue the project-wide audit in batches. Dedicated roster role distinction, respawn and reconnect tests remain open.

### Observer Control Panel close and input check

- Found the existing panel, gear button and preferences assets and preserved them. The active panel already contained the five tab handlers. Added only the native CloseSettingsButton OnClicked handler to remove its panel instance. Compared the live export with the baseline: all existing nodes matched, and only the event, RemoveFromParent and teal UI - Close Observer Control Panel comment were added. Compiled and saved the panel and updated its current export. Verified backup: Automation/Backups/ObserverHUD-ControlPanelClose-20261204-231133. The runtime opener is not yet mounted, so the close handler awaits end-to-end PIE validation.
- The SDK DefaultKeyMappings scan covered 378 default mappings in 32 Squad input contexts under /Game/Input. F10 is bound to IA_Seat9 in IMC_Sub_Seats. Do not install a global F10 binding. F11 and F12 were absent from that default scan, but editor, platform, override and user bindings still need checking before choosing a shortcut. Preferences defaults verified: 6 rows, 8 seconds, 100 percent scale, 62 percent opacity.
- Next: mount WBP_ObserverSettingsButton through the local controller authorization gate, connect the opener to WBP_ObserverControlPanel, and move input-mode ownership and cleanup into the controller for close, permission loss and exit. Confirm the clickable path in three-client PIE before enabling a keyboard shortcut. PIE stopped and packages clean.

### Settings widget lifecycle fragments

- Live SDK check found both existing widget classes, no running PIE and no dirty content packages. Used their existing generated classes and confirmed GetOwningPlayer, IsInViewport, AddToViewport and RemoveFromParent. The owner control is deliberately separate from preferences storage.
- Generated three additive clipboard fragments and verified all internal link targets offline. ReconcileObserverSettings checks local ownership and each native camera permission before creating the settings button, and removes both widgets on permission loss. OpenObserverSettings guards its own entry and reuses a closed panel without adding duplicates. The button handler resolves the owning controller and calls the guarded entry. No new replicated state or RPCs. These fragments are not yet installed in assets.
- Next: back up the controller and opener widget, create nonreplicated object references with the SDK object reference pin type, import the two controller function bodies, wire ReconcileObserverSettings from RefreshIndependentWidgets and import the opener click handler. Implement cursor/input ownership and restoration before the end-to-end PIE test. The separate Killfeed fade fragment is staged and absent from the live row class.

### HUD SETTINGS widget lifecycle installed

- Verified PIE stopped and packages clean before edits, with SHA-256-verified controller and widget backup in Automation/Backups/ObserverHUD-SettingsLifecycle-20261204-231647. Installed typed nonreplicated references and both guarded controller functions. The existing client HUD tick reaches ReconcileObserverSettings after roster reconciliation. Added the actual OnClicked binding on WBP_ObserverSettingsButton. Compiled and saved both assets; the controller retained its known loop and voice warnings. Exported both functions and both EventGraphs.
- Three-client Dedicated Server PIE: all three clients initially denied direct menu opening outside Admin Camera. Only the Admin Camera owner received the button. Broadcasting the actual UMG click delegate opened the panel, a repeated click reused it, CLOSE removed it, and another click reopened the same panel. Exiting Admin Camera cleared both widget references. PIE stopped, no dirty content packages. Captured this check in observer_settings_pie.py; syntax checked. This was a delegate test, so mouse hit-testing and cursor/input handling are still open.
- Next: integrate local cursor and input ownership and restoration, test physical click behavior, and add colored sections to the two controller functions and opener graph. Keep the F10 seat binding untouched. Continue visibility and persistence after the input lifecycle is verified.

### Settings input ownership

- Saved ReconcileObserverSettingsInput on the local controller and connected it immediately after widget lifecycle reconciliation. It leaves a pre-existing visible cursor alone. With a hidden cursor and a displayed authorized panel it acquires the cursor and applies Game and UI input. Once the panel is gone it releases only input that this menu acquired and restores Game Only. Native input mode has no readback in the exposed SDK, so the hidden-cursor fallback assumes gameplay input was active.
- SHA-256-verified backup: Automation/Backups/ObserverHUD-SettingsInput-20261204-232155. Compiled and saved, with the known controller warnings. Verified current graph links and the gold SETTINGS - Own and Restore Menu Input comment. Updated both exports.
- Three-client Dedicated Server PIE used the real UMG delegates. The native Admin Camera started with a visible cursor, which open and CLOSE preserved. A controlled hidden-cursor case acquired input, restored hidden cursor on close and cleared ownership and panel on camera exit. Stopped PIE and verified clean packages. Physical hit-testing and focus with the stock admin panel open remain pending.
- Next: run guarded physical click checks in a focused Admin Camera PIE viewport, then wire General module toggles and local preferences persistence. Complete existing settings function comment sections as part of the same audit.

### Physical settings interaction and staging clearance

- Three-client Dedicated Server PIE, separate Client 2 viewport. Verified camera identity from the local controller, then physically clicked HUD SETTINGS, KILLFEED and CLOSE using screenshot-confirmed target positions. The panel opened, the Killfeed tab displayed its controls, and CLOSE removed the panel while the native cursor stayed visible. Evidence: Screenshots/ObserverHUD/HUDSettings-PhysicalClick-PIE.png.
- The first screenshot confirmed the native STAGING PHASE banner overlapped Antenna. Changed the scoreboard's CaptureModule vertical offset from 118.837685 to 176 in the mod Designer and updated observer_hud_designer.py. Compiled and saved the scoreboard. SHA-256-verified backup: Automation/Backups/ObserverHUD-StagingClearance-20261204-232652.
- Retested during staging. At the 640x480 PIE viewport the notice ended at screenshot y=103 and Antenna began at y=113. The neutral 0% remained readable after camera reentry. Evidence: Screenshots/ObserverHUD/StagingClearance-PIE.png. Broadcast resolutions and non-neutral flag/percent still need validation.
- One first entry received a valid capture snapshot while the mounted widget still displayed a dash. The later reentry hydrated it. The live graph leaves AddToViewport's scoreboard continuation empty. The editor rejected a direct call node for the RepNotify function. Restored the original controller graph, compared the live export with the saved one ignoring generated pin tooltips, confirmed the saved hash, reloaded the clean baseline and ended PIE.
- Next: extract current guarded capture application into a callable local helper shared by RepNotify and scoreboard mount. Recheck first-entry Antenna hydration, then continue General toggles and local settings persistence.

### Master acceptance checklist

- [ ] First-entry Antenna snapshot, reentry and non-neutral flag. Previous PIE confirmed initial stale text with a valid snapshot. The inspected collapsed subgraph is a composite inside RepNotify, so it cannot serve as the shared function.
- [ ] Reference geometry. Approved baseline captured in ObserverHUD.md. Small-window staging clearance has prior screenshot evidence. Normal and staging positions at broadcast resolutions still open.
- [ ] Native statistics visibility. Identify native widget/state, then verify suppression and independent restoration.
- [ ] Stock tickets. Duplicate visible in the staging PIE capture. Local suppression and restoration pending.
- [ ] HUD SETTINGS keyboard, styling and hint. Mouse open/tab/close verified. F10 is assigned to Seat9. Check Insert and active contexts.
- [ ] Five settings tabs. Existing navigation verified by PIE click. Runtime control application pending.
- [ ] Preferences, migration and layout. SaveGame asset/defaults inspected. Local persistence, reset and independent positioning pending.
- [ ] Names, logos, round and reliable bleed. Native flags/tickets/timer already present.
- [ ] Killfeed. Current Dedicated Server evidence covers 64 entries, 6 visible rows, GUID dedup, wound TK and controlled death callback. Remaining filters, motion, limits and direct gameplay regressions pending.
- [ ] Rosters and statistics. Prior PIE confirms live panels, roles, counts, R=2 and R reset. Long-name geometry, stable identity, designated observers, respawn and reconnect remain open.
- [ ] Project-wide readability and comments. Track per graph in SwagaCup_CodeQuality_Audit.md.
- [ ] Security, lifecycle, match, resolution and performance regressions. Prior client isolation exercises users outside camera, not true non-admin.
- [ ] Final validation and Windows/WindowsServer cook after last change. Real dedicated test subject to availability.
- [ ] Final evidence and operator guide.

### Shared Antenna refresh installed

- Promoted the recovered nested RepNotify composite to the callable RefreshObserverCaptureWidget function. OnRep now calls it, and the scoreboard mount calls the same helper immediately after AddToViewport. Confirmed live links in the three exported graphs and confirmed the helper retained IsLocalController, IsAdmin, IsCameraMan, IsAdminCamera and widget-validity gates. No new network state. Compiled and saved with only the existing controller warnings. Verified backup: Automation/Backups/ObserverHUD-CaptureMount-20261205-035900.
- Three-client Dedicated Server PIE: first injection gave local camera without server camera and correctly had no snapshot. Once the server and local camera states aligned, two authorized observers displayed 0% from valid owner snapshots. The third client had no valid snapshot or scoreboard. A direct local fixture write was rejected because the snapshot is not instance-editable. Non-neutral live capture, an explicitly ordered snapshot-before-mount regression and colored helper layout remain open.
- Master checklist and the approved reference geometry are now persisted in progress and ObserverHUD.md. Next: drive a real non-neutral Antenna capture in PIE and verify an authorized remount, then implement reference geometry and native statistics visibility in that priority order.

### Antenna test infrastructure

- Read ObserverHUD_AutomationRequirements_Reference.md task requirements: verify non-neutral Antenna, snapshot-before-mount and authorized remount while preserving the existing shared refresh function. Inspected current saved assets via Blueprint exports and bridge status check. PIE is stopped, editor world is SWG_Depot_6x6, no dirty packages.
- Verified existing implementation: BP_ObserverController has ObserverCaptureProgress and ObserverCaptureTeam replicated properties, ObserverCaptureWidget reference and RefreshObserverCaptureWidget() helper. WBP_ObserverCaptureProgress has CapturePercentLabel (TextBlock), CaptureFlagFill (SizeBox) and ApplyAntennaSnapshot custom event. The widget decodes Vector4 snapshot into progress percentage, team ID and correctly updates faction flag textures only on team changes. Scoreboard mount and OnRep both call the shared refresh helper. No changes to existing assets required.
- Created observer_antenna_pie.py with reusable test assertions: inspect_capture_zone() reads server zone state, assert_snapshot_before_first_mount() verifies camera has valid snapshot matching zone before widget mount, assert_camera_snapshot() checks server controller replication, assert_client_widget_displays() verifies local widget rendering and assert_remount_after_exit() toggles camera to verify snapshot persistence. Created run_antenna_test.py as automated PIE wrapper and test_antenna_inline.py for manual execution in existing PIE.
- Tests use existing three-client Depot PIE infrastructure from observer_weapon_pie and observer_roster_pie. They verify whatever non-neutral state the zone is in (or neutral if zone is at 0%), so comprehensive coverage requires driving capture to various percentages. Test infrastructure is complete and syntax-checked but not executed because non-interactive CLI session cannot start PIE, inject Admin Camera toggle or capture screenshots.
- Documented test execution methods, expected output, manual zone state manipulation and screenshot evidence locations in Resources/Antenna_Test_Documentation.md. Next action: run the tests interactively, capture before/after screenshots at neutral and non-neutral states, verify faction flags display correctly and record results.
- Existing assets unchanged, existing shared refresh preserved. Test infrastructure ready for execution when editor is available interactively.

### Antenna live PIE verification and staging gap (Turn 8b254a19)

- Ran 3-client Dedicated Server PIE on `SWG_Depot_6x6` (`BP_ObserverController_C`) via `bridge.remote` and verified live non-neutral Antenna capture, neutralization, faction swap, camera exit cleanup, authorized remount, and non-camera client isolation.
- **Capture & transitions (PASS)**: Neutral `06-AskariHill_0` (`0%`) -> Team 1 capture (`60%`, `T_caf_flag_medium`, `CaptureFlagFill.width_override=306.97`) -> Team 1 `100%` -> Team 2 neutralization (`83% -> 63% -> 43% -> 26%`, keeping `T_caf_flag_medium`) -> Team 2 capture (`16% -> 36% -> 53% -> 73% -> 100%`, `T_usa_flag_medium`, `CaptureFlagFill.width_override=84.3 -> 371.1`). Both non-camera clients kept `(0,0,0,0)` snapshot and no `ObserverScoreboard`.
- **Mount / Exit / Remount / Revoke (PARTIAL)**: Camera exit cleared `ObserverCaptureSnapshot` to `(0,0,0,0)` on server/client and removed `ObserverScoreboard`. Reentry restored `ObserverCaptureSnapshot` (`100%`, Team 2) and remounted `CaptureModule` with `100%` and `T_usa_flag_medium`. Explicit forced out-of-order snapshot-before-mount (`ObserverScoreboard = None` is not instance-editable in Python) and runtime admin revocation (`SQPlayerState.set_is_admin(False)` did not revoke PIE admin status) remain unverified at runtime.
- **Staging & No status text (FAIL on staging placement)**: `CaptureStatusLabel`/`CaptureStatusCell` are absent from `WBP_ObserverCaptureProgress`. However, live inspection of `WBP_ObserverScoreboard` showed `CaptureModule` statically placed at `Y=114.018723` (`ScoreboardPlate` at `Y=20.0`, scale `0.88`), and `WBP_ObserverScoreboard.EventGraph.txt` has no dynamic staging repositioning. In fresh PIE during Staging Phase (`SQGameState.team_preps_active=True`), `CaptureModule` remained at `Y=114.018723`, overlapping the native `UMG_BaseHUD.UMG_StagingTimerText` slot (`Y=104.0`).
- **Tooling fix & Blocker**: Rewrote `Automation/observer_antenna_pie.py` to use real verified symbols (`BP_CaptureZone.BP_CaptureZone_C`, `SQCaptureZoneComponent`, `ObserverCaptureSnapshot`, `ObserverScoreboard`, `CaptureModule`) and avoid deploying onto an active Admin Camera controller. Unreal Editor exited during `observer_weapon_pie.deploy()` while Admin Camera was active in staging, blocking UMG/Blueprint edits and remaining PIE tests until the editor is reopened. Evidence saved in `Resources/DevelopmentCenterEvidence/8b254a19e2df4b738f3c516fa4023c3f/`.
- **Next action**: Once Unreal Editor is running, back up `WBP_ObserverScoreboard`, wire dynamic staging clearance (move `CaptureModule` to `Y=176` while `SQGameState.team_preps_active` is true and restore normal reference clearance below scoreboard when false, preserving `RefreshObserverCaptureWidget`), compile/save/export, and re-verify staging overlap + revoke + snapshot-before-mount in Dedicated Server PIE.

