# NeuroTech RU: блог

Сайт-блог канала NeuroTech RU. Сделан на теме [AstroPaper](https://github.com/satnaing/astro-paper)
v7.2.1 (MIT, см. [LICENSE](LICENSE)), переведён на русский и оформлен по
[брендбуку](../ru-ai-media-factory/brand/BRAND_GUIDE.md).

## Команды

```powershell
npx pnpm@11.3.0 install   # зависимости
npx pnpm@11.3.0 dev       # локально: http://localhost:4321/neurotech-ru-blog/
npx pnpm@11.3.0 build     # проверка типов + сборка + поисковый индекс
```

## Где что лежит

| Путь | Что |
|---|---|
| `astro-paper.config.ts` | Название, описание, соцсети, часовой пояс |
| `src/content/posts/` | Статьи (Markdown/MDX). Файлы и папки с `_` не публикуются |
| `src/content/pages/about.md` | Страница «О проекте» |
| `src/i18n/lang/ru.ts` | Русские подписи интерфейса |
| `src/styles/theme.css` | Цвета бренда |

## Формат статьи

```yaml
---
title: "Заголовок"
description: "1–2 предложения для поиска и соцсетей"
pubDatetime: 2026-12-12T12:00:00+03:00
tags: [нейросети, обзоры]
featured: false   # true: показывать в блоке «Главное»
draft: false      # true: не публиковать
---
```

К каждой статье о ролике добавляется раздел «Источники» со ссылками на первоисточники.

## Публикация

При пуше в `main` workflow `.github/workflows/blog.yml` собирает сайт и выкладывает его на
GitHub Pages: `https://muxitbekxudoyberdiyev-ai.github.io/neurotech-ru-blog/`.
Один раз нужно включить: Settings → Pages → Source: **GitHub Actions**.

Для своего домена задайте `BLOG_BASE=/` и поменяйте `site.url` в `astro-paper.config.ts`.
