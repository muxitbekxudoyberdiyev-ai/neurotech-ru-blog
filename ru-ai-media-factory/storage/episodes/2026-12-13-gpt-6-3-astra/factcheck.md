# Фактчек: 2026-12-13-gpt-6-3-astra — 2026-12-13 (повторная проверка после правок)
**Вердикт: PASS**

Итог: ✅ OK — 13 · ⚠️ WEAK — 0 · ❌ WRONG — 0 · ❓ UNSUPPORTED — 0 (и 1 подписанное мнение)

Источники S1–S6 открыты 2026-12-13 самостоятельно. S1 повторно открыт, чтобы проверить новую фразу в сц. 3.

| # | Утверждение (цитата из сценария) | Статус | Доказательство (URL + что именно там сказано) | Что исправить |
|---|---|---|---|---|
| 1 | Сц. 1: «может работать над одной задачей часами — до суток» | ✅ OK | S1 https://openai.com/index/introducing-gpt-6-3-astra/: «work independently for hours»; «up to 24 hours per problem». S6 https://developers.openai.com/api/docs/guides/latest-model.md: «can work for up to 24h». persistent-reasoning.md: дедлайн `"24h"` — «the only supported value». S1 местами пишет «sometimes for more than a day»; «до суток» — более осторожная версия, преувеличения нет. | — |
| 2 | Сц. 1, надпись: «Часами — до суток на задачу»; таймер останавливается на 24:00 | ✅ OK | См. п. 1. Слово «часами» сохраняет мысль, что сутки — это верхняя граница, а не норма. | — |
| 3 | Сц. 2: «Это GPT-6.3 Astra» | ✅ OK | S1 — страница «Introducing GPT-6.3 Astra». S6 latest-model: `model: gpt-6.3-astra`. | — |
| 4 | Сц. 2: «её начали выкатывать 11 декабря»; карточка «11.12.2026» | ✅ OK | S3 (Fortune, 11.12.2026): «rolling out starting today in ChatGPT and Codex». S4 (VentureBeat, 11.12.2026): выкатка началась в тот же день. Два B; в S1 даты нет. | — |
| 5 | Сц. 3: «Всё дело в режиме Persistent» | ✅ OK | S1 и S6: «Persistent mode gives Astra more time to work on a single…». | — |
| 6 | Сц. 3: «Обычно времени на задачу меньше.» [S1] | ✅ OK | S1 дословно: «more time to work on a single request than it would typically spend, even at max effort». S2: больше, чем при «Max». Фраза точная и не говорит, что обычный ChatGPT не рассуждает. Визуал (короткий таймер против длинного) подаче соответствует. | — |
| 7 | Сц. 3: «пробует, проверяет свои допущения и использует опыт прошлых попыток» | ✅ OK | S1: «questioning its assumptions and using what it learns from each attempt to improve the next». | — |
| 8 | Сц. 4: «Этот режим есть в Codex и в API.» | ✅ OK | S1: Persistent в «Codex and the Responses API». S4: «Persistent mode is live in Codex and the Responses API». S6: «in beta in the Responses API». ChatGPT не упоминается ни в одном источнике. Сцена это и не утверждает. | — |
| 9 | Сц. 5: «слышит звук напрямую, без перевода в текст, и замечает интонацию» | ✅ OK | S1: «process sound directly as tokens», без расшифровки; замечает смену тона говорящего. S2: «directly as tokens… instead of relying on transcripts». | — |
| 10 | Сц. 5: «Видео тоже понимает — вместе со звуком.» | ✅ OK | S1: замечает мелкие движения и сопоставляет звуки с действием в кадре. S3: «a transcript or still frames would miss». | — |
| 11 | Сц. 6: «В ChatGPT — тарифы от Plus до Enterprise» | ✅ OK | S1: «all Plus, Pro, Business, Edu, and Enterprise users» в ChatGPT и Codex. S2 и S3 — тот же список. | — |
| 12 | Сц. 6: «бесплатного в списке нет»; на экране серая строка «Free — не упомянут»; надпись «Free в списке нет» | ✅ OK | Free не упомянут в S1, S2, S3 и S4. Подача больше не сильнее источника. | — |
| 13 | Сц. 6: «В России ChatGPT официально недоступен.»; плашка «Россия: нет в списке стран» | ✅ OK | S5 https://help.openai.com/en/articles/7947663-chatgpt-supported-countries: страница «ChatGPT and OpenAI API supported countries and territories», «Updated: 11 days ago». России в списке нет. | — |
| — | Сц. 7: «На наш взгляд, ИИ становится не собеседником, а исполнителем» | мнение | Подписано в озвучке и плашкой «мнение редакции». Соответствует стандарту, п. 2. | — |

## Общие замечания
- **Таблица = текст для озвучки:** все 7 сцен совпадают дословно, проверено после правок. Объём около 96–97 слов при норме 80–120.
- Все четыре WEAK из прошлого отчёта исправлены. Обе необязательные правки (сц. 3 и сц. 4) тоже внесены корректно. Вариант автора «Обычно времени на задачу меньше» точнее моего прежнего «думает минуты»: у той фразы не было источника.
- Заметки для монтажа согласованы с источниками: в «Блоке 1» лимит 24 часа, «Блок 5» ссылается на S2, в «Блоке 6» нет зачёркивания и нет «только платные».
- Косметика, на эфир не влияет: в `sources.md` у S5 указан заголовок «ChatGPT Supported Countries», а на странице сейчас «ChatGPT and OpenAI API supported countries and territories».
- Для SEO и превью: в заголовке файла написано «работает над задачей сутки». В названии ролика лучше писать «до суток», а не «больше суток».
- Актуальность на 2026-12-13: GPT-6.3 Astra в документации OpenAI указана как последняя модель.
