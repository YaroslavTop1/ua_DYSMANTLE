# 🛠️ Build DYSMANTLE UA

[← Project home](../README.md) · [Українською](../installer/README.md)

## Prerequisites

- Windows x64, a local Steam copy of **DYSMANTLE 1.4.1.8** and its `modding_kit`.
- Python x64, PyInstaller and Frida for the controller. The repository has been built with CPython 3.14.5, PyInstaller 6.20.0 and Frida 17.26.3.
- The Windows .NET Framework compiler at `%SystemRoot%\Microsoft.NET\Framework64\v4.0.30319\csc.exe`.
- Pillow for the icon and glyph tools. Node.js for the voice-controller tests.

## Prepare a fresh checkout

Set `$game` to your own installation. The two extract commands create local inputs for content and audio validation. Run them once in a fresh checkout.

```powershell
$game = 'E:\SteamLibrary\steamapps\common\DYSMANTLE'
$groups = 'ark|audio-logs-archaeological|audio-logs-crown|audio-logs-dlc3|audio-logs-doomsday|audio-logs-underworld|intro|loudspeaker|myths|outro|pet-hub|radio'
python tools/read_nexus_pak.py "$game/data-localizations.pak" work/local-source-index.csv --out localization/text/source --select '^localizations/en/language\.xml$'
python tools/read_nexus_pak.py "$game/data-windows.pak" work/local-audio-index.csv --out voice_corpus/audio --select "^sfx/($groups)/.*\.ogg$"
```

## Build

```powershell
python tools/build_voice_controller.py --out work/build/controller
python tools/build_installer.py --audio work/voice-master --language localization/text/uk --voice-options-game $game --voice-controller work/build/controller --out dist/DYSMANTLE-UA-1.3.4.exe --version 1.3.4
```

The build produces a standalone installer and a manual mod ZIP under `dist/`. The installer embeds the voice controller, whose bundled runtime removes the need to install Python or Frida on the player’s computer. All 542 Ukrainian OGG files are supplied in `work/voice-master/`, so this build needs no ElevenLabs credentials.

## Verify

```powershell
node tests/voice-engine.cjs
python tools/audit_text_localization.py localization/text/uk/language.xml
python tools/audit_game_text_glyphs.py localization/text/uk --out work/build/glyph-audit
```

The controller tests cover all 542 names at 0%, 50% and 100% through four simulated audio paths. The text audit checks the original IDs, their order and formatting controls. The glyph audit checks the actual Nexus font files. See the [release notes](releases/v1.3.4.md) for what was verified with the game running.

## Project map

| Path | Purpose |
| --- | --- |
| [installer/](../installer/) | Windows installer, transaction logic, interface and branding |
| [voice_controls/](../voice_controls/) | Python launcher, Frida audio controller and Squirrel options script |
| [localization/](../localization/) | Voice scripts, Ukrainian text, language icon and Nexus fonts |
| [work/voice-master/](../work/voice-master/) | Ukrainian OGG assets used by the installer builder |
| [work/text-fonts/](../work/text-fonts/) | Font sources used when rebuilding the Nexus atlases |
| [tools/](../tools/) | Extractors, validation and packaging tools |
| [tests/](../tests/) | Voice-controller regression test |
