# Источники: 2026-12-13-gpt-6-3-astra

| S# | Издатель | Заголовок | Дата | URL | Уровень |
|---|---|---|---|---|---|
| S1 | OpenAI | Introducing GPT-6.3 Astra | 2026-12-11 (на странице точной даты нет, только «2026» и «starting today»; день выхода по S3 и S4) | https://openai.com/index/introducing-gpt-6-3-astra/ (немецкая версия: https://openai.com/de-DE/index/introducing-gpt-6-3-astra/) | A |
| S2 | The Decoder | OpenAI launches GPT-6.3 Astra with direct audio-video processing and a day-long persistent mode | 2026-12-11 | https://the-decoder.com/openai-launches-gpt-6-3-astra-with-direct-audio-video-processing-and-a-day-long-persistent-mode/ | B |
| S3 | Fortune | OpenAI launches new flagship model GPT-6.3 Astra | 2026-12-11 | https://fortune.com/2026/12/11/openai-launches-new-frontier-model-gpt-6-3-ceo-sam-altman-says-it-is-not/ | B |
| S4 | VentureBeat | OpenAI launches GPT-6.3 Astra with native audio-video perception and 24-hour Persistent mode | 2026-12-11 | https://venturebeat.com/technology/openai-launches-gpt-6-3-astra-with-native-audio-video-perception-and-24-hour-persistent-mode | B |
| S5 | OpenAI Help Center | ChatGPT Supported Countries | ~2026-12-02 (на странице «Updated: 11 days ago») | https://help.openai.com/en/articles/7947663-chatgpt-supported-countries | A |
| S6 | OpenAI (документация для разработчиков) | Persistent reasoning (guide); также Latest model guide | дата публикации не указана; проверено 2026-12-13 | https://developers.openai.com/api/docs/guides/persistent-reasoning.md (также https://developers.openai.com/api/docs/guides/latest-model.md) | A |

## Проверка (script-writer, 2026-12-13)
- S1 открыт 2026-12-13 (англ. и нем. версии, содержание совпадает). Подтверждено: Persistent mode в Codex и Responses API, «can work independently for hours, sometimes for more than a day», «up to 24 hours per problem»; модель «questions its own assumptions» и использует опыт прошлых попыток; звук обрабатывается напрямую как токены, ловит смену тона и фоновые звуки, которые теряются в расшифровке; видео: движение и связь звука с действием в кадре; доступ в ChatGPT и Codex для Plus, Pro, Business, Edu, Enterprise; API `gpt-6.3-astra`.
- Дата выхода 11 декабря: S3 («rolling out starting today», статья 2026-12-11) и S4 («due to begin rolling out GPT-6.3 Astra today», 2026-12-11).
- S5 открыт 2026-12-13: России в списке поддерживаемых стран нет.
- S6 открыт 2026-12-13: «Persistent reasoning is in beta in the Responses API»; дедлайн `"24h"` — «the only supported value». Latest model guide (по фактчеку): «can work for up to 24h». S1 же пишет «sometimes for more than a day». Из-за этого расхождения в ролике осторожная формулировка «до суток».
- Постепенная выкатка звука и видео («gradually») — по S2. В S1 только «rolling out».
- Не используется в ролике: уровень галлюцинаций 64% по Artificial Analysis (только S2, один B-источник); цитаты Альтмана (в S3 и S4 разные цитаты, общей нет).
