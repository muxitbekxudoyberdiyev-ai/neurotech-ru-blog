# Ассеты: 2026-12-13-ai-hacker-tetris

Составлен монтажом (motion-designer) 2026-12-13 при перемонтаже v2 (голос take2). Рендер:
`storage/videos/2026-12-13-ai-hacker-tetris/final.mp4`, 29,64 с, 5,04 МБ, sha256 `6ca7218d63bcb5c1c91eeb2eba7a87e9a80a0d78afde0a1fa1557381212e8a3d` (говорящий рот робота — графика кодом; ассеты не менялись).

| # | Файл | Тип | Источник | Лицензия / провенанс | Атрибуция нужна? |
|---|---|---|---|---|---|
| 1 | storage/audio/2026-12-13-ai-hacker-tetris.mp3 (take2, речь 28,1 с, sha256 `70ddd4c5…4bf37209`); прежняя озвучка сохранена как `*_v1` | Озвучка (TTS) | ElevenLabs, голос Dmitry (`hU3rD0Yk7DoiYULTX1pD`) из Voice Library, модель eleven_multilingual_v2, speed 1.15, stability 0.3, style 0.4 (совпадает с `words.json`); take2 выбран владельцем | Платный тариф Starter: коммерческое использование разрешено. Голос опубликован в библиотеке его владельцем, это не клон известного человека | Не обязательна. Упоминание ElevenLabs в описании — раскрытие синтетического голоса |
| 2 | storage/audio/music/2026-12-13-tetris-bed.mp3 (30,0 с, бесшовная петля, mp3 44,1 кГц 128 кбит/с, sha256 `c6adeb53…5cac76c`) | Музыкальная подложка (луп), под голосом приглушается sidechain | ElevenLabs **Sound Effects** API (`POST /v1/sound-generation`), модель `eleven_text_to_sound_v2`, `loop: true`, `duration_seconds: 30`, `prompt_influence: 0.6`, сгенерировано 2026-12-13. Промпт: «Light playful 8-bit chiptune background music loop: bouncy soft square-wave arpeggios, warm triangle bass, gentle noise hi-hats, quirky curious cartoon mood, 120 BPM, major key, steady even energy, original melody, instrumental, no vocals». Из двух вариантов (v2 и v3) выбран v2, v3 удалён | Условия Sound Effects (elevenlabs.io/sound-effects-terms, ред. 09.10.2026): коммерческое использование — если тариф его разрешает (Starter платный, коммерческая лицензия есть); выход можно использовать только «в сочетании с другим материалом», нельзя распространять отдельными файлами или как библиотеку звуков. Наш случай — подложка внутри ролика | Нет |
| 3 | storage/audio/sfx/tetris-stinger-soft.mp3 (1,6 с), tetris-ding-land.mp3 (1,0 с), tetris-blips-sit.mp3 (0,8 с), tetris-boop-deadpan.mp3 (0,6 с), tetris-whoosh.mp3 (0,6 с), tetris-hit.mp3 (0,48 с), tetris-boing.mp3 (0,6 с) | SFX | ElevenLabs Sound Effects API, `eleven_text_to_sound_v2`, `prompt_influence: 0.5`, 2026-12-13. Промпты ниже | Как п. 2 | Нет |
| 4 | Щелчки поворотов (`click`, `tick`), `blip`, `pop`, `whoosh` (зум в экран), `ding`, `beep_q`, `servo`, тон комнаты (`room_tone: auto`) | Синтетический звук | Процедурный синтез, `src/animation/audio.py` (собственный код) | Собственная работа | Нет |
| 5 | Вся графика: робот-ведущий, сет `studio`, пиктограммы (`blocks`, `lock`, `key`, `paddle`, `dungeon`, `bot`, `dial`), панели, финальная карточка | Графика кодом | `src/animation/` (собственный код). Наше поле блоков без стакана, логотипа и классических цветов фигур | Собственная работа, логотипов и реальных людей нет | Нет |
| 6 | Шрифты Segoe UI Bold, Bahnschrift | Шрифты Windows | Microsoft | Только в растровой графике видео | Нет |

**Промпты SFX (п. 3):**
- stinger: «Soft playful cartoon stinger: a short descending chiptune arpeggio ending on a gentle bell, light comedic 'uh-oh' feel, clean, no voice» (на «и так и не уронила»)
- land: «Bright retro arcade score counter landing ding with a tiny sparkle shimmer, clean, short, no voice» (4003, 104)
- blips: «Three quick cute 8-bit blips rising in pitch, playful retro game pickup sound, clean, no voice» (боты садятся играть)
- boop_dp: «Single flat deadpan low cartoon boop, soft square wave tone, short and dry, comedic, no voice» (финал)
- swish: «Short soft airy cartoon whoosh swipe transition, quick, clean, no voice» (склейки)
- hit: «Soft punchy cartoon thump impact, short, clean, warm low end, no voice» (удар на 4003)
- boing: «Short cute cartoon surprise boing spring chirp, light and playful, clean, no voice» (удивление робота)

**Почему не Eleven Music.** Задание было сделать подложку через Music API (`POST /v1/music`).
У ключа в `.env` нет права `music_generation`, API ответил 401 `missing_permissions`. Для справки:
по условиям Eleven Music (elevenlabs.io/eleven-music-model-specific-terms, ред. 09.10.2026) на
Starter разрешено «All online and offline commercial use… except film, TV, radio, and Studio Games»,
атрибуция не нужна, нельзя дистрибуцию на стриминги. Если владелец включит право у ключа,
подложку можно перегенерировать (скрипт и промпт у монтажа) и заменить файл в `shots.json`.

**Сходство с известными мелодиями.** В промпте нет ссылок на «Тетрис», Korobeiniki и другие
мелодии. По спектрограмме мелодия построена на повторяющемся опорном звуке, вокруг которого
чередуются верхние ноты. Это не похоже на поступенное нисходящее начало Korobeiniki. Проверка
сделана только по спектрограмме, на слух не проверялась: **владельцу или QC прослушать до публикации.**

Чужие видео, фото и логотипы не используются. Реальные люди не изображаются, названия компаний и
моделей звучат только в озвучке и тексте.
