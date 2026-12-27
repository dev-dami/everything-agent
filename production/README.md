# Production Engineering

Deployment, persistence, scaling and reliability.

<!-- generated:start -->
| Resource | What it is | Use it when | Level | License | Status |
|---|---|---|---|---|---|
| [Conductor](https://github.com/conductor-oss/conductor) | Open-source durable workflow and agent orchestration engine. | You want long-running agent workflows that survive failures and can be retried. | Advanced | Apache-2.0 | Active |
| [DBOS Transact for Python](https://github.com/dbos-inc/dbos-transact-py) | Library for database-backed durable Python workflows. | You want durable agent steps without running a separate orchestration server. | Intermediate | MIT | Active |
| [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) | Anthropic engineering post on an initializer agent and an incremental agent that make steady progress across many context windows. | You need an agent to keep working across many sessions without losing its place. | Intermediate | Not stated | Stable |
| [Hatchet](https://github.com/hatchet-dev/hatchet) | Orchestration engine for background tasks, agents and durable workflows. | You want queues and durable tasks for agent jobs in a single platform. | Intermediate | MIT | Active |
| [Hosting the Agent SDK](https://platform.claude.com/docs/en/agent-sdk/hosting) | Official guide to deploying the Claude Agent SDK, covering session persistence, scaling, observability and multi-tenant isolation. | You are moving an SDK-based agent into production on Docker, Kubernetes or a sandbox provider. | Advanced | Not stated | Active |
| [Inngest](https://github.com/inngest/inngest) | Workflow orchestration platform for stateful step functions and AI workflows. | You want event-driven, retryable steps for agent jobs. | Intermediate | Custom | Active |
| [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence) | Official guide to LangGraph checkpointers and stores, which give agents short-term and long-term memory. | You want to pause, resume and replay agent runs and keep state between sessions. | Intermediate | Not stated | Active |
| [LiteLLM](https://github.com/BerriAI/litellm) | Self-hosted AI gateway with one OpenAI-compatible endpoint for 100+ model providers, MCP tools and A2A agents. | You want one place to route, budget and log calls across model providers. | Intermediate | Custom | Active |
| [Portkey AI Gateway](https://github.com/Portkey-AI/gateway) | AI gateway that routes to many LLMs and adds guardrails. | You want routing, fallbacks and guardrails in front of your model calls. | Intermediate | MIT | Active |
| [Restate](https://github.com/restatedev/restate) | Platform for building resilient applications that tolerate infrastructure failures. | You want durable execution for agent steps with exactly-once style retries. | Advanced | Custom | Active |
| [Temporal](https://github.com/temporalio/temporal) | Durable execution service that keeps workflow state through crashes and restarts. | You need agent runs that last hours or days and recover from failures. | Advanced | MIT | Active |
| [Temporal AI Cookbook](https://docs.temporal.io/ai/cookbook) | Temporal documentation with worked recipes for building AI and agent applications on durable execution. | You want concrete patterns for durable agents before adopting Temporal. | Intermediate | Not stated | Active |
| [TokenEconomizer](https://github.com/microsoft/TokenEconomizer) | Research code from Microsoft Research and UC Berkeley that cuts coding agent token cost using past experience. | You want to lower the token cost of a coding agent across a sequence of tasks. | Advanced | MIT | Active |
<!-- generated:end -->
