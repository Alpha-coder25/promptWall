# Custos console

The security-operations frontend for Custos. It is a separate Vite + React +
TypeScript application and does not import the Python gateway.

The console runs in **fixture mode** until a gateway is available. Fixtures are
deterministic and labelled. No fixture number is a measured security result. No screen is
wired to live data today: `VITE_API_BASE_URL` and `IS_LIVE` exist in `src/lib/api.ts`, but
every function still reads the fixture layer.

## Run

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
npm run typecheck
npm run build
npm run preview
```

Requires Node 18+. These commands exist in `package.json`. They were not run during the
documentation rewrite on 8 December 2026; the Python test suite was run instead.

## Deploy on Vercel

The Vite app lives in `frontend/`. Either import the repository and set **Root Directory**
to `frontend` with the Vite preset, or use the CLI:

```bash
cd frontend
npx vercel login
npx vercel --prod
```

`frontend/vercel.json` supplies the SPA rewrite and the current security headers. Set
`VITE_API_BASE_URL` in the Vercel project when a gateway exists. A same-origin rewrite to
the API is planned for Day 14 of `docs/PLAN.md`.

Existing deployment: https://frontend-jade-three-1rbxxcfqlx.vercel.app

## Screens

| Route | Screen | ID | Status | Owner |
| --- | --- | --- | --- | --- |
| `/overview` | Posture, activity, recent events | H1 | Fixture; wire to live data | Frontend |
| `/agents` | Agent registry, grants, quarantine | H2 | Not built | Frontend (new route) |
| `/tools` | Servers, pinned definitions, diffs, findings | H3 | Not built | Frontend (new route) |
| `/approvals` | Exception queue with arguments and hash | H4 | Fixture; wire | Frontend |
| `/policies` | Rules editor, versions, packs | H5 | Fixture; becomes Rules | Frontend |
| `/alerts` | Alert feed with acknowledgement | H6 | Fixture; wire | Frontend |
| `/events`, `/events/:id` | Investigation and evidence | H7 | Fixture; wire | Frontend |
| `/users` | Accounts and roles | H8 | Not built | Frontend (new route) |
| `/login` | Sign-in | — | Not built | Frontend (new route) |
| `/sessions`, `/sessions/:id` | Session risk | H10 | Fixture, illustrative | Hidden from the menu (still visible today; must be removed) |
| `/evaluation` | Benchmark view | H10 | Fixture, do not cite | Hidden from the menu (still visible today; must be removed) |
| `/projects` | Project cards and creation | H10 | Keep, wire | Frontend |
| `/keys` | Key creation and revocation | H10 | Keep, wire | Frontend |
| `/settings` | Connection and preferences | H10 | Keep | Frontend |
| `/demo` | Secure Document Assistant simulation | — | Local simulation | Frontend |

The sidebar in `src/components/layout.tsx` currently lists Sessions and Evaluation. Removing
them is part of H10 and was not done in this documentation-only task.

## Live-data switch and contract

`src/lib/api.ts` is the only data seam. To go live, implement the same function signatures
with `fetch` against `API_BASE_URL`, keep the return types, and leave fixtures as the
fallback for endpoints that have not landed.

The console follows `docs/api-contract.md` (draft for the Day 1 freeze). The current backend
supports only the endpoints listed in `docs/implementation-status.md`; the rest are
proposed. Admin authentication is a shared token today. **Never put that token or any secret
in the Vite bundle or `localStorage`.** Real login with an httpOnly cookie is the target.

Rendering rules: prompts, tool descriptions and arguments are rendered as plain text
(`pre`, `code`), never with `dangerouslySetInnerHTML`. API keys are never persisted; the
one-time secret lives only in component state.

## Architecture

```text
frontend/
  src/
    main.tsx              providers (QueryClient, Router)
    App.tsx               routes, lazy page loading
    index.css             Tailwind layers and panel/table/button primitives
    types.ts              frontend data model (Week 1 plus proposed fields)
    context/workspace.tsx selected project and time range
    lib/
      api.ts              data seam; fixtures today
      mock.ts             deterministic fixture dataset
      demoAssistant.ts    Secure Document Assistant simulation
      utils.ts            formatting helpers
    components/
      layout.tsx          sidebar, top bar, project selector, notifications
      ui.tsx              buttons, panels, badges, modal, drawer, toasts, states
      charts.tsx          Recharts wrappers
    pages/                one file per route
```

- Server state is TanStack Query, keyed by project and filters.
- The only global UI state is the selected project and time range.
- Design tokens and icons are shared through `index.css` and `components/ui.tsx`.

## Known gaps

- No real authentication UI and no role-aware shell.
- Fixture data only; no function calls the network.
- Sessions and Evaluation are illustrative but still in the menu.
- No automated frontend tests; typecheck and build are the checks.
- The Approvals screen decides locally and does not survive a refresh.
