# Custos Console - page guide

The console is served at `/console` (React app). Sign in at `/login`.
The sidebar lists 12 pages. This guide explains what each page shows.

**Data source:** every page reads real rows from the signed-in user's project
through the Custos API. There is no sample data in the console. If the project has
no activity, the page shows an empty state and no charts or fake numbers.

| Page | Route | API endpoint |
| --- | --- | --- |
| Overview | `/dashboard` | `GET /admin/dashboard` |
| Live Monitor | `/live-monitor` | `GET /admin/events` |
| Threat Detection | `/threat-detection` | `GET /admin/detections` |
| Context Analysis | `/context-analysis` | `GET /admin/context-analysis` |
| Policy Enforcement | `/policy-enforcement` | `GET /admin/policy-enforcement` |
| Tool Security | `/tool-security` | `GET /admin/tool-definitions`, `GET /admin/tool-findings` |
| Approvals | `/approvals` | `GET` and `POST /admin/approvals` |
| Risk Analytics | `/risk-analytics` | `GET /admin/analytics` |
| Investigations | `/investigations` | `GET /admin/investigations` |
| Audit Logs | `/audit-logs` | `GET /admin/events` |
| Applications | `/applications` | `GET /admin/applications` |
| Integrations | `/integrations` | `GET /admin/tool-servers` |

## Overview (`/dashboard`)

The SOC overview. It shows only real activity for the project.

- **Refresh** reloads `GET /admin/dashboard` and shows a new update time.
- **Export** downloads the current dashboard data as JSON
  (`custos-dashboard-<timestamp>.json`).
- **Empty state**: shown when the project has no requests, detections, tool calls,
  approvals or alerts. No charts appear.
- **Live counts**: allowed, sanitized, tool calls, open alerts and agents.
- **KPI cards**: total AI requests, threats detected, requests blocked, pending
  approvals.
- **Security Activity Timeline**: requests and threats per hour for the last 24
  hours (UTC).
- **Threat Category Distribution** (pie chart): count of detections per category.
- **Risk Score Distribution**: requests in 0-20, 21-40, 41-60, 61-80, 81-100 risk
  buckets. The stored 0-1 score is shown as 0-100.
- **Enforcement Decision Statistics**: allow, sanitize and block counts.
- **Agent Activity**: each agent, status, tool-call count, denied count and last
  activity.
- **Recent Security Events**: latest requests, tool calls, approvals and alerts.

## Live Monitor (`/live-monitor`)

Table of the latest model request events from the API. Columns: time, decision,
score, inspection status and latency. Refresh reloads the list. It is empty until
requests go through `/v1/chat/completions`.

## Threat Detection (`/threat-detection`)

Detection engine view built from real `Detection` rows.

- **Overview cards**: total detections, observed signals, flagged requests and real
  24h trend (or "No prior 24h data").
- **Threat Category Breakdown**: detections per category.
- **Detection History**: each detection with request ID, signal, layer, score,
  decision and time. Filter by severity.
- **Observed Signals**: distinct detector signals with count and last seen time.
- **Detection Layers**: detection count by engine layer (heuristic, classifier,
  judge).
- **Normalization Inspector**: real flags, hashes and decision for the latest
  request. It does not show raw content.

## Context Analysis (`/context-analysis`)

Context breakdown of the latest flagged request (or the latest request when no
detections exist).

- **Summary cards**: overall trust, risk level, segment count and denied/held tool
  count. Trust is computed from the real request risk score.
- **Context Inspection Viewer**: one segment per request message with channel,
  trust level, flags, content hash, matched detections and provenance details.
  Stored content is not available by default, so the page shows the content hash
  and masked detection previews only.
- **Risk Factors**: real detection signals for the request with score weight.
- **Tool Calls**: recent tool calls in the project with decision and reason. These
  calls are not linked to a model request.

## Policy Enforcement (`/policy-enforcement`)

Real rule packs and gate decisions.

- **Active Rule Pack**: pack name, version, description and rules with action and
  severity, including the rule condition.
- **Tool Decision Counts**: allow, deny, needs_approval and error counts.
- **Rule Pack Versions**: all stored versions with active marker.
- **Recent Tool Decisions**: time, agent, tool, arguments, decision, matched rules
  and reason.

## Tool Security (`/tool-security`)

Real tool-security inventory. It lists tool definitions with status and tool
findings (severity, kind, message). Refresh reloads both lists. An empty list means
no tool definitions or findings are recorded for the project.

## Approvals (`/approvals`)

Approval Center for held tool calls. Pending approvals show the tool, arguments,
expiry time and a note field. The Approver role can Approve or Refuse each one.
A decision is saved through the API and the list reloads. All approvals and their
statuses are listed below the pending section.

## Risk Analytics (`/risk-analytics`)

Real charts from requests, detections and tool calls for the last 14 days (UTC).

- **Activity Trends**: requests, threats, blocked requests and policy violations
  per day.
- **Risk Distribution**: requests bucketed by risk score.
- **Agent-wise Risk**: share of denied tool calls per agent.
- **Policy Violation Trends**: blocked requests plus denied tool calls per day.
- **Detection Volume**: detections, flagged requests and blocks per day.
- **Block Rate**: blocked requests divided by total requests per day.
- **Enforcement Decisions**: allow, sanitize and block counts with share.
- **Request Latency**: real latency buckets from stored request latency.

Metrics that need ground-truth labels (precision, recall, false-positive rate,
enforcement accuracy) are not stored by Custos, so the page does not show them.

## Investigations (`/investigations`)

Forensic view of the latest flagged request (or latest request). It shows:

- **Incident Overview**: request ID, derived severity and status, project, time,
  tags and a factual summary.
- **Investigation chain / Event Timeline**: request received, normalization flags
  and message hashes, real detections, policy decision, execution outcome and
  sealed audit record.
- **Evidence References**: hashes, detection IDs and signals from the real request.
  **Export bundle** downloads these references as JSON.

## Audit Logs (`/audit-logs`)

Table of the latest request events: time, decision, score, policy version and
latency. It reads real data from the API. Refresh reloads the table.

## Applications (`/applications`)

Real agents registered in the project.

- **Registered Agents**: searchable list with environment, status and health dot
  (active = healthy, quarantined = degraded, disabled = down).
- **Agent detail**: ID, owner, status, created time, last tool call and recent tool
  decisions.
- **Granted Permissions**: active tool grants with action and data scope.
- **Project Rule Pack**: the active rule pack rules that apply to the project.
- **Activity Summary**: total tool calls, denied count and last call.
- **Tool Activity**: tool calls and denied calls per day for 14 days.

## Integrations (`/integrations`)

Lists registered tool servers from the API: name, transport and base URL. Refresh
reloads the list. An empty list means no tool servers are registered for the
project.
