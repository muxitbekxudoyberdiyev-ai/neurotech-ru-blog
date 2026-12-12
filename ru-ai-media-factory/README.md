# RU AI Media Factory

Starter repository for an original Russian-language AI & technology YouTube channel (Shorts + long-form).

## Status
Initial scaffold only. External integrations are stubs. No video is uploaded or published until credentials, tests, and safety gates are configured.

## Requirements
Windows 11 / macOS / Linux, Python 3.12+, Git, Claude Code, FFmpeg (production stage).

## Quick start (Windows PowerShell)
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
Copy-Item .env.example .env
python -m src.main status
```

If PowerShell blocks activation:
```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## Start Claude Code
From the repository root:
```powershell
claude
```
Then ask:
"Read CLAUDE.md and the project structure. Implement Phase 1: a working research pipeline with source collection interfaces, topic scoring, persistence, tests, and a dry-run CLI. Do not implement publishing yet. Use the trend-researcher and competitor-analyst subagents."

## Roadmap
1. Research MVP: RSS + public YouTube metadata + topic scoring.
2. Editorial: Russian scripts, source ledger, fact-checking.
3. Production: narration, visual asset tracking, FFmpeg.
4. Quality gates: technical, originality, and policy checks.
5. YouTube OAuth and private upload.
6. Analytics feedback loop.
7. Docker deployment, scheduler, monitoring, backups.

Never commit .env, OAuth secrets, or token files.
