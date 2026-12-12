# Фактчек статьи блога: blog/src/content/posts/gpt-6-3-astra.md (выпуск 2026-12-13-gpt-6-3-astra) — 2026-12-13
**Вердикт: NEEDS_REVISION**

Итог: ✅ OK — 21 · ⚠️ WEAK — 2 · ❌ WRONG — 0 · ❓ UNSUPPORTED — 0 (и 1 подписанное мнение)

Сам открыл 2026-12-13: S1 https://openai.com/index/introducing-gpt-6-3-astra/; S6 https://developers.openai.com/api/docs/guides/persistent-reasoning.md и https://developers.openai.com/api/docs/guides/latest-model.md. S2–S5 сверены по проверке сценария, тоже 2026-12-13.

| # | Утверждение (цитата из статьи) | Статус | Доказательство (URL + что именно там сказано) | Что исправить |
|---|---|---|---|---|
| 1 | «11 декабря 2026 года OpenAI начала выкатывать новую модель GPT-6.3 Astra» (стр. 14, 18) | ✅ OK | S3 Fortune, 11.12.2026: «rolling out starting today in ChatGPT and Codex». S4 VentureBeat, 11.12.2026: выкатка началась в тот же день. | — |
| 2 | «может работать над одной задачей часами, до суток» (стр. 14; title, description) | ✅ OK | S1: «work independently for hours»; S6 latest-model: «can work for up to 24h». Формулировка «до суток» выдержана везде, «больше суток» нигде нет. | — |
| 3 | «флагманская модель „для программирования, визуального дизайна и профессиональной работы“» [6] | ✅ OK | S6 latest-model: «our flagship model for coding, visual design, and professional work». | — |
| 4 | «в API у неё идентификатор `gpt-6.3-astra`» [6] | ✅ OK | S6 latest-model: `gpt-6.3-astra`; S1 и S3 — то же. | — |
| 5 | «больше времени на одну задачу, чем она тратит обычно, даже на … (max effort)» [1] | ✅ OK | S1: «more time to work on a single request than it would typically spend, even at max effort». | — |
| 6 | Список: пробует, проверяет допущения, «использует то, что узнала на каждой попытке…» [1], [6] | ✅ OK | S6 persistent-reasoning: «question its assumptions and use what it learns from each attempt to improve the next»; S1 — то же. | — |
| 7 | «может работать самостоятельно часами… предел — до 24 часов на задачу… единственное допустимое значение дедлайна — `"24h"`» | ✅ OK | S1: «for hours»; «up to 24 hours per problem». S6: `"24h"` — «the only supported value». | Мелочь, необязательно: «в документации указан предел» стоит со ссылкой [1], а [1] — пресс-релиз. Лучше «в документации [6] и в описании тестов [1]». |
| 8 | «78,5% на наборе сложных исследовательских задач по математике, … на максимальном обычном уровне — 67,3%» [1] | ✅ OK | S1: «scored 78.5% on a set of difficult mathematical research problems», «up from 67.3% at max effort» (до 24 ч на задачу). Атрибуция «по данным OpenAI» и пометка про отсутствие независимой проверки есть. | — |
| 9 | Persistent: «Codex и Responses API»; «в API… бета» | ✅ OK | S1: «Codex and the Responses API»; S6: «Persistent reasoning is in beta in the Responses API». | — |
| 10 | «документация советует фоновый режим (background mode)… результат забирают позже» | ✅ OK | S6: «For long requests, consider background mode so you can poll for the result». | — |
| 11 | «Persistent может увеличить расход токенов и стоимость» | ✅ OK | S6: «Persistent reasoning can increase token usage and cost». | — |
| 12 | «В обычном окне ChatGPT этот режим источники не упоминают.» | ✅ OK | В S1, S2, S4 и S6 Persistent указан только для Codex и Responses API. | — |
| 13 | «замечает интонацию и фоновые звуки, которые в расшифровке потерялись бы» [1], [2] | ⚠️ WEAK | S1: «changes in a speaker's tone and background sounds a transcript might miss». «Might miss» — это «может упустить», а «потерялись бы» звучит как гарантия. | Заменить «Поэтому она замечает интонацию и фоновые звуки, которые в расшифровке потерялись бы [1], [2].» на «Поэтому она замечает смену интонации и фоновые звуки, которые расшифровка может упустить [1], [2].» |
| 14 | «замечает движения, слишком мелкие для отдельных стоп-кадров, и сопоставляет звуки с тем, что происходит в кадре» [1], [3] | ✅ OK | S1: «movements too subtle to notice in still frames»; звуки сопоставляются с действием на экране. S3: «a transcript or still frames would miss». | — |
| 15 | «понимание звука и видео выкатывается в ChatGPT и Codex, а разработчики получают его через Responses API и Agents API» [1] | ✅ OK | S1: «rolling out» в ChatGPT и Codex; «through the Responses API and the Agents API». | — |
| 16 | «The Decoder уточняет, что выкатка постепенная [2], так что функция может появиться не у всех сразу» (стр. 50) и «Звук и видео могут прийти позже, выкатка постепенная [2]» (стр. 82) | ⚠️ WEAK | Только один B-источник (S2 «rolling out gradually»), и другой B ему противоречит. S4 VentureBeat: «Native audio and video uploads work immediately in ChatGPT and Codex». В S1 только «rolling out». На стр. 82 это подано уже как факт. | Стр. 50 — заменить «The Decoder уточняет, что выкатка постепенная [2], так что функция может появиться не у всех сразу.» на «Сроки описывают по-разному: The Decoder пишет о постепенной выкатке [2], VentureBeat — что загрузка аудио и видео работает сразу [4]. Если функции у вас пока нет, стоит подождать.» Стр. 82 — заменить «Звук и видео могут прийти позже, выкатка постепенная [2].» на «Звук и видео OpenAI тоже выкатывает [1], поэтому они могут появиться не сразу.» |
| 17 | «в Terminal-Bench 4.1 (агентное программирование) GPT-6.3 Astra набрала 67,3%» [1] | ✅ OK | Таблица S1: «Terminal-Bench 4.1 (Agentic coding) — 67.3%». Атрибуция и оговорка есть. Совпадение с 67,3% в п. 8 реальное, это разные метрики. | — |
| 18 | Цены API $8 / $0,40 / $40 за 1 млн токенов, «не изменились по сравнению с GPT-6.2 Astra» [1] | ✅ OK | S1: «unchanged from GPT-6.2 Astra»; input $8, cached input $0.40, output $40. Подтверждено и S3 (Fortune). | — |
| 19 | «для пользователей Plus, Pro и Business лимит … увеличен втрое по сравнению с GPT-6.2 Astra» [1] | ✅ OK | S1: «by 3x compared to GPT-6.2 Astra» для «ChatGPT Plus, Pro, and Business users»; S2 и S3 — то же. | — |
| 20 | Тарифы: Plus, Pro, Business, Edu, Enterprise [1], [2], [3] | ✅ OK | S1: «all Plus, Pro, Business, Edu, and Enterprise users»; S2, S3 — то же. | — |
| 21 | «Бесплатного тарифа (Free) в этом списке нет: он не упомянут ни в одном из источников» | ✅ OK | Free не упомянут в S1–S4. Есть оговорка «не значит, что никогда». | — |
| 22 | «России нет в списке стран и территорий, где официально доступны ChatGPT и API OpenAI» [5]; «официально ChatGPT здесь недоступен» | ✅ OK | S5 «ChatGPT and OpenAI API supported countries and territories»: России в списке нет. | — |
| 23 | «Astra должна появиться у вас по мере выкатки» (платные тарифы) [1] | ✅ OK | S1: выкатка «to all Plus, Pro, Business, Edu, and Enterprise users». | — |
| — | «На наш взгляд… ИИ становится не собеседником… а исполнителем… Это мнение редакции» | мнение | Подписано как мнение. | — |

## Общие замечания
- Все 13 новых фактов сверены с S1 и S6 напрямую: цифры (78,5%, 67,3%, $8/$0,40/$40, 3x), формулировки и идентификатор совпадают. Ничего не взято только из пересказа.
- Атрибуция «по данным OpenAI» стоит у всех цифр компании: математика, Terminal-Bench, цены, лимиты.
- «До суток» выдержано в title, description, лиде и в разделе о Persistent.
- Подбор бенчмарков: из таблицы S1 (9 строк, сравнение с моделями Anthropic и Google) взята одна строка без сравнения с конкурентами, с оговоркой. Это допустимо, ложного сравнения нет.
- После двух правок (п. 13 и п. 16) статью можно ставить на PASS.

## Правки применены (главная сессия, 2026-12-13)
Все ⚠️ исправлены дословно по формулировкам фактчекера; замены проверены (каждая найдена ровно 1 раз). Итог → **PASS**.
