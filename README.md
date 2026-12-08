# DYSMANTLE UA

Українська локалізація DYSMANTLE для **Steam 1.4.1.8, Windows x64**. Мод містить 542 озвучені репліки, 5 558 рядків інтерфейсу й субтитрів та окрему гучність озвучки. Пакет охоплює базову гру, Underworld, Doomsday і Pets & Dungeons.

## Установлення

Закрийте гру й установіть мод через EXE. Для озвучки без українського інтерфейсу зніміть прапорець українського тексту. Натисніть **Запустити через Steam**, виберіть **Play DYSMANTLE with Mods** і ввімкніть **DYSMANTLE UA** у меню **Mods**. Для текстового пакета виберіть **Українська** в налаштуваннях мови. Повзунок **Гучність озвучки** з’явиться на вкладці **Звук** після підключення контролера.

[Інструкція інсталятора](installer/README.md) · [Контролер гучності](voice_controls/README.md)

## Що є в репозиторії

| Каталог | Вміст |
|---|---|
| `installer/` | Інсталятор Windows, інтерфейс і графічні ресурси |
| `voice_controls/` і `tests/` | Контролер гучності й автоматизована перевірка 542 шляхів до реплік |
| `localization/` | Українські сценарії озвучки, редакторські заміни, ігровий XML і шрифти |
| `work/voice-master/` | Готові українські OGG для повторної збірки |
| `work/text-fonts/` | Вихідні шрифти Noto та ліцензія SIL OFL |
| `tools/` | Видобування ресурсів, перевірки й збірка |

Оригінальне аудіо та таблицю з гри відновлюють локально з власної копії DYSMANTLE. API-ключ, журнали, кеші та локальні EXE не відстежує Git.

## Збірка з чистої копії

Потрібні Windows x64, Python x64, PyInstaller, Frida та штатний компілятор .NET Framework. Для перевірки шрифтів потрібен Pillow, а для тесту повзунка потрібен Node.js. Для збірки з готовими українськими OGG ключ ElevenLabs зайвий.

У командах нижче вкажіть каталог вашої Steam-копії версії 1.4.1.8. Команди видобування запускають один раз у чистій робочій копії.

```powershell
$game = 'E:\SteamLibrary\steamapps\common\DYSMANTLE'
$groups = 'ark|audio-logs-archaeological|audio-logs-crown|audio-logs-dlc3|audio-logs-doomsday|audio-logs-underworld|intro|loudspeaker|myths|outro|pet-hub|radio'
python tools/read_nexus_pak.py "$game/data-localizations.pak" work/local-source-index.csv --out localization/text/source --select '^localizations/en/language\.xml$'
python tools/read_nexus_pak.py "$game/data-windows.pak" work/local-audio-index.csv --out voice_corpus/audio --select "^sfx/($groups)/.*\.ogg$"

python tools/build_voice_controller.py --out work/build/controller
python tools/build_installer.py --audio work/voice-master --language localization/text/uk --voice-options-game $game --voice-controller work/build/controller --out dist/DYSMANTLE-UA-1.3.4.exe --version 1.3.4
```

## Перевірки перед комітом

```powershell
node tests/voice-engine.cjs
python tools/audit_text_localization.py localization/text/uk/language.xml
python tools/audit_game_text_glyphs.py localization/text/uk --out work/build/glyph-audit
git status --short
git diff --cached --stat
```

Зміни коду, тексту й озвучки фіксуються комітами, після чого їх можна надіслати на GitHub командою `git push`. Інсталятори генеруються в `dist/`.

## Авторство

Некомерційний фанатський проєкт для DYSMANTLE від 10tons. Українську озвучку синтезовано за допомогою [ElevenLabs](https://elevenlabs.io/). Для голосового контролера використано Frida, CPython і PyInstaller. Їхні ліцензійні повідомлення додаються до зібраного пакета.
