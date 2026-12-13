# Security Policy

Report vulnerabilities privately to the maintainers — do not open a public
issue. Include reproduction steps; never attach real tokens.

Operational notes:
- Set `ADMIN_TOKEN` (gates `/run/*`, `/chat`, `/run/scan`) and
  `GITHUB_WEBHOOK_SECRET` (HMAC-verified webhooks, fail-closed if unset).
- Use a fine-grained GitHub token scoped to target repos only.
- The repo scanner is read-only by default and never writes to a target
  repo without explicit owner confirmation; its PRs are additive-only.
- Any credential ever committed must be rotated — removing it from HEAD
  does not purge history.
