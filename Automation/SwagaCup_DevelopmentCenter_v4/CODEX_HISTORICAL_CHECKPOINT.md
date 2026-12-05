# Историческая контрольная точка — не заменяет актуальный progress

Последняя основная сессия Codex закончилась с `PIE False dirty []`. После неё были другие сессии и вылет редактора; текущие файлы и прогресс могут отличаться. Сверять с локальным SDK, не откатывать автоматически.

- Roster: ReconcileRosterMount найден, описаны первый вход/выход/reentry с 3 клиентами; true non-admin остаётся непроверенным.
- HUD SETTINGS: есть gear button, panel, пять вкладок, close, жизненный цикл; mouse path подтверждён по отчёту Codex. Runtime application controls и persistence остаются открыты. Исторические defaults: 6 строк, 8 секунд, 100% scale, 62% opacity. F10 занят IA_Seat9, другие клавиши требуют проверки.
- Antenna: общий RefreshObserverCaptureWidget вызывается из RepNotify и после AddToViewport; авторизованные камеры отображали 0% из owner snapshot, сторонний клиент не имел snapshot/scoreboard. Не нейтральный захват, порядок snapshot-before-mount и layout не закончены.
- Killfeed: отчёт master checklist: 64 entries, 6 visible rows, GUID dedup, wound TK и controlled death callback; фильтры, анимация, лимиты и gameplay regressions ещё открыты.
- Stock tickets: дублировались в staging. Локальное скрытие и восстановление не подтверждены.
- Другие незакрытые требования: native statistics visibility, настройки размеров/позиции и ников, цвета относительно команды кастера, скрытие оружия/персонажа кастера, roster stable identity, respawn/reconnect, графический аудит, security и performance, Windows/WindowsServer cook и реальный dedicated test.

## Геометрия из master checklist (вызов 2127)

Референс 768×432 при 100% scale, действительные пиксели через DPI curve, каждый модуль масштабируется один раз. Проверить, не изменены ли требования позже.

| Модуль | X | Y | Width | Height |
|---|---:|---:|---:|---:|
| Match scoreboard |196|9|375|42|
| Antenna |281|54|206|28|
| Killfeed row |9|57|170|17|
| Left roster |9|265|219|157|
| Right roster |539|265|219|157|
| HUD SETTINGS |625|9|133|24|

Native statistics должны временно скрывать только Antenna и roster, не останавливая авторизованные обновления; штатный Tab сохраняется. Антенна временно смещается во время staging.
