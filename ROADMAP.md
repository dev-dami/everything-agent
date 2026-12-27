# Agent Roadmap

A path from your first agent to running agents that other people depend on. You need basic programming skills. No machine learning background is required.

Each stage has something to build and a check. Move on when you pass the check, not when you finish reading. If you can already pass it, skip the stage.

| Stage | You can |
|---|---|
| [1. Agent loop](#1-understand-the-loop) | Build an agent without a framework |
| [2. Tools](#2-give-it-good-tools) | Connect an agent to real systems |
| [3. Harnesses](#3-use-and-study-real-harnesses) | Use existing agents well and extend them |
| [4. Context](#4-manage-context) | Keep long tasks on track |
| [5. Safety](#5-make-it-safe) | Limit the harm an agent can do |
| [6. Evaluation](#6-measure-it) | Prove that a change helped |
| [7. Production](#7-run-it-in-production) | Survive crashes, retries and deploys |
| [8. Advanced systems](#8-specialize) | Choose a harder design for a good reason |

## Beginner

### 1. Understand the loop

**Learn:** How a model, a set of tools and a loop make an agent. What the model sees at each step. Why the loop needs a limit.

**Build:** An agent with two tools, written without a framework. Print every message.

**Ready when:** You can explain each message in a run, and your agent stops cleanly when a tool fails or it reaches the step limit.

**Use:** [Agent Fundamentals](fundamentals/README.md) · [Learning](learning/README.md) · Handbook: [The agent loop](handbook/01-agent-loop.md) · Recipe: [Minimal agent loop](recipes/01-minimal-agent-loop/README.md)

### 2. Give it good tools

**Learn:** How to name, describe and limit a tool. How to write errors that a model can act on. What the Model Context Protocol (MCP) standardizes.

**Build:** An MCP server for something you use, with two or three narrow tools.

**Ready when:** An agent picks the right tool for ten varied requests, leaves the tools alone when none fits, and recovers from a bad argument.

**Use:** [Protocols](protocols/README.md) · Handbook: [Tools](handbook/02-tools.md) · Recipe: [MCP server](recipes/02-mcp-server/README.md)

### 3. Use and study real harnesses

**Learn:** What a harness adds around the loop, such as permissions, context handling and extensions. How a skill packages instructions for reuse. When a framework saves work and when it hides too much.

**Build:** One skill for a task you repeat. Try it in a harness you did not write.

**Ready when:** You can follow a single tool call through a harness, and say what you would lose by replacing that harness with your own loop.

**Use:** [Agent Harnesses](harnesses/README.md) · [Agent Skills](skills/README.md) · [Frameworks](frameworks/README.md) · [Agent Internals](internals/README.md) · Handbook: [The agent loop](handbook/01-agent-loop.md) · Recipe: [Minimal agent loop](recipes/01-minimal-agent-loop/README.md), to compare

## Intermediate

### 4. Manage context

**Learn:** What belongs in the context window and what to fetch when needed. How to summarize, retrieve and store information, and what each method loses.

**Build:** Add compaction to your agent. Give it a task too long to fit in the window.

**Ready when:** The agent still follows an instruction from the start of the task after compaction, and you can list what the summary dropped.

**Use:** [Context Engineering](context-engineering/README.md) · Handbook: [Context](handbook/03-context.md) · Recipe: [Context compaction](recipes/04-context-compaction/README.md)

### 5. Make it safe

**Learn:** How prompt injection works. Why private data, untrusted content and external communication are dangerous together. How permissions and sandboxes limit damage.

**Build:** A permission gate in front of every tool. Run any generated code in a sandbox with restricted network access.

**Ready when:** You plant a malicious instruction in a file the agent reads, and the harmful action is blocked even if the model obeys it.

**Use:** [Agent Security](security/README.md) · [Infrastructure](infrastructure/README.md) · Handbook: [Permissions and safety](handbook/04-permissions-and-safety.md) · Recipe: [Permission gate](recipes/03-permission-gate/README.md)

### 6. Measure it

**Learn:** How to write tasks with clear outcomes. How to choose a grader. Why one successful run proves little.

**Build:** An eval of 20 tasks based on failures you have seen. Run each task several times from a clean state.

**Ready when:** You can show with repeated runs whether a prompt change helped, hurt or made no clear difference, and you have read the transcripts behind the score.

**Use:** [Evaluations](evaluations/README.md) · Handbook: [Evaluation](handbook/05-evaluation.md) · Recipe to test: [Minimal agent loop](recipes/01-minimal-agent-loop/README.md) · Recipe: [Agent evals](recipes/05-agent-evals/README.md)

## Advanced

### 7. Run it in production

**Learn:** How to save state, repeat actions safely, limit cost, trace runs and deploy while agents are working.

**Build:** Make your agent resumable. Give it one action with a side effect and one approval that can wait overnight.

**Ready when:** You can kill the process at any point, and after a restart the action has happened exactly once. You can also explain a failed run from its trace.

**Use:** [Production Engineering](production/README.md) · [Infrastructure](infrastructure/README.md) · Handbook: [Running in production](handbook/06-running-in-production.md) · Recipe: [Permission gate](recipes/03-permission-gate/README.md), to extend with saved approvals

### 8. Specialize

**Learn:** One harder area in depth. Good choices are computer use, multi-agent systems, agent-to-agent protocols and agent research.

**Build:** Two versions of the same system: the simplest single agent, and your advanced design. Compare them on your eval from stage 6.

**Ready when:** You can say, with results, when the advanced design is worth its extra cost and when it is not.

**Use:** [Computer Use](computer-use/README.md) · [Frameworks](frameworks/README.md) · [Protocols](protocols/README.md) · [Research](research/README.md) · Handbook: [Evaluation](handbook/05-evaluation.md) · Recipe: [Context compaction](recipes/04-context-compaction/README.md), for long runs

## Keep going

There is no final stage. Follow new releases in the [Agent Radar](RADAR.md), share what you built in the [Community Showcase](community/README.md), or [improve this roadmap](CONTRIBUTING.md).
