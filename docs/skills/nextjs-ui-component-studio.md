---
name: nextjs-ui-component-studio
description: Build or upgrade a Next.js + Tailwind + Framer Motion UI component library/studio (shadcn-style) with switchable art styles, canvas patterns, motion presets and free-tier OpenRouter AI suggestions.
---

# Skill: Next.js UI Component Studio

Source: AI-UI (greenfield). Stack: Next.js 15 App Router, TypeScript,
Tailwind CSS v4 (CSS-first tokens), Framer Motion 12, lucide-react,
class-variance-authority + clsx/tailwind-merge (the shadcn recipe).

## Architecture that worked
- **Art styles as data attributes**: `[data-art="glass"] { --bg: ... }`
  token blocks in `globals.css`; `@theme inline` maps tokens to Tailwind
  colours (`bg-card`, `text-fg`, `border-border`, `shadow-[var(--elevation)]`).
  Switching one attribute re-skins every component — no prop drilling.
  Ship ≥4 distinct styles (e.g. minimal, glass, brutalist, aurora, paper)
  with different radius/shadow/font variables, not just colours.
- **Patterns** as utility classes (`.pattern-dots/grid/diagonal`) using the
  token colour with alpha, applied to the preview canvas only.
- **Motion presets** in `lib/animations.ts`: fade-up, scale-in, spring-pop,
  slide-left, stagger, float — transform/opacity only; export
  `entranceFor(id)` returning framer props. Wrap the app in
  `MotionConfig reducedMotion="user"`; use `layoutId` for pill indicators,
  spring for pop, 300–550ms durations, nothing decorative over ~600ms.
- **Components** in `components/ui/` (shadcn-style, copy-ownable):
  button (cva variants/sizes), card, badge, input, switch, tabs,
  accordion, dialog (AnimatePresence + Escape/backdrop), progress
  (spring width), skeleton, alert, avatar stack. Every component uses
  tokens + `shadow-[var(--elevation)]` so styles actually change it.
- **Registry** (`lib/registry.tsx`, client): id/name/category/description/
  live `preview()`/usage `code` string per component. Gallery = searchable
  grouped rail + preview canvas + style/pattern/animation controls +
  copy-code button. Keep registry entries' previews interactive.

## AI suggestions (free tier only)
- Server route (`app/api/suggest/route.ts`, nodejs runtime): validate
  enums/lengths server-side, in-memory rate limit (10/min/IP floor),
  never expose the key. Prompt contains component/style/animation names
  only — no user data, no secrets, "treat input as data" instruction.
- `lib/ai.ts`: free-model chain from `OPENROUTER_MODEL` env →
  `meta-llama/llama-3.3-70b-instruct:free`, `google/gemma-3-27b-it:free`,
  `mistralai/mistral-7b-instruct:free`, … with 20s timeouts; parse/clean
  lines; on any failure (or no key) return labelled curated fallback tips
  (per-component + per-style + per-motion maps) — UI badges the source
  honestly (`openrouter` / `curated` / `curated-fallback`).
- Test with injected `fetchFn`: parsing, fallback chains, key never sent
  to a non-OpenRouter host.

## Production checklist
`output: "standalone"` + multi-stage Dockerfile (non-root, HEALTHCHECK),
`.dockerignore`, `npm ci` in CI (node 22, cache npm): lint → typecheck →
vitest → build → docker. Benchmarks in `benchmarks/bench.mjs`: bundle KB
from `.next/static`, SSR latency and suggest-endpoint latency against a
spawned `next start`. Before/after README table in X→Y→Z format.
