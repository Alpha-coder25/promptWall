# Custos competitive analysis

**As of December 2026.** This is a sampled, non-exhaustive review. It is not a market-size
study and not a product ranking. Sources written by a vendor or competitor are marked and
carry less weight. Only links named in the team's review brief appear here.

> **Operator-proof authority: no person or prompt that instructs an agent can widen what that agent is allowed to do. Every attempt is blocked, alerted and provable.**

## 1. What is being sold today

| Group | Examples | What they sell | Verdict, and what not to say | Source |
| --- | --- | --- | --- | --- |
| Guardrail and prompt-injection vendors, now absorbed by larger suites | Lakera (Check Point), Protect AI (Palo Alto), Prompt Security (SentinelOne), Robust Intelligence (Cisco), CalypsoAI (F5), Aim (Cato) | Runtime detection of prompt injection and unsafe output | Real, but now a feature inside large suites. Forrester counts eight acquisitions worth about 2.0 billion US dollars in about 18 months. A standalone injection detector is not a differentiator, and Custos's detector is heuristic and uncalibrated | [Forrester](https://www.forrester.com/blogs/securing-ais-ma-feeding-frenzy-is-on) |
| Agent security platforms | Zenity, Noma | Inventory of agents and enforcement at the decision point before an action runs, including multi-step behaviour | Strong and enterprise-focused. Do not repeat competitor claims about missing framework support. One vendor-authored source says Noma has high setup complexity and targets large enterprises | [Help Net Security on Zenity](https://www.helpnetsecurity.com/2026/07/27/zenity-exposure-management-runtime-boundaries/), [Aurascape (vendor-authored)](https://aurascape.ai/answers/ai-security-landscape-2026/) |
| Cloud-native policy | AWS AgentCore Policy | Default-deny, deterministic Cedar rules on every tool call, including model-supplied arguments. Administrators can describe rules in natural language | Closest to Custos's idea and genuinely strong. It governs tool traffic routed through AWS's gateway and ties the customer to AWS | [AWS Security Blog](https://aws.amazon.com/blogs/security/why-policy-in-amazon-bedrock-agentcore-chose-cedar-for-securing-agentic-workflows/) |
| Open-source toolkit | Microsoft Agent Governance Toolkit (MIT licence) | Policy engine (YAML, Rego, Cedar), agent identity, kill switch, quorum approvals, compliance mapping | The main threat to "open and flexible rules". The launch article mentions no dashboard or role-based access control, so describe it as a library, not an operations product | [Microsoft Open Source Blog](https://opensource.microsoft.com/blog/2026/04/02/introducing-the-agent-governance-toolkit/) |
| Gateways | Pomerium, Kong, Cloudflare, Lasso, Portkey, Runlayer | Per-tool authorization, identity and audit for MCP traffic | Real. One self-ranked comparison says agentgateway lacks RBAC and a meaningful audit trail. Treat that as vendor-authored | [Pomerium (vendor-authored)](https://pomerium.com/blog/top-5-agentic-gateways-for-securing-mcp-tool-calls-in-2026) |
| Identity and authorization | Okta and Auth0, Permit.io, WorkOS, Arcade, Aembit | Agents as first-class identities with scoped, just-in-time access | Real. Okta's own diagnosis is that agents inherit the permissions of whoever they act for | [Okta](https://www.okta.com/en-nl/blog/ai/ai-agent-authorization-gap/) |
| Contact-centre platforms | Cresta, Parloa, Decagon | Guardrails built into their own agent platform | Search results only; not read in depth. Say they protect agents built on their platform, nothing more | Search results only |
| Industrial guidance | HiveMQ, Google Cloud manufacturing blueprint | Controls for industrial agents: hard limits checked on every action, approval gates, circuit breakers, emergency stop | HiveMQ names no product for this. Google ties its controls to its own products | [HiveMQ](https://www.hivemq.com/blog/establishing-governance-frameworks-agentic-ai-industrial-operations/), [Google Cloud](https://cloud.google.com/transform/a-manufacturing-blueprint-for-secure-agentic-ai) |

## 2. Unsolved problems the sources describe

These are gaps in what the sources show, not proof that no product exists.

1. **Authority inherited from the person instructing the agent.** Okta describes it.
   Proofpoint adds "semantic privilege escalation": role checks pass because the agent holds
   legitimate permissions, even when the action serves no assigned task.
2. **No way to show a kill switch works.** Revocation behaves differently across systems,
   and one article gives no method for verifying that a kill switch works.
3. **Attribution.** One literature review cites a survey finding that only 28 percent of
   organizations can trace agent actions to a human sponsor, and argues enforcement belongs
   in an external point.
4. **Single-channel coverage.** A vendor-authored guide says most tools cover either the
   conversation or tool execution, not both.
5. **Physical and industrial agents** lack a packaged product, according to the sources
   above.
6. **Rollback of completed actions** is described as the largest empty segment. It is out of
   scope for Custos.

## 3. Positioning

Custos claims one idea and one package, no more.

**The idea:** permissions belong to the agent and are set by a separate security role.
They are not inherited from whoever instructs the agent. A person with the highest rights
in the application cannot raise them. The only way to allow something new is a
time-limited exception, approved by a different person, bound to the exact arguments and
recorded with a signed receipt. Anything else is blocked, the task is halted, and a
security officer is alerted.

**Why it is testable:** a script reports counts, for example "forbidden actions executed:
0 of N attempts". N is to be measured.

**Where it is not unique:** the idea of a deterministic enforcement point outside the agent
already exists in AWS AgentCore Policy and Microsoft's Agent Governance Toolkit. Custos
is not first and is not the only product doing enforcement.

**The package is the differentiator:**

- Vendor-neutral and self-hostable.
- Covers both the LLM proxy and the action gate.
- A role-separated dashboard, not only a library.
- Rule packs that non-developers can edit.
- Aimed at businesses running operational agents, with factory and call-centre packs.

In a non-exhaustive review in December 2026 we found no single tool offering all of that
together. Say exactly that and no more.

## 4. Claims we do not make

- We do not say "first" or "only".
- We do not say "unbypassable". The gate is bypass-detecting.
- We do not say Custos "prevents" tool poisoning. It detects and blocks changed or
  suspicious definitions.
- We do not give a protection percentage, a detection rate or a latency figure.
- We do not claim detection quality better than any named commercial product.
- We do not repeat vendor-authored claims about competitors as fact.
- We do not claim to solve rollback of completed actions.

## 5. Sources

- https://www.forrester.com/blogs/securing-ais-ma-feeding-frenzy-is-on
- https://www.helpnetsecurity.com/2026/07/27/zenity-exposure-management-runtime-boundaries/
- https://aurascape.ai/answers/ai-security-landscape-2026/ (vendor-authored)
- https://aws.amazon.com/blogs/security/why-policy-in-amazon-bedrock-agentcore-chose-cedar-for-securing-agentic-workflows/
- https://opensource.microsoft.com/blog/2026/04/02/introducing-the-agent-governance-toolkit/
- https://pomerium.com/blog/top-5-agentic-gateways-for-securing-mcp-tool-calls-in-2026 (vendor-authored)
- https://www.okta.com/en-nl/blog/ai/ai-agent-authorization-gap/
- https://www.proofpoint.com/us/blog/ai-security/semantic-privilege-escalation-ai-security-threat-your-access-controls-cant-see
- https://thehackernews.com/2026/11/when-ai-agent-goes-wrong-can-you-stop-it.html
- https://arxiv.org/pdf/2609.15906
- https://www.llm-works.ai/blog/agent-governance-landscape-aug-2026/
- https://www.hivemq.com/blog/establishing-governance-frameworks-agentic-ai-industrial-operations/
- https://cloud.google.com/transform/a-manufacturing-blueprint-for-secure-agentic-ai

Standards and threat references used in `docs/threat-model.md`:
https://owasp.org/www-project-mcp-top-10/,
https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html,
https://modelcontextprotocol.io/specification/latest/basic/security_best_practices,
https://labs.cloudsecurityalliance.org/research-rb/csa-whitepaper-mcp-security-tool-poisoning-20260506-csa-styl/
