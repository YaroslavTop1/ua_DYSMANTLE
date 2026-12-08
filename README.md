<p align="center"><img src="docs/media/banner.svg" alt="DYSMANTLE UA, Ukrainian voice and text for the Windows Steam edition" width="100%"></p>

# DYSMANTLE UA

Unofficial Ukrainian voice-over, interface and subtitles for **DYSMANTLE on Steam**. The project covers the base game, **Underworld**, **Doomsday** and **Pets & Dungeons**.

![Mod version 1.3.4](docs/media/version.svg) ![Windows x64](docs/media/platform.svg) ![DYSMANTLE Steam 1.4.1.8](docs/media/game.svg)

[![Releases](docs/media/releases.svg)](https://github.com/YaroslavTop1/ua_DYSMANTLE/releases)
[![Build guide](docs/media/build.svg)](docs/build.md)
[![Report an issue](docs/media/issues.svg)](https://github.com/YaroslavTop1/ua_DYSMANTLE/issues/new/choose)

**English · [Українська](README.uk.md)**

[Features](#features) · [Install](#install-and-update) · [Screenshot](#screenshot) · [Build](#build-and-contribute) · [FAQ](#faq)

<a name="features"></a>
## 🎙️ Features

| Feature | What you get |
| --- | --- |
| Ukrainian voice-over | **542 clips**, including radio broadcasts, audio logs, story dialogue and DLC recordings |
| Ukrainian text | **5,558 entries**, including menus, inventory, quests, tooltips and subtitles |
| Separate voice volume | An in-game **Гучність озвучки** slider for the mod’s voice clips |
| Voice-only mode | Keep your preferred game language while using Ukrainian voice-over |
| Windows installer | Steam library detection, a manual folder picker, update and uninstall |

**Compatibility** · Windows x64, Steam build **1.4.1.8**. The voice controller checks the game binaries before attaching. Text baked into textures, such as signs and newspaper artwork, keeps its original appearance.

<a name="install-and-update"></a>
## 📦 Install and update

1. Close DYSMANTLE and download the Windows installer from [GitHub Releases](https://github.com/YaroslavTop1/ua_DYSMANTLE/releases/latest).
2. Check the detected Steam folder, select the components, and click **Встановити** (Install). Clear the Ukrainian text checkbox for voice-only mode.
3. Click **Запустити через Steam** (Launch through Steam) in the installer. In Steam, select **Play DYSMANTLE with Mods**.
4. In the game’s **Mods** menu, enable the **DYSMANTLE UA** entry and click **Apply Mods**. If you installed the text pack, select **Українська** in the language menu.

> [!IMPORTANT]
> Use **Запустити через Steam** in the installer whenever you want the voice-volume slider. This starts the bundled controller alongside the regular Steam launch. If the Sound tab was already open while the controller attached, reopen it.

To update, close the game and run the new installer over the existing mod. To uninstall, close the game and click **Видалити** (Uninstall). The installer checks the mod’s manifest before replacing or removing files.

<a name="screenshot"></a>
## 🖼️ Screenshot

![DYSMANTLE in-game Sound tab with separate effect, music and Ukrainian voice-volume sliders](docs/media/sound-settings.png)

<a name="build-and-contribute"></a>
## 🛠️ Build and contribute

The installer uses **C# WinForms**. Python packages the resources and the controller, **Frida and JavaScript** connect the slider to the game’s audio path, and **Squirrel** adds the control to the Nexus options screen.

```mermaid
flowchart LR
    A["Ukrainian text, fonts and OGG clips"] --> B["Windows installer"]
    B --> C["Local DYSMANTLE mod"]
    B --> D["Voice controller"]
    C --> E["In-game Sound slider"]
    E --> D
    D --> F["Game audio engine"]
```

[Build and verification](docs/build.md) · [Contribution guide](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

<a name="faq"></a>
## 💬 FAQ

<details>
<summary><strong>Why is the voice slider missing?</strong></summary>

Check that the mod is enabled, launch through the installer’s Steam button and reopen **Settings → Sound**. The controller may decline to attach to a different game build. Its log is in `%LOCALAPPDATA%\DYSMANTLE-Ukrainian-Voice\voice-volume.log`.

</details>

<details>
<summary><strong>Does the slider control radio static or enemy sounds?</strong></summary>

The slider controls the 542 clips listed in the mod’s voice catalog. Radio static, music and other effects use the game’s regular controls. On 1.3.4, radio voice was verified in game at 0%, 50% and 100% while effect volume stayed at 42%.

</details>

<details>
<summary><strong>What about Steam Overlay and achievements?</strong></summary>

The installer launches through Steam and uses the game’s built-in Mods mode. Steam Overlay was observed loading in a test process with the Valve DLL. Opening the overlay and earning an achievement have not been verified end to end.

</details>

<a name="credits"></a>
## 💙 Credits

DYSMANTLE is by **10tons**. This is an unofficial fan localization. Ukrainian voices were synthesized with [ElevenLabs](https://elevenlabs.io/). The bundled Noto fonts carry their [SIL Open Font License](work/text-fonts/OFL-NotoSans.txt). Frida, CPython and PyInstaller notices are included in the installer payload.
