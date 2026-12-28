# Telegram bot on Cloudflare

Hosting preparation only; bot functionality is NOT accepted for release.
The existing client calls `/api/bot/*`, which the current FastAPI backend does
not expose. Hosting cannot fix that contract. The Worker defaults BOT_ENABLED
to false and returns 503; do not register a Telegram webhook yet.

## Target

Telegram → authenticated HTTPS webhook → Cloudflare Worker → Python Container
→ `https://api.splitllm.com`. No long polling or old hosting dependency.
The existing Python Telegram handlers are retained. Receipt selection now
references the original Telegram message instead of an ephemeral local file.

## Functional gates before activation

- [ ] Add authenticated app-side Telegram linking/unlinking: short-lived,
      single-use code tied to the logged-in account; never trust a typed user ID.
- [ ] Implement `/api/bot/*` adapters with service-secret verification AND a
      verified Telegram-to-account mapping. Never send a Firebase Admin credential
      to the bot or accept a Telegram ID as authorization by itself.
- [ ] Add durable idempotency for Telegram `update_id` at the expense-write
      boundary; Telegram retries webhooks. In-memory deduplication is inadequate.
- [ ] Confirm API response shapes for groups/friends/stats/dues/receipt writes.
- [ ] Test restart-between-photo-and-group-selection, webhook retries, invalid
      secret, unlinked account, revoked account and one real receipt.
- [ ] Ensure handler/backend errors return failure for retriable updates;
      the existing PTB error-handling behavior needs acceptance testing.

## Deploy after those gates

1. Workers Paid + Docker + Node 22+. `npm ci`, `npx wrangler login`.
2. Set Worker secrets `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET`,
   `BOT_SERVICE_SECRET` using `npx wrangler secret put NAME`. The backend must
   use the same service secret. Use Telegram-compatible webhook secret syntax.
3. `npm run deploy`; verify `/ready`. Optionally bind `bot.splitllm.com`.
4. Change BOT_ENABLED to true and redeploy only after functional gates pass.
5. Privately call Telegram `setWebhook` with the HTTPS `/telegram` URL,
   `secret_token` matching TELEGRAM_WEBHOOK_SECRET, allowed_updates
   `["message", "callback_query"]`, max_connections=1. Check `getWebhookInfo`.
   Do not put bot tokens in shell history, logs or source. Preserve pending
   updates unless intentionally discarding them.
6. Stop the previous polling process to avoid delivery conflicts; monitor
   webhook errors and expense duplication. Do not run polling and webhook
   delivery together. Rollback requires an explicit delivery-mode switch.

This bot is independent of the Android internal-test gate. A database rewrite
to D1 or a TypeScript bot rewrite is not needed for hosting migration.
