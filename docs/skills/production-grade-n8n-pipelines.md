---
name: production-grade-n8n-pipelines
description: Design production-grade n8n automation pipelines (YouTube upload, Instagram, X/Twitter, blogging, RSS-to-social, multi-platform syndication) and ship them with a professional control-room UI. Use for any "n8n pipeline/workflow/automation" request.
---

# Skill: Production-Grade n8n Pipelines

Source: N8n_Pipeline studio (Next.js UI + generated n8n workflow JSONs).
Universal baseline: [production-grade-repo.md](production-grade-repo.md).

## Design rules for every pipeline
1. **Trigger first, always explicit**: Schedule Trigger (cron string in the
   workflow), Webhook (POST/GET with header-auth placeholder), or manual
   `n8n-nodes-base.manualTrigger` for one-off runs. State it in the README.
2. **Validate before you act**: an `if`/`switch` node after fetch checks
   required fields/URLs; bad payloads go to a `Log / dead-letter` branch
   (Google Sheets / HTTP log), never silently dropped.
3. **AI step is optional and labelled**: OpenRouter HTTP node (free models
   only) with a `MOCK`-friendly fallback — pipelines must still complete
   with template text if no key is configured.
4. **Platform node or API honesty**: use native nodes where they exist
   (YouTube, WordPress, Telegram); use `httpRequest` with documented
   endpoints where they don't (Instagram Graph API, X API v2). Never
   invent node types or parameters — note version-sensitive parts.
5. **Credentials are placeholders**: reference credential names, never ids
   or secrets; list every credential the importer must create in the
   per-pipeline README (`.env.example` mirrors the names).
6. **Idempotency**: dedupe before posting (Sheet/Redis/DB check node),
   deterministic naming (date slugs), overwrite-by-partition thinking.
7. **Notify on failure**: Error Trigger (or catch branch) → Telegram/
   Discord/Slack webhook with pipeline name + run link. Success notify
   only where a human cares (uploads, publishes).
8. **Schedule in UTC**, tiny timeouts on HTTP nodes, retries (2–3, backoff)
   on external calls, max runs/hour sanity caps on polling triggers.

## Canonical pipeline set (build these first)
- `yt-video-uploader` — watch/trigger → validate file+metadata → thumbnail
  → YouTube upload → announce (Telegram/X) → log
- `insta-content-engine` — idea/RSS → AI caption → creative → Graph API
  post → cross-post X → log
- `twitter-thread-factory` — topic (sheet/webhook) → AI thread → queue →
  X API thread → engagement digest
- `blog-publisher` — draft source → AI polish/SEO → WordPress REST post →
  announce socials → log
- `devto-medium-syndicator` — publish once → dev.to API direct; Medium via
  RSS-import/mail gateway (its public API was sunset — say so, don't fake it)
- `multi-platform-blast` — one payload → X, Instagram, LinkedIn, Telegram
- `rss-to-social` — Feed read → dedupe → AI rewrite → X/Telegram
- `shorts-repurposer` — long video → clip (ffmpeg Execute Command node) →
  Shorts/Reels/TikTok upload nodes
- `newsletter-digest` — collect sources → AI summarise → email (SMTP)
- `lead-capture-hub` — Webhook → validate → Sheet/CRM → instant notify

## Workflow JSON hygiene
- Generate JSONs with a committed script (`scripts/generate-workflows.py`),
  never hand-edit exports. Stable node ids (uuid5 from pipeline+step name),
  positions on a 240px grid, `connections` referencing node names exactly.
- Export shape: `{name, nodes[], connections, pinData:{}, meta, settings}`.
  Test: every connection target exists; every pipeline has ≥3 nodes;
  trigger is first; no secret-looking strings anywhere.
- Folder per pipeline: `workflows/<id>/workflow.json` + `README.md`
  (purpose, trigger, credentials table, env vars, import steps, schedule).

## Control-room UI (Next.js + Framer Motion)
- Catalog grouped by category with search/filter; cards show platforms,
  schedule, complexity, step count.
- Detail view: animated step timeline (stagger), download workflow JSON,
  import-to-n8n steps, credential checklist.
- Run simulator: `POST /api/run` creates a job; server executes steps
  sequentially with timestamps (in-memory store, documented as per-instance);
  UI polls `GET /api/jobs/[id]` and animates step states. If
  `N8N_WEBHOOK_URL` is set, the run is also fired at the real n8n webhook
  and labelled as such — never fake a "live" result.
- Motion: transform/opacity only, layoutId pills, spring pops,
  `MotionConfig reducedMotion="user"`, skeletons for loading.
- Production: standalone-conditional output (Vercel native default),
  security headers, `/api/health`, error/not-found pages, CI
  (lint/typecheck/vitest/build/Docker), AGPL licence, benchmarks
  (bundle KB, SSR + API latency, simulated-run duration).
