# Офіційні джерела та підтримка DYSMANTLE

## Яка гра, версія та склад видання?

### Висновок

DYSMANTLE від 10tons Ltd вийшла на Windows і macOS 16 листопада 2021 року. Поточна публічна збірка застосунку Steam має ID 20918527. Windows і macOS мають окремі депо. [Крамниця Steam](https://store.steampowered.com/app/846770/DYSMANTLE/) · [Депо і гілки SteamDB](https://steamdb.info/app/846770/depots/)

### Факти й джерела

- Студія 10tons Ltd є розробником і видавцем, а App ID гри у Steam — 846770. Офіційний реліз описує рушій як власну технологію 10tons. [Крамниця Steam](https://store.steampowered.com/app/846770/DYSMANTLE/) · [Сторінка гри у 10tons](https://10tons.com/games/dysmantle) · [Анонс релізу 1.0](https://10tons.com/news/post-apocalyptic-open-world-action-rpg-dysmantle-reaches-version-1-0-on-pc-and-mac)
- SteamDB показує public 20918527 від 24 листопада 2025, beta 26460294 від 5 листопада 2026 і pre_beta 27051174 від 1 грудня 2026. Сторінка змін для 20918527 перелічує лише macOS-депо 846772. Патч 1.4.1.8 від 11 вересня 2025 відповідав збірці 19942279 із змінами Windows-депо 846771. [Гілки](https://steamdb.info/app/846770/depots/) · [Зміни збірки 20918527](https://steamdb.info/patchnotes/20918527/) · [Зміни збірки 19942279](https://steamdb.info/patchnotes/19942279/)
- Локальний `E:/SteamLibrary/steamapps/appmanifest_846770.acf` містить `buildid` 20918527 і встановлений маніфест Windows-депо `5075101902608519471`, який SteamDB зафіксував 11 вересня 2025. У властивостях `DYSMANTLE.exe` та `prog.dll` поля `ProductVersion` і `FileVersion` порожні. [Історія маніфестів Windows-депо](https://steamdb.info/depot/846771/manifests/)
- Complete Bundle складається з гри і трьох DLC: Underworld (24 серпня 2022), Doomsday (19 квітня 2023) та Pets & Dungeons (18 жовтня 2023). Опис останнього DLC називає OSIRIS статуєю, що розмовляє. [Комплект Steam](https://store.steampowered.com/bundle/36894/DYSMANTLE_Complete_Bundle/) · [Каталог DLC](https://store.steampowered.com/dlc/846770/DYSMANTLE/) · [Хронологія 10tons](https://10tons.com/news_timeline)
- У Steam заявлено соло, спільний або розділений екран у кооперативі, Steam Remote Play Together, Steam Cloud та Workshop. [Крамниця Steam](https://store.steampowered.com/app/846770/DYSMANTLE/)

### Висновки для модифікації

- Для сумісності треба фіксувати App Build ID, маніфест Windows і версію файлів окремо. Історія SteamDB пов’язує Windows-вміст цього маніфесту з 1.4.1.8. До локального підтвердження в самому рушії це прив’язка за датою і маніфестом.

### Невідоме

- Відкриті офіційні джерела не дають окремого номера версії рушія Nexus. Депо, комплектація файлів та право доступу до DLC — окремі питання.

## Які офіційні засоби підходять для озвучки?

### Висновок

Доступний штатний спосіб перекривати ресурси гри за їхнім відносним шляхом. Відправна точка для озвучки — окрема тека мода з аудіо та штатне меню Mods. [Анонс 10tons](https://10tons.com/news/dysmantle-update-28-version-1-4-0-final-patch) · [Спільнотна документація PC](https://dysmantle.fandom.com/wiki/Modding/PC)

### Факти й джерела

- Версія 1.4.0 від 2 травня 2024 додала до гри Modding Kit, режим запуску з модами, меню Mods і Workshop. 10tons перевела гру в підтримку та описала можливість локалізації через цей комплект. Релізи 1.4.1.1 і 1.4.1.8 згодом виправляли збої модифікацій і затримки ініціалізації Steam. [Анонс 10tons](https://10tons.com/news/dysmantle-update-28-version-1-4-0-final-patch) · [Оголошення Steam](https://steamcommunity.com/app/846770/allnews/) · [Патч 1.4.1.8](https://store.steampowered.com/news/app/846770/view/527605760070254987)
- Steam має окремий запуск `DYSMANTLE with Mods` з аргументом `--features MODS,STAGE_EDITOR,SHADEGROWN_DEVELOPMENT_ENVIRONMENT`. Депо містить `nx-pak-tool.exe`, `nx-manifester.exe`, `nx-rescaler.exe`, `nx-shader-tool.exe`, Blender-експортери та шаблон текстової локалізації. [Конфігурація запуску](https://steamdb.info/app/846770/config/) · [Вміст Windows-депо](https://steamdb.info/depot/846771/)
- Локальний першоджерельний `modding_kit/README.txt` описує створення мода через значок інструментів у меню Mods і зазначає, що файли поруч із `mod-info.xml` та в його підтеках перекривають ігрові файли за відповідними шляхами. `modding_kit/localization_kit/README.txt` наводить приклад `Documents/DYSMANTLE Mods/<mod>/localizations/<language_code>/language.xml`. Спільнота також описує цей каталог і старий підхід з `addon_packages`. [Перелік документації в депо](https://steamdb.info/depot/846771/) · [Спільнотна документація PC](https://dysmantle.fandom.com/wiki/Modding/PC)
- Спільнотна документація називає рушій Nexus і описує ресурси Squirrel `.nut`, нативний C++ та формат `.pak`. Розробник називає Windows-аудіобекендом XAudio2, а DirectSound — історично доступним резервним варіантом. Це свідчення про виведення звуку, з якого не випливає файловий формат реплік. [Створення модів](https://dysmantle.fandom.com/wiki/Modding/Creating_Mods) · [Пояснення розробника щодо аудіо](https://steamcommunity.com/app/846770/discussions/0/3201491842019366440/)
- Документовані збереження Windows — `%APPDATA%/10tons/DYSMANTLE/save` з рекурсивною синхронізацією Steam Cloud. Шлях ігрових логів від розробника — `%APPDATA%/10tons/DYSMANTLE/logs`. [SteamDB Cloud Saves](https://steamdb.info/app/846770/ufs/) · [PCGamingWiki](https://www.pcgamingwiki.com/wiki/Dysmantle) · [Пояснення розробника щодо аудіо](https://steamcommunity.com/app/846770/discussions/0/3201491842019366440/)
- Офіційний сайт гри направляє до Discord 10tons і підтверджує, що вікі веде спільнота. 10tons у нотатках до оновлення направляє моддерів до Discord щодо комплекту. [FAQ гри](https://www.dysmantle.10tons.com/) · [Оголошення 10tons у Steam](https://steamcommunity.com/app/846770/announcements/)

### Висновки для модифікації

- Штатна папка з файлами підміни дозволяє уникнути редагування основних архівів і полегшує вимкнення та видалення. Порядок завантаження й заміну звуку слід перевірити в грі. Старий спосіб через `addon_packages` має вищу ціну відкату і залежить від `prog.xml`.
- Перші тести краще проводити в окремому профілі/зі страховою копією збережень. Локальний README описує незворотну позначку тестового збереження при окремих командах повного developer mode. Штатна команда запуску Mods доступна окремо. [Спільнотна документація](https://dysmantle.fandom.com/wiki/Modding) · [Конфігурація запуску](https://steamdb.info/app/846770/config/)

### Невідоме

- Версія рушія та формат/кількість аудіореплік потребують локальних доказів. Окремий відкритий SDK рушія або голосовий API не виявлено за пошуком на сайті 10tons, Steam і в документації моддингу. Наявність Steam Workshop і взаємодія із Steam API не встановлюють DRM, античит чи власний мережевий код.

## Чи є українська локалізація і що відомо про поширення?

### Висновок

Офіційна таблиця мови Steam позначає повний звук лише англійською, а українську — як непідтримувану. Існує спільнотний текстовий переклад «Народного перекладу». [Крамниця Steam українською](https://store.steampowered.com/app/846770/DYSMANTLE/Official?l=ukrainian) · [Workshop Ukrainian](https://steamcommunity.com/sharedfiles/filedetails/?id=3357092855)

### Факти й джерела

- Оригінальний Workshop-мод Ukrainian опублікував AgeNTsGame. Сторінка зазначає команду «Народний переклад», заяву авторів про 100% і дату оновлення 12 вересня 2025. Кулі класифікує його як текстовий. Nexus-збірка Shared Translations окремо згадує український переклад AgeNTsGame і Hamsterka. [Workshop Ukrainian](https://steamcommunity.com/sharedfiles/filedetails/?id=3357092855) · [Кулі](https://kuli.com.ua/dysmantle) · [Shared Translations](https://www.nexusmods.com/dysmantle/mods/69)
- Встановлений `modding_kit/localization_kit/README.txt` описує власний мовний код, XML у UTF-8 і підготовку шрифтових ресурсів `.mft` для символів поза LATIN-1. Документація окремо пояснює, що 10tons не має ліцензії розповсюджувати шрифт Toxigenesis у вигляді джерельного файлу в комплекті. [Склад комплекту в Windows-депо](https://steamdb.info/depot/846771/)
- Steam Subscriber Agreement §6.D вимагає достатніх прав на матеріали, що завантажуються як UGC, та вимоги щодо походження внеску до Workshop. [Steam Subscriber Agreement](https://store.steampowered.com/subscriber_agreement/) · [Steamworks Workshop](https://partner.steamgames.com/doc/features/workshop)

### Висновки для модифікації

- Для голосового пакета варто перевірити встановлення спільно з українським модом субтитрів. Переклад можна використовувати як довідку для термінології. Внесення текстів третьої сторони до дистрибутива потребує перевірки дозволу від авторів.
- Локальні оригінальні репліки корисні для вимірювання тривалості, підготовки перекладу й тестів. У пакеті до поширення доречні нові записи, для яких підтверджено права, та створені для мода матеріали.

### Невідоме

- У перевірених офіційних джерелах, Steam Workshop і відкритих індексах української локалізації готового українського голосового пакета не виявлено. Пошук не охоплював закриті канали Discord або приватні збірки.
- Окремого публічного дозволу 10tons на поширення оригінальних аудіофайлів не виявлено. Підтверджена підтримка модів і Workshop не замінює такі права.
