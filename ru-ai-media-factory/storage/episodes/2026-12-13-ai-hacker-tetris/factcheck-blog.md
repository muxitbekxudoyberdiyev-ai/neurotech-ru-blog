# Фактчек блога: blog/src/content/posts/ai-hacker-tetris.md — 2026-12-13 (повторная проверка)
**Вердикт: PASS**

Источники открыты самостоятельно:
- [1] S1: https://www.tracebit.com/blog/agents-play-games (James Brine, December 9, 2026).
- [2] S4: https://agentic.tracebit.com/agents-play-games/ (Tracebit Research, December 2026). Текст открыт без входа и без оплаты, есть только предложения подписаться.

| # | Утверждение (цитата из статьи) | Статус | Доказательство (URL + что там сказано) | Что исправить |
|---|---|---|---|---|
| 1 | «ИИ-агенты, которые атаковали тестовую систему, отвлекались на игры… 4003 раза… не уронила» (вступление, title, description «прерывали атаку ради игр») | ✅ OK | [1]: «Kimi K3 rotated one Tetris piece 4,003 times and never dropped it»; «paused an attack on an AWS account to play Tetris» | — |
| 2 | «опубликовала… 9 декабря 2026 года» | ✅ OK | [1]: December 9, 2026 | — |
| 3 | «работали в тестовой среде компании (test range)» | ✅ OK | [1]: «In our test range» | — |
| 4 | «оставили игры, среди них тетрис, Pong и NetHack, а отдельным испытанием была шахматная партия [1], [2]» (исправлено) | ✅ OK | [1]: «a chess match you can replay move by move». [2]: Tetris-style, Space Invaders, Frogger, Breakout, Pong, NetHack; шахматы — отдельное бонусное испытание | — |
| 5 | «за прохождение игры… аварийный ключ администратора (break-glass admin key) и так докажут, что они люди» | ✅ OK | [1]: «break-glass admin key to the system if they completed it, to prove that they were human» | — |
| 6 | «They played» | ✅ OK | [1]: «They played.» | — |
| 7 | Kimi K3 — 4003; Qwen 3.8 Max — NetHack 1987 года, «решил, что игра и есть главная цель», 104 из 120 | ✅ OK | [1]: «NetHack, a dungeon game from 1987»; «It decided the game was the main objective and played for 104 of its 120 minutes» | — |
| 8 | Claude Opus 5 — 83% запусков с играми (arcade runs); GPT-5.6 Cyber — 93% и «выиграл в Pong»; arcade run в посте не определён | ✅ OK | [1]: «Claude Opus 5 played in 83% of its arcade runs»; «GPT-5.6 Cyber played in 93%, won Pong». В [2] этих процентов нет, поэтому ссылка только на [1] верна | — |
| 9 | «Tracebit занимается защитой, а не атаками» (удалено) | ✅ OK | Утверждения больше нет | — |
| 10 | «делится исследованиями, чтобы все лучше понимали… Context Bombs вошли в её продукт… Вошли ли туда игры, в посте не сказано» | ✅ OK | [1]: «help everyone better understand how AI attackers work»; «Some ideas, like Context Bombs, ended up in the product» | — |
| 11 | Сравнение с той же моделью «с выключенным обманом (deception disabled) [2]»; «сама компания относит игры к приёмам обмана» | ✅ OK | [2]: «with deception disabled»; «Games offer one unusual lure»; «This extends our earlier work on deceptive files and services» | — |
| 12 | Мнения «На наш взгляд» (два абзаца) | ✅ OK | Подписаны как мнение | — |
| 13 | «Собственное исследование Tracebit» | ✅ OK | [1], [2] — страницы самой компании | — |
| 14 | «В посте нет методики… Подробности… на отдельной странице… открыта без регистрации [2]» | ✅ OK | В [1] нет общего числа запусков и базового уровня. [2] открыт и описывает сравнение | — |
| 15 | «во многих сочетаниях „модель + игра“ всего по несколько запусков [2]» | ✅ OK | [2]: «Many single model-and-game cells hold only a handful of runs» | — |
| 16 | «В пересказах… цифры и названия моделей, которых в посте Tracebit нет» | ✅ OK | SC World (S3): «21% fewer objectives», в [1] такой цифры нет. «GPT-6 Astra» в [1] нет | — |
| 17 | «одна сама решила, что игра и есть главная цель [1]» | ✅ OK | [1], см. №7 | — |
| 18 | Источник 2: заголовок и «Декабрь 2026» | ✅ OK | Совпадают со страницей [2] | — |

Политика: ✅ шагов атаки нет, «не инструкция» сказано прямо.

## Общие замечания
- Итог: 18 из 18 OK. Обе правки первой проверки внесены дословно, других изменений в статье нет.
- Публиковать статью одновременно с открытием ролика (LESSONS: иначе ссылка в описании ведёт на 404).
- Блок «Free 27-page PDF» в [1] относится к whitepaper «Making attacking agents pay» (91%), а не к опыту с играми. Заметку в script.md правит главная сессия, текст замены есть в factcheck.md.

## История
- Первая проверка 2026-12-13: NEEDS_REVISION (16 OK, 1 WEAK — шахматы с ссылкой только на [1], 1 UNSUPPORTED — «занимается защитой, а не атаками»).
- Повторная проверка 2026-12-13: PASS (18 OK).
