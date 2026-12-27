# Agent Security

Permissions, guardrails and prompt injection.

<!-- generated:start -->
| Resource | What it is | Use it when | Level | License | Status |
|---|---|---|---|---|---|
| [Cisco MCP Scanner](https://github.com/cisco-ai-defense/mcp-scanner) | A Python tool that scans MCP servers and tools for threats using YARA rules, an LLM and an API engine. | You want to check an MCP server before you connect an agent to it. | Intermediate | Apache-2.0 | Active |
| [failproofai](https://github.com/FailproofAI/failproofai) | Captures agent harness runs and enforces policies, for example blocking destructive commands. | You want rules that stop a coding agent from deleting files or reading secrets. | Intermediate | Custom | Active |
| [garak](https://github.com/NVIDIA/garak) | A scanner that probes LLMs for weaknesses such as prompt injection and data leakage. | You want to test a model or endpoint for known failure modes. | Intermediate | Apache-2.0 | Active |
| [Guardrails AI](https://github.com/guardrails-ai/guardrails) | A Python framework that validates LLM inputs and outputs against rules. | You need to check or structure model output before your app uses it. | Intermediate | Apache-2.0 | Active |
| [NeMo Guardrails](https://github.com/NVIDIA-NeMo/Guardrails) | A library for adding programmable safety and security rails to LLM apps. | You want to control what an LLM app may say or do with configurable rails. | Intermediate | Custom | Active |
| [numbat](https://github.com/perplexityai/numbat) | Local monitor that records AI agent activity on a machine and flags it with rules, with optional blocking. | You need endpoint visibility into what coding agents run, with blocking off by default. | Advanced | Apache-2.0 | Active |
| [OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/) | A peer-reviewed list of the most critical security risks for autonomous and agentic AI systems. | You are threat modelling an agent and need a standard checklist of risks. | Intermediate | Not stated | Active |
| [OWASP Top 10 for LLM Applications](https://github.com/GenAI-Security-Project/GenAI-LLM-Top10) | The source repository for the OWASP Top 10 for LLM applications, 2026 edition. | You want the standard list of LLM application risks, such as prompt injection. | Beginner | Not stated | Slow |
| [promptfoo](https://github.com/promptfoo/promptfoo) | A CLI for testing prompts, agents and RAG apps, with red teaming and vulnerability scanning. | You want repeatable tests and red-team runs for your own agent in CI. | Beginner | MIT | Active |
| [Purple Llama](https://github.com/meta-llama/PurpleLlama) | An umbrella project of tools and evals for LLM security, including CyberSec Eval and Llama Guard. | You want open tools to measure and reduce LLM cybersecurity risk. | Advanced | Custom | Active |
| [SkillSpector](https://github.com/NVIDIA/SkillSpector) | A security scanner for agent skills that looks for vulnerabilities and malicious patterns. | You want to vet a skill before installing it. | Beginner | Apache-2.0 | Active |
| [Snyk Agent Scan](https://github.com/snyk/agent-scan) | A scanner that checks agents, MCP servers and skills on your machine for prompt injection and vulnerabilities. | You installed MCP servers or skills and want to check them for risks. | Beginner | Apache-2.0 | Active |
| [The lethal trifecta for AI agents](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/) | An essay on why combining private data, untrusted content and external communication makes agents exploitable. | You are designing agent permissions and need a simple rule for what not to combine. | Beginner | Not stated | Stable |
<!-- generated:end -->
