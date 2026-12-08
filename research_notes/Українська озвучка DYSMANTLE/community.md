# Спільнота, локалізації та моддинг DYSMANTLE

## Чи існує українська озвучка або придатний український переклад?

### Висновок

У Steam Workshop є українська локалізація від спілки «Народний переклад», у Nexus Mods є її перевидання у складі Shared Translations. У переглянутих англо-, україно-, російсько- та німецькомовних результатах не підтверджено доступної української озвучки DYSMANTLE з файлами, документацією та переліком голосових реплік.

### Підтверджені знахідки

- Автор AgeNTsGame позначає Workshop-пакет тегом `LOCALIZATION`, заявляє 100% покриття перекладу та описує запуск через `--features MODS`. Сторінка показує 2,110 МБ, останнє оновлення 12 вересня 2025 року. Цей опис не заявляє нових голосових записів. Пакет також присутній в офіційному каталозі Майстерні, попри суперечливі службові банери на окремій сторінці в неавторизованому перегляді. Доступність завантаження та покриття DLC без перевірки в клієнті невідомі. [Сторінка автора у Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3357092855) · [Майстерня DYSMANTLE](https://steamcommunity.com/app/846770/workshop/)
- Спілка «Народний переклад» посилається на відповідний Workshop-предмет як на українізатор, над яким працював AgeNTsGame. [Оголошення спілки](https://t.me/s/narodnyipereklad/263)
- Індексований опис Nexus Shared Translations зараховує український переклад AgeNTsGame і Hamsterka та містить запис про оновлення до 1.4.1.10 Steam. Публічне відкриття повного тексту Nexus не вдалося. [Nexus Mods Shared Translations](https://www.nexusmods.com/dysmantle/mods/69?tab=description)
- КУЛІ має запис про DYSMANTLE зі статусом «Локалізація триває», тоді як Workshop заявляє 100% перекладу. Для стану саме Workshop-проєкту пряме джерело має більшу вагу. Обидві заяви стосуються тексту. [КУЛІ](https://kuli.com.ua/dysmantle) · [Опис автора у Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3357092855)
- Історичні примітки патчів документують голоси у вступі та фіналі, озвучені міфічні таблички, аудіологи Crown Station і репліки археологині Abby. Також згадується XAudio2 і резервний DirectSound. Покриття встановленої збірки потрібно визначити інвентаризацією ресурсів. [Архів приміток GOG Database](https://www.gogdb.org/product/2080674103/releasenotes)
- У Steam Community обговорюють синтетичний характер окремих голосів. У коментарі про можливий Amazon Polly є припущення користувача, тому постачальник голосів не встановлений. [Обговорення голосів](https://steamcommunity.com/app/846770/discussions/0/4364628142229139114/) · [Коментар до анонсу DLC](https://steamcommunity.com/app/846770/eventcomments/3823047564749707397/?ctp=4&l=schinese)

### Висновки для реалізації

- Готовий текстовий Workshop-мод є орієнтиром для термінології й тесту співіснування. Дозвіл на поширення його тексту чи шрифтів у власному пакеті слід перевіряти окремо. Слово «Free» у Workshop описує безплатність. [Авторський опис](https://steamcommunity.com/sharedfiles/filedetails/?id=3357092855)

### Прогалини

- Склад файлів українського пакета, умови повторного використання, охоплення всіх DLC і поточна працездатність не перевірені в клієнті.

## Які способи накладання ресурсів підтверджені?

### Висновок

Найменше втручання дає штатний каталог локального мода з `mod-info.xml` та файлами за відносними шляхами оригіналів. Порядок пріоритету різних модів та реальне відтворення заміненого аудіо потребують тесту.

### Підтверджені знахідки

- У версії 1.4.0 10tons включила комплект модингу до інсталяції й додала запуск із модами, меню Mods і Steam Workshop. В оновленнях задокументовано виправлення відкладеної ініціалізації Steam та накладання фрагментів світу. [Патчі 10tons у Steam](https://steamcommunity.com/app/846770/announcements/)
- Локальний `E:/SteamLibrary/steamapps/common/DYSMANTLE/modding_kit/README.txt` документує `DYSMANTLE.exe --features MODS,STAGE_EDITOR,SHADEGROWN_DEVELOPMENT_ENVIRONMENT`, Mods → кнопка інструментів → Create Mod, далі Apply Mods і за потреби перезапуск. Файли поруч із `mod-info.xml` мають перекривати базові файли за шляхами. Документ містить окремі інструкції для повного developer mode, який потрібен лише для частини засобів. [Випуск комплекту модингу 10tons](https://steamcommunity.com/app/846770/announcements/)
- Локальний `modding_kit/localization_kit/README.txt` описує `Documents\DYSMANTLE Mods\<назва>\localizations\<код>\language.xml`, UTF-8 і підготовку `.mft` для знаків поза Latin-1. Для текстового мода шрифт Toxigenesis окремо не постачається через умови ліцензії, на що вказує README. [Посібник спільноти та інструменти локалізації Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3330385097)
- Спільнота описує альтернативний окремий `.pak` із додаванням до кінця переліку пакетів у `prog.xml`. ghazlawl описує історичний підхід із поширюваним `patch.exe`, який складає спільний `mods.pak` і потребує повторного прогону після оновлень. Ці інструкції самі по собі не встановлюють, що це потрібне для актуальної Steam-версії зі штатним завантажувачем. [Wiki Modding/PC](https://dysmantle.fandom.com/wiki/Modding/PC) · [Інструкція Ghazlawl](https://linode.ghazlawl.com/dysmantle/installing-mods/) · [Обговорення Reddit та вказівка на канал 10tons](https://www.reddit.com/r/dysmantle/comments/131h7sk/making_mods/)

### Висновки для реалізації

- Перевіряти локальний мод із новими аудіофайлами за точними архівними шляхами. Тестувати штатне ввімкнення та вимкнення, співіснування з окремою текстовою локалізацією і колізію з іншим модом, який змінює той самий шлях. [Документація спільноти](https://dysmantle.fandom.com/wiki/Modding/PC) · [Офіційні примітки 10tons](https://steamcommunity.com/app/846770/announcements/)

### Прогалини

- Потребують роботи в грі поведінка audio path overlay, пріоритет аудіопакетів, досягнення, відмінності між Steam і GOG, конкретний шлях встановлення цього мода.

## Які інструменти й аналоги придатні для повторного використання?

### Висновок

Інстальований `modding_kit/tools/nx-pak-tool.exe` є основним інструментом для перевірки формату. Публічні аналоги показують, що інші ігри 10tons використовували споріднені PAK, а інсталятор текстового перекладу вже створювали. Це не встановлює сумісності цих засобів із поточним голосовим пакетом.

### Підтверджені знахідки

- Wiki документує розпакування та пакування NX PAK через `nx-pak-tool.exe`, модифікації у структурі оригінальних шляхів і Squirrel-скрипти `.nut`. Релевантний офіційний Windows-інструмент локально наявний. [Wiki Creating Mods](https://dysmantle.fandom.com/wiki/Modding/Creating_Mods)
- LostPolygon/10TonsPakProcessor має MIT-ліцензію та код пакування/розпакування 10tons PAK. README називає Crimsonland 2014, Neon Chrome і Time Recoil; DYSMANTLE не заявлено. Nexus-сторінка старого пакувальника з Neon Chrome заявляє роботу також для DYSMANTLE, проте це твердження автора завантаження без перевірки поточної версії. [Репозиторій](https://github.com/LostPolygon/10TonsPakProcessor) · [MIT](https://github.com/LostPolygon/10TonsPakProcessor/blob/master/LICENSE) · [Nexus Unpacker](https://www.nexusmods.com/jydge/mods/3?tab=description)
- Публічний GitHub-проєкт mr-ruhid/dysmantle_aze_mods описує інсталятор азербайджанського мовного пакета та збірки модів із пошуком каталогу гри. Він не доводить спосіб накладання аудіо; придатність чужого коду та ліцензію потрібно перевіряти перед адаптацією. [Репозиторій автора](https://github.com/mr-ruhid/dysmantle_aze_mods)
- Офіційний форум і Reddit спрямовують до каналу `#modding` на сервері 10tons. Приватний вміст Discord і публікації, які потребують входу, не читалися. [Тема Steam](https://steamcommunity.com/app/846770/discussions/0/4364627785845717064/) · [Відповідь у Reddit](https://www.reddit.com/r/dysmantle/comments/131h7sk/making_mods/)
- Пошук GitHub, GitLab, Nexus Mods, Mod DB, Thunderstore, GameBanana, Wiki, Steam та загальних індексів виявив придатні інструкції у Wiki, Workshop і Nexus, але не дав перевіреного окремого релізу голосової локалізації. Частина сторінок недоступна для прямого відкриття, зокрема PCGamingWiki та деякі сторінки Mod DB/Nexus. [PCGamingWiki](https://www.pcgamingwiki.com/wiki/Dysmantle) · [Mod DB](https://www.moddb.com/games/dysmantle/mods) · [Nexus Mods](https://www.nexusmods.com/dysmantle/mods/top)

### Висновки для реалізації

- Оригінальне аудіо й транскрипти залишити в локальному виробничому наборі. Для релізу готувати нові голосові активи та технічний маніфест. Залежність від чужого тексту чи програм визначати за умовами їхніх публікацій. [Локалізація AgeNTsGame](https://steamcommunity.com/sharedfiles/filedetails/?id=3357092855) · [10TonsPakProcessor MIT](https://github.com/LostPolygon/10TonsPakProcessor/blob/master/LICENSE)

### Прогалини

- Формат кодека, ідентифікатори, збіг аудіо з субтитрами та структура поточної збірки потребують локальних доказів.
