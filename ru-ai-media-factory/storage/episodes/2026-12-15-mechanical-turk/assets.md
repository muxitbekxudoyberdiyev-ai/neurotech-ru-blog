# Ассеты: 2026-12-15-mechanical-turk (финальный рендер v2, doodle-shorts-remotion)

Описывает ИМЕННО финальный рендер `storage/videos/2026-12-15-mechanical-turk/final.mp4`.
`audio-sources.md` относится к v1 (голос atempo 1.12, 42,2 с, SFX turk-*) — в этом ролике v1-голоса и SFX нет.

| Ассет | Файл | Источник / права | Как использован |
|---|---|---|---|
| Голос | `storage/audio/2026-12-15-mechanical-turk-v2.mp3` (сырой: `…-v2_raw.mp3`) | ElevenLabs TTS, платный план владельца; голос Dmitry `hU3rD0Yk7DoiYULTX1pD`, `eleven_multilingual_v2`, speed 1.2, stability 0.35, style 0.45; теги [..] вырезаны перед синтезом; затем ffmpeg atempo 1.15 → 53,2 с | в ролике как `doodle/public/voice.mp3`, громкость 1.0 |
| Тайминги слов | `doodle/audio/words.json` (из alignment ElevenLabs, /1.15) | свои | субтитры `doodle/src/plan.json` (tools/plan.mjs) |
| Музыка | `storage/audio/music/2026-12-15-turk-bed.mp3` (30 с) | ElevenLabs Sound Effects API (eleven_text_to_sound_v2), промпт в audio-sources.md, оригинальная генерация, платный план | склеена ×3 с кроссфейдом 2 с → `doodle/public/music.wav` (≈86 с), в ролике обрезана до 54 с, громкость 0.11, fade in/out |
| SFX | — | — | нет (правило навыка doodle-shorts-remotion: только голос и музыка) |
| Графика | `doodle/src/Video.tsx`, `kit.tsx`, `doodle.ts` | собственный код: персонажи-дудлы нарисованы Canvas 2D, предметы и локации — примитивы three.js; без сгенерированных, стоковых или чужих изображений, без логотипов и портретов реальных людей | 11 шотов, 5 локаций |
| Шрифт субтитров | Montserrat Black 900 | Google Fonts, SIL Open Font License 1.1 | `@remotion/google-fonts/Montserrat` |
| Шрифт табличек | Arial Black / Arial (системный) | системный шрифт Windows в браузере рендера, растеризуется в текстуру | `Sign` в kit.tsx |
| Движок | Remotion 4.0.250, three 0.169, @react-three/fiber, postprocessing | Remotion: бесплатно для частных лиц и команд ≤3 человек (Remotion License); three.js — MIT | рендер через установленный Chrome |

Таблички в кадре (тексты сверены в factcheck-v2 п. 24): «ДВОР ИМПЕРАТРИЦЫ», «ШАХМАТНЫЙ ТУРОК», «ПАРИЖ · АНГЛИЯ · США», «КУКЛЫ», «МУЗЕЙ · ФИЛАДЕЛЬФИЯ · 1854», «MECHANICAL TURK · 2005», «MECHANICAL TURK», «ДАННЫЕ ДЛЯ ИИ», «КОТ? / МАШИНА? / ПЁС?», «ЗАКРЫТО 30.09.2026». Логотипа Amazon нет.
