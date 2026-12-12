# RU AI Media Factory

Build an original Russian-language AI & technology YouTube channel with Shorts and long-form videos.

## Safety and quality rules
- Never download and re-upload another creator's video as our own.
- Use original scripts, commentary, explanations, comparisons, and licensed/original visuals.
- Keep source URLs and evidence for factual claims. Never invent product features, prices, dates, benchmarks, or quotes.
- Keep API keys and OAuth tokens out of source control and logs.
- Start with dry-run/private uploads. Enable public auto-publishing only after integration tests and quality gates pass.
- Reject videos with failed technical checks, missing sources, unclear asset rights, or policy concerns.
- Avoid repetitive, mass-produced templates with little educational value.
- Respect platform API terms, rate limits, copyright, and disclosure requirements.

## Engineering conventions
- Python 3.12+, type hints, structured logging, small modules.
- Provider integrations behind interfaces; tests mock external APIs.
- Scheduled jobs must be idempotent.
- Main Claude Code session owns architecture; use specialist agents for bounded tasks.

## Pipeline
Research -> topic scoring -> original script -> fact check -> narration/visuals -> FFmpeg render
-> quality gates -> private upload/scheduling -> analytics feedback.
