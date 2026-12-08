# Pointbreak web app

Accounts, runs, reports and a results explorer for the Pointbreak benchmark. Next.js 16, Supabase (auth, Postgres, row-level security), deployed on Vercel.

## Run locally

```bash
cd web
cp .env.example .env.local   # fill in the four values
npm install
npm run dev
```

Environment: `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` (server only), `KEY_ENCRYPTION_SECRET` (base64, 32 bytes, server only). Optional: `APP_ORIGIN` (server only; the https origin background steps call, for example your production domain; defaults to `VERCEL_URL` on Vercel and `http://localhost:$PORT` in dev, and is never taken from request headers), `VERCEL_AUTOMATION_BYPASS_SECRET` (server only; Vercel sets it when Protection Bypass for Automation is on, so background steps can reach a protected deployment). Background steps sign their own calls with a key derived from `KEY_ENCRYPTION_SECRET`, so no other variable is needed. Apply the files in `supabase/migrations/` in order before deploying.

## How it works

- A user signs up, adds an OpenRouter key (validated, then stored encrypted with AES-256-GCM, never returned to the browser), and starts a quick (12 tasks) or full (80 tasks) run.
- The browser calls `POST /api/runs/[id]/step` once to start or resume a run. The server then runs batches of up to 3 tasks on its own, each batch started by a signed call to the same endpoint, so the run continues with the tab closed. For each task it decrypts the key, calls the model with the task image and question, parses the answer and scores it against the stored answer, then saves the row. Before each call it reserves an estimated cost against the spend cap in Postgres and settles the real cost after, so the cap is a hard limit. Pause and cancel are `POST /api/runs/[id]/pause` and `/cancel`.
- Results, task review and a research-style report (Markdown and printable HTML) are built from the saved rows.
- Benchmark data and results come from `scripts/export_web.py`, which reads `benchmark/v1` and `reports/` in the repository root.

Contract and file ownership: `docs/CONTRACT.md`. Tests: `npm test`.

## Credits

- Cursor artwork: the hand and arrow cursors come from the Figma Community file "Cursors", via exteestudio's Venom Button (as credited in the portfolio this site borrows its pointer from).
- Geist Pixel Square (`src/app/fonts/GeistPixel-Square.woff2`): by Vercel and basement.studio, licensed under the SIL Open Font License 1.1. The license is in `src/app/fonts/OFL.txt`.
- Lenis (smooth scroll), MIT licensed.
- anime.js (2D animation for the intro, charts and counters), MIT licensed.
