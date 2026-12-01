# Awaaz SaaS V1 — Starter

This is the first SaaS product-shell build for Project Awaaz. It is intentionally separate from the current live prototype.

## What's included
- Next.js App Router + TypeScript
- Responsive SaaS dashboard shell
- Sidebar navigation (Home, AI Workspace, Tasks, Context, Integrations, Settings)
- Dashboard cards and a local UI interaction demo
- No real authentication, database, or integrations yet

## Run locally
Requires Node.js 20+.

```bash
npm install
npm run dev
```

Then open http://localhost:3000

## Next build stages
1. Add Supabase authentication and user profile.
2. Create PostgreSQL tables with row-level security.
3. Connect chat to the existing Awaaz FastAPI service.
4. Persist conversations, tasks, and user-controlled context.
5. Add integration authorization and workflow approvals.

Do not put API keys in frontend code. Use environment variables only on the server.
