# OpenCode internals

Source read: [anomalyco/opencode](https://github.com/anomalyco/opencode) at commit `3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4`, dated 2026-12-26. We read the code and did not run it. Later versions may differ.

## At a glance

- OpenCode is an MIT-licensed coding agent ([license](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/LICENSE#L1-L3)). This page covers `packages/core`, written in TypeScript with the Effect library.
- One loop drives each session.
- Built-in tools and agents are themselves plugins ([list](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/plugin/internal.ts#L224-L278)).
- There is no sandbox around the agent on your machine. See the [security policy](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/SECURITY.md#L15-L19).

## Agent loop

The outer loop is short. It [advances to the next step, runs it, and records whether to continue](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/runner/llm.ts#L260-L268).

Between steps, the runner checks the inbox. An item can be a prompt or a control, such as a [manual compaction or a session move](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/runner/llm.ts#L127-L149). Input marked `steer` can join a turn in progress. A queued prompt [waits for a fresh turn](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/runner/llm.ts#L237-L241).

Each step first [checks whether compaction is due](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/runner/llm.ts#L335-L343), then builds the request. An agent can set a step limit. On the last allowed step, the runner [adds a message telling the model to finish](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/runner/llm.ts#L352-L382).

Tools start while the model is still streaming. Each completed tool call is [forked into its own fiber](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/runner/step.ts#L161-L182), so several can overlap. After the stream ends, the step waits for all of them. If a tool fiber itself fails, for example because the user declined, the runner [stops the others](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/runner/step.ts#L207-L231). Ordinary tool errors are [recorded as failed calls](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/runner/step.ts#L173-L179) and do not take that path.

## Tools

A tool has a name, a description, an input schema and an optional output schema. The runtime [turns these into the definition sent to the model](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/tool/runtime.ts#L49-L60). When a call arrives, it [decodes the input, runs the tool, and checks the result](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/tool/runtime.ts#L88-L98).

The [built-in list](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/plugin/internal.ts#L242-L271) includes read, write, edit, patch, glob, grep, shell, todo, question, skill, subagent and web search. We did not trace which conditions hide some of them from a model.

Two design choices stand out:

- **Large output goes to disk.** The defaults are [2,000 lines or 50 KiB](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/tool-output.ts#L14-L15). Past either limit, the model gets the start and end of the text, plus [a note with the path of the full file](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/tool-output.ts#L122-L147).
- **Subagents run in the background.** The tool [returns a child session ID at once](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/tool/plugin/subagent.ts#L52-L58), and a message arrives when the child goes idle. Nesting has a [depth limit](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/tool/plugin/subagent.ts#L90-L98).

## Context compaction

Automatic compaction triggers at a ceiling below the model's input window. By default, OpenCode [keeps 15% of the window free, or 16,000 tokens if that is more](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/compaction.ts#L1257-L1270). The 16,000 minimum applies only to windows of 32,000 tokens or more. A configured buffer normally replaces this default.

The summary uses a [fixed template](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/compaction.ts#L175-L206): objective, requirements, decisions, work state, next move, relevant files and important context. Later requests open with [the summary plus recent messages kept as text](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/compaction.ts#L486-L505). The default [`keep` setting is 15,000 tokens](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/compaction.ts#L271-L273).

Summaries can be prepared early. Background work starts [up to 60,000 tokens before the ceiling](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/compaction.ts#L155-L160), with a shorter lead [when the cycle has little room](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/compaction.ts#L365-L372). The result is [held, not applied](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/compaction.ts#L347-L356), because swapping it in early would discard the prompt cache.

There is also a fallback. If the provider rejects a request as too long before any output starts, the step [compacts](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/runner/step.ts#L264-L277) instead of failing straight away. Models marked for native compaction [take a separate path](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/compaction.ts#L331-L336).

## Permissions and sandboxing

A rule has an action, a resource pattern and an effect: `allow`, `ask` or `deny`. The [last matching rule wins](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/permission/policy.ts#L128-L140). If nothing matches, the [answer is `ask`](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/permission/policy.ts#L161-L163). When one call touches several resources, [`deny` beats `ask`, and `ask` beats `allow`](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/permission/policy.ts#L165-L176).

The defaults are more open than that fallback suggests. A new agent starts with [`allow` for everything, and `ask` for reading `.env` files](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/schema/src/agent.ts#L48-L61). If the agent cannot be resolved, the session gets [a deny-all rule](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/permission.ts#L32) as its [base](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/permission.ts#L261-L266).

Built-in agents narrow this in different ways:

- **Plan** [denies edits except in its own plan folder](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/plugin/plan.ts#L28-L36). The rules added there do not deny shell.
- **Explore** starts from deny-all, then [allows search, read, web, shell and paths outside the project](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/plugin/agent.ts#L84-L97). Its read-only shell use is [an instruction in the prompt](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/plugin/agent.ts#L15-L16), not something these rules enforce.

Managed policy, saved approvals and plugin hooks [also feed the decision](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/permission.ts#L302-L319). When nobody is present, a request that would ask is [denied unless an unattended rule allows it](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/permission.ts#L333-L346).

None of this is isolation. The security policy calls permissions a [UX feature, not a security boundary](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/SECURITY.md#L17-L19), and recommends Docker or a VM. A keyword search for common OS sandbox mechanisms (Seatbelt, Landlock, seccomp and Bubblewrap) found nothing in the TypeScript packages. The Rust matches are in the desktop app's browser engine, which we did not review. The code does have an interface for [remote workspaces](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/workspace/provider.ts#L22-L47), which it refers to as [workspace sandboxes](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/environments.ts#L14-L19). We did not review how any provider isolates them.

## Sessions

State lives in SQLite. The main tables are [sessions](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/sql.ts#L39-L50), [messages](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/sql.ts#L102-L120) and the [inbox](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/sql.ts#L146-L168). Messages and inbox items carry sequence numbers. Session rows also hold parent and fork links, [cost and token totals](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/sql.ts#L62-L69).

State changes are published as events. Functions called projectors update the tables [in the same transaction that advances the event sequence](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/bus.ts#L452-L482). There is an [event table](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/event/sql.ts#L10-L26) too, but the bus writes full event rows only when `persist` is on, and [its default is off](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/bus.ts#L247). The [workerd server build](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/server/src/workerd.ts#L161-L164) turns it on. We did not trace the other entry points.

On restart, the runner looks for tool calls that never finished and [marks them as interrupted](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/runner/llm.ts#L594-L610). This happens [before the loop begins](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/session/runner/llm.ts#L114-L116).

## Extension points

- **Plugins.** A plugin is an ID plus an effect that receives [a context object](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/plugin/src/effect/plugin.ts#L28-L75). It can reach agents, tools, commands, providers, MCP, skills and more.
- **Hooks.** The domains are [AI SDK, session, permission, push, shell and tool](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/plugin/hooks.ts#L15-L22). Session hooks cover [prompts, context, compaction, requests and retries](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/plugin/src/effect/session.ts#L223-L240). Hooks run [one after another](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/plugin/hooks.ts#L94-L107). Only `execute.before` on tools [has a declared failure path](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/plugin/hooks.ts#L26-L34), which rejects the call.
- **Tools.** Plugins can [add, update or remove tools](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/plugin/src/effect/tool.ts#L8-L23).
- **Agents.** Config can set an agent's [model, prompt, mode, step limit and permissions](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/config/plugin/agent.ts#L77-L104).
- **MCP.** Servers are [read from config](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/config/plugin/mcp.ts#L12-L31).
- **Skills and instructions.** OpenCode also loads skills from [`.claude` and `.agents` folders](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/config/plugin/skill.ts#L272-L286). Its global instruction file is `AGENTS.md`, with [`~/.claude/CLAUDE.md` as a stand-in](https://github.com/anomalyco/opencode/blob/3df3d3eeea8bd253dc0e0d7a69d86b2604573ac4/packages/core/src/config/plugin/instruction.ts#L50-L57).

## Worth borrowing

This section is opinion.

- **Prepare the summary early and swap it in late.** Users wait less, and the prompt cache survives until compaction is really due.
- **Save cut output to a file.** The model can go back for the missing part instead of running the command again.
- **Treat steering and queueing as different things.** "Change course now" and "do this next" need different delivery rules.
- **Close unfinished tool calls on restart.** The history then says what happened.
- **Say plainly that permissions are not a sandbox.** Then add real isolation if your agent handles untrusted input.
