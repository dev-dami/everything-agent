# Agent Engineering Handbook

Short chapters on building agents that work outside a demo. Each one covers the decisions, the trade-offs and the usual failures, and each can be read alone.

| Chapter | Read it when you ask |
| --- | --- |
| 1. [The agent loop](01-agent-loop.md) | Do I need an agent, and when should it stop? |
| 2. [Tools](02-tools.md) | Why does the model pick the wrong tool or misuse it? |
| 3. [Context](03-context.md) | Why does quality drop, or cost rise, in long runs? |
| 4. [Permissions and safety](04-permissions-and-safety.md) | What may the agent do without asking? |
| 5. [Evaluation](05-evaluation.md) | How do I know a change made it better? |
| 6. [Running in production](06-running-in-production.md) | What happens when a run fails halfway? |

New to agents? Read chapters 1 to 3 in order, then build the [minimal agent loop](../recipes/01-minimal-agent-loop/README.md). About to give an agent real access? Read chapter 4 first.

## How to read it

- Factual claims from outside sources link to them. Follow the link before you rely on a number.
- Opinions are marked as opinions. Advice without a link is the authors' judgement.
- Code blocks are sketches. The [recipes](../recipes) hold code you can run.
- Sources were checked on 2026-12-27. Models and APIs change, so check the current documentation for yours.

## Improve it

Corrections, better sources and reports of real failures are welcome. See the [contributing guide](../CONTRIBUTING.md).
