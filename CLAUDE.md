# NeuroTech RU

Russian-language AI/tech media project: YouTube channel `@neurotech-ru`
(channel ID `UCUDA1lc9EYYHGnd-PLk1W0g`) plus the blog in `blog/`, published at
https://muxitbekxudoyberdiyev-ai.github.io/neurotech-ru-blog/.

## Layout
- `ru-ai-media-factory/`: Python production pipeline. Its `CLAUDE.md` holds the safety rules,
  and `docs/EDITORIAL_STANDARDS.md` is the editorial standard that every agent follows.
- `blog/`: Astro (AstroPaper) blog. Run pnpm through `npx pnpm@11.3.0`; it is not installed globally.
- `.claude/agents/`: specialist agents (trend-researcher, competitor-analyst, script-writer,
  fact-checker, seo-packager, thumbnail-designer, blog-writer, video-editor, quality-controller,
  voice-director, motion-designer).
- `.claude/skills/video-production/`: end-to-end episode workflow. Use it to make a video.

## Rules
- The main session is the editor-in-chief: it picks topics, delegates bounded tasks to
  agents and owns `status.json`.
- Nothing goes public without fact-check PASS, QC PASS and the owner's approval until
  auto-publishing is explicitly enabled. Uploads are private by default.
- The repo is public and uses SHA-256 git objects: GitHub Actions must use current
  majors (checkout@v7+, setup-node@v7, pnpm/action-setup@v6).
- Never commit `.env`, `secrets/`, OAuth tokens or rendered media.
