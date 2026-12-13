# Frontend plan — wire the console and add four screens

Owner: Frontend. Screens: H1–H8 plus a login screen. Owns everything under `frontend/`.

Rough estimate: about 13 working days for Must and Should items. This is a rough
estimate, not a commitment.

## 1. Files owned

Everything under `frontend/`, especially `src/App.tsx`, `src/lib/api.ts`, `src/types.ts`,
`src/components/layout.tsx`, `src/pages/`, and `frontend/README.md` for the screen table.

## 2. What I hand to others, and when

| Handoff | To | Day |
| --- | --- | --- |
| Login shell and role-aware menu | A, B | 3 |
| Agents screen ready for end-to-end | A | 5 |
| Rules screen ready for a live pack | B | 7 |
| Tools and servers screen, including diffs | B | 9 |
| Approvals and alerts wired | A, B | 10 |
| Overview and Events on live data | A, B | 11 |
| End-to-end walk-through result | all | 13 |

## 3. What I depend on

| Dependency | From | Ready |
| --- | --- | --- |
| Frozen OpenAPI contract | A and B | Day 1 |
| Dev login stub and role | A | Day 3 |
| Real login and role matrix | A | Day 10 |
| Rules endpoints | B | Day 4 |
| Tool server and definition endpoints | B | Day 6 |
| Approval endpoints | A | Day 7 |
| Agents endpoints | A | Day 3 |
| Alerts endpoints | B | Day 4 stub, Day 12 final |

Fixtures stay in place for any endpoint that has not landed. A screen is never blocked: it
switches to live data when its endpoint is ready.

## 4. Day table

The "Done when" column is the definition of done for each row.

| Day | Task | Done when |
| --- | --- | --- |
| 1 | Contract session. Live adapter in `api.ts` switched by `VITE_API_BASE_URL`. Generate TypeScript types from the OpenAPI file. Extend fixtures for agents, servers, definitions, rules and users. | Existing screens still run; new objects exist in fixtures |
| 2–3 | Login screen and cookie-session auth context. Role-aware shell, 403 handling. Users and roles screen. | Sign in as each role; menus change |
| 4–5 | Agents screen: registry, permission editor, status, quarantine and release, recent decisions. | Create, grant and quarantine from the UI |
| 6–7 | Rules screen from the current Policies page: structured editor, YAML view, versions, packs, inline validation. | A rule edited in the UI changes gate behaviour |
| 8–9 | Tools and servers screen: server list, pinned definition viewer, side-by-side diff, approve or block, poisoning findings, simple exposure list. | A changed definition shows a diff and a re-approval action |
| 10 | Wire Approvals and Alerts. | Approver can approve; requester sees a clear refusal |
| 11 | Wire Overview and Events with gate decisions. | Overview numbers come from the backend |
| 12 | Loading, empty and error states; phone and laptop layouts. **Feature freeze.** | No blank screen or stack trace |
| 13 | End-to-end on live data; fix contract mismatches. | Full walk-through passes |
| 14 | Demo polish; Vercel deploy with a same-origin rewrite to the API; keep the existing security headers. | Deployed console works against the live API |
| 15 | Buffer; pitch visuals with the fourth member. | Rehearsal done |

## 5. Tests expected

The frontend currently has no automated tests; `npm run typecheck` and `npm run build` are
the checks.

| Day | Check | Assertions |
| --- | --- | --- |
| 1 | `npm run typecheck` | Types generated from OpenAPI compile; existing screens unchanged |
| 3 | manual role matrix | Each role sees only its menu items; a forbidden action shows 403 |
| 5 | manual | Create, grant, quarantine and release work against the API |
| 7 | manual | Editing a rule changes the next gate decision |
| 9 | manual | Changed definition shows a diff and re-approval |
| 12 | `npm run build` | Build passes; no missing loading or error state on the main routes |
| 14 | deployed smoke | Login, Approvals, Agents, Rules and Tools work against the live API |

Security rules for the console: never put the admin token or any secret in the bundle or
`localStorage`; render prompts, tool descriptions and arguments as plain text only, never
as HTML; hide Sessions and Evaluation from the menu.

## 6. Cut order if behind

1. The exposure list — keep a plain list.
2. Events detail polish.

Never cut login, Agents, Rules, Tools and servers, or Approvals.

## 7. Stretch

A scenario runner screen that triggers the demo scenarios from the console.
