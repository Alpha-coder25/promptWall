# Custos console

The security-operations frontend for Custos. It is a separate Vite + React +
TypeScript application and does not import the Python gateway.

**Fixture mode.** Every screen reads static demo data from `src/services/mock/`. No screen
calls the Custos API yet. The top bar says so. Do not treat a fixture number as a measured
security result.

## Run

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
npm run typecheck
npm run build
npm run preview
```

Requires Node 18+. The previous version of this app was replaced on 14 December 2026.
`typecheck` and `build` passed after the integration fixes listed below.

## Deploy on Vercel

The Vite app lives in `frontend/`. Either import the repository and set **Root Directory**
to `frontend` with the Vite preset, or use the CLI:

```bash
cd frontend
npx vercel login
npx vercel --prod
```

`frontend/vercel.json` supplies the SPA rewrite and the security headers.

## Routes

| Route | Screen |
| --- | --- |
| `/` | Redirect to `/dashboard` |
| `/dashboard` | Posture, activity, recent events |
| `/live-monitor` | Simulated live request stream |
| `/threat-detection` | Signals, detections, false positives, normalization |
| `/context-analysis` | Trust boundaries and provenance |
| `/policy-enforcement` | Policy summary (static) |
| `/tool-security` | Tool registry and execution risk |
| `/approvals` | Approval queue, decisions, history |
| `/risk-analytics` | Trend and performance charts |
| `/investigations` | Incident timeline and evidence |
| `/audit-logs` | Hash-chain view, filters, CSV export |
| `/applications` | Application and agent profiles |
| `/integrations` | Providers, MCP servers, webhooks |

Each route renders one screen. The earlier build rendered all twelve modules on every
route and scrolled to the target section.

## Architecture

```text
frontend/
  src/
    main.tsx              React root
    App.tsx               providers and router
    styles/index.css      Tailwind layers and design tokens
    app/
      router/index.tsx    one route per screen
      layouts/MainLayout.tsx
      providers/AppProviders.tsx
    components/
      layout/             sidebar and top bar
      ui/                 button, card, badge
    features/             one folder per screen
      <feature>/          page, components, lib
    services/mock/        static fixture data
    types/                data model per feature
    utils/format.ts       number formatting
```

Rendering rules: prompts, tool descriptions and arguments render as plain text
(`pre`, `code`), never with `dangerouslySetInnerHTML`. No secret is stored in the bundle or
in `localStorage`.

## Known gaps

- Fixture data only. There is no API client, no login screen and no role-aware shell.
- `/policy-enforcement` is a static summary. `features/policy-enforcement/lib/simulate.ts`
  exists but the page does not use it yet.
- Approvals and false-positive decisions live in component state and do not survive a
  refresh.
- The live monitor is a local simulation.
- No automated frontend tests; typecheck and build are the checks.

## Integration fixes, 14 December 2026

The incoming frontend was tested before it was added. These problems were found and fixed:

1. All routes rendered every module in one long page. Each route now renders only its own
   screen.
2. The full typecheck failed: `tsconfig.json` excluded the threat-detection and
   context-analysis components. The exclusions are gone and the errors are fixed.
3. Threat Detection and Context Analysis were placeholder pages while their real
   components were unused. Both pages are now built from those components.
4. Context Analysis imported a fixture file that did not exist. The fixture is added.
5. The threat-detection fixtures did not match the component props. Types and fixtures now
   agree.
6. KPI trend values rendered 100× too large (12.4% became 1240.0%).
7. The app still used the old Prompt Wall name and claimed "All systems operational" while
   running on fixtures. It is rebranded to Custos and labels the demo data.
8. Deployment files (`vercel.json`, ignore files) and this README were missing.
