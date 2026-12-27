# Context Engineering

Context management, memory, retrieval and compression.

<!-- generated:start -->
| Resource | What it is | Use it when | Level | License | Status |
|---|---|---|---|---|---|
| [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | An MCP server that builds a local knowledge graph of your code, docs and config so agents can query structure. | You want an agent to follow calls and assess change impact without reading every file. | Intermediate | MIT | Active |
| [Cognee](https://github.com/topoteretes/cognee) | An open-source memory layer that turns data into a knowledge graph an agent can search. | You want agent memory that links facts together instead of storing flat text chunks. | Intermediate | Apache-2.0 | Active |
| [Context Mode](https://github.com/mksglu/context-mode) | A local plugin for coding agents that keeps large tool output out of the context window. | Long agent sessions fill up with logs and command output and you need to stretch them. | Intermediate | Custom | Active |
| [Context7](https://github.com/upstash/context7) | An MCP server that gives agents current documentation and code examples for libraries. | Your agent writes code against outdated or invented library APIs. | Beginner | MIT | Active |
| [Graphiti](https://github.com/getzep/graphiti) | A Python framework for building temporal knowledge graphs that agents update as facts change. | You need memory that tracks how facts change over time. | Advanced | Apache-2.0 | Active |
| [LangMem](https://github.com/langchain-ai/langmem) | A library for extracting, consolidating and storing long-term agent memory, with LangGraph storage support. | You build on LangGraph and want memory that updates in the background. | Intermediate | MIT | Active |
| [Letta](https://github.com/letta-ai/letta) | A platform for stateful agents with editable memory that persists across sessions. | You want an agent that keeps and manages its own long-term memory. | Intermediate | Apache-2.0 | Active |
| [LLMLingua](https://github.com/microsoft/LLMLingua) | A prompt compression library from Microsoft Research that shortens prompts while keeping key information. | Your prompts or retrieved passages are long and you want to cut token cost. | Advanced | MIT | Active |
| [Mem0](https://github.com/mem0ai/mem0) | A memory layer for agents and apps that stores and retrieves user and session facts. | You want to add persistent memory to an agent with little code. | Beginner | Apache-2.0 | Active |
| [OpenViking](https://github.com/volcengine/OpenViking) | A context database that joins agent memory, retrieval knowledge and skills in one store. | You want one place to manage memory, documents and skills for agents. | Advanced | AGPL-3.0 | Active |
| [Repomix](https://github.com/yamadashy/repomix) | A tool that packs a whole repository into one file formatted for LLM input. | You want to hand a full codebase to a model in a single prompt. | Beginner | MIT | Active |
| [ripwire](https://github.com/redhat-et/ripwire) | C++ command line tool and MCP server that maps a repo and checks edits to cut the context an agent reads. | You want a coding agent to read fewer files and see what an edit affects. | Intermediate | Apache-2.0 | Active |
| [Serena](https://github.com/oraios/serena) | An MCP toolkit that gives coding agents symbol-level code search and editing through language servers. | Your agent wastes context grepping and reading whole files in a large codebase. | Intermediate | Custom | Active |
| [Supermemory](https://github.com/supermemoryai/supermemory) | A memory and context engine with an API and app that can run locally. | You want a ready memory service rather than building your own store. | Beginner | MIT | Active |
<!-- generated:end -->
