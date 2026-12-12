---
name: video-production
description: End-to-end workflow for producing one NeuroTech RU episode (Short or long-form) with the specialist agents - from topic selection through script, fact-check, packaging, edit, QC and private upload. Use when asked to make a video, an episode, a Short, or to find the next topic.
---

# Производство выпуска NeuroTech RU

Главная сессия — главный редактор: выбирает тему, запускает агентов, принимает решения,
ведёт `status.json`. Стандарт: `ru-ai-media-factory/docs/EDITORIAL_STANDARDS.md`.

## 0. Тема

1. Если свежего (сегодняшнего) отчёта нет — запусти **параллельно** `trend-researcher` и
   `competitor-analyst` (обзор ниши).
2. Выбери тему: высокий score, `source_quality ≥ 5`, есть свой угол, не повторяет
   выпуски за 30 дней (`storage/episodes/`).
3. Создай `storage/episodes/<id>/`, `brief.md` (тема, формат, обещание зрителю, угол,
   ключевые источники), `sources.md` (таблица `| S# | Издатель | Заголовок | Дата | URL | Уровень |`),
   `status.json` со `stage: "brief"`.

## 1. Сценарий → фактчек (цикл до PASS, максимум 3 итерации)

1. `script-writer` → `script.md`. `stage: "script"`.
2. `fact-checker` → `factcheck.md`. `stage: "factcheck"`.
3. `NEEDS_REVISION` → снова `script-writer` (правки) → снова `fact-checker`.
   `FAIL` или 3 неудачи → тема снимается, причина в `status.json`.

## 2. Упаковка (параллельно, только после PASS)

Запусти одновременно: `seo-packager` → `seo.md`, `thumbnail-designer` → `thumbnail.md`,
`blog-writer` → `blog/src/content/posts/<slug>.md` (`draft: true`). `stage: "package"`.

## 3. Производство

1. Озвучка «Полного текста для озвучки» → `storage/audio/<id>.wav` (TTS-провайдер из `.env`).
2. Фон превью по промпту → `storage/videos/<id>/thumbnail.png`, текст накладывается кодом.
3. `video-editor` → `edit.md`, `assets.md`, рендер `storage/videos/<id>/final.mp4`,
   технические проверки. `stage: "edit"` → `"render"`.

## 4. Контроль

`quality-controller` → `qc.md`. `BLOCK` → вернуть ответственному агенту, повторить QC.
`stage: "qc"`.

## 5. Загрузка

- Только при `factcheck = PASS` и `qc = PASS`.
- Загрузка **приватно** (`PUBLISH_MODE`, `YOUTUBE_DEFAULT_PRIVACY` из `.env`),
  не больше `MAX_DAILY_UPLOADS` в день. `stage: "uploaded"`, записать `youtube_video_id`.
- Подготовить `instagram.md` (подпись без ссылок, источники текстом, раскрытие синтетического
  голоса, хэштеги). В Instagram нет приватной загрузки, поэтому до публикации туда ничего не идёт.
- Сообщить владельцу: ссылка на приватное видео в Studio, название, превью, вердикты,
  подпись для Instagram.
- Публикация — после подтверждения владельца, **всегда одновременно на YouTube и в Instagram**
  (правило владельца 2026-12-13): YouTube → «Открытый доступ» и сразу Reels в Instagram
  (аккаунт neurotech_ru, формат 9:16, метка «Создано с помощью ИИ»). Статья → `draft: false`
  + ссылка на видео, коммит и пуш блога. `stage: "published"`, в `status.json` записать
  `youtube_video_id` и `instagram`.

## Пока нет интеграций

Если нет FFmpeg, TTS или YouTube API — пройди шаги 0–2, остановись и сообщи, чего не хватает.
Ничего не публикуй вручную через браузер без явной просьбы владельца.
