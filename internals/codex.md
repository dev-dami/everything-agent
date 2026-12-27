# Inside Codex

Source: [openai/codex](https://github.com/openai/codex) at commit [`cc0c91d`](https://github.com/openai/codex/commit/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4), 2026-12-27.
This is a reading of the source. Nothing was built or run. Every link points to that commit.

## At a glance

- The code covered here is Rust, in the `codex-rs` directory.
- One turn is a loop of model requests and tool calls, in [`run_turn`](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/session/turn.rs#L297-L304).
- Approval, sandbox choice and retry after a sandbox denial sit in [one orchestrator](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/tools/orchestrator.rs#L1-L3).
- Sessions are saved as [JSONL files](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/rollout/src/recorder.rs#L77-L84) called rollouts.
- Several paths below are behind feature flags. Those that are off by default are marked.

## Agent loop

`run_turn` repeats one step: sample the model, run any requested tools, and send the results back. A plain assistant message normally [ends the turn](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/session/turn.rs#L283-L296).

- **Continue or stop.** The loop continues if the model needs a follow-up, new input is waiting, or a prompt must be [resumed](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/session/turn.rs#L925-L927). User messages sent mid-turn are [picked up at the top of the loop](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/session/turn.rs#L626-L638).
- **Tools start during the stream.** When a finished output item carries a tool call, its future is [queued at once](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/session/turn.rs#L3777-L3791). The queue is a [`FuturesOrdered`](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/session/turn.rs#L3439), so results come back in call order.
- **Stop hooks can refuse.** A blocking Stop hook with a prompt adds that prompt to history and [runs the loop again](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/session/turn.rs#L1083-L1097).
- **Errors are sorted.** Context overflow, usage limits and fatal errors [return immediately](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/session/turn.rs#L2399-L2418). Most others go to a [shared retry handler](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/session/turn.rs#L2460-L2470), which gives up when the error offers [no retry delay](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/responses_retry.rs#L143-L146).

## Tools

The router separates tools the model sees from tools that merely exist. A [`Deferred`](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/tools/src/tool_executor.rs#L51-L62) tool is registered but left out of the first tool list, to be found later by search. "Code mode", [off by default](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/features/src/lib.rs#L1569-L1574) in the feature table, lets tools be called as [nested tools](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/tools/src/tool_executor.rs#L52-L56) from inside another call.

Parallelism uses one read-write lock. Parallel-safe tools take the read side; all others take the [write side and run alone](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/tools/parallel.rs#L346-L359). The default is [not parallel-safe](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/tools/src/tool_executor.rs#L135-L137). [`exec_command`](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/tools/handlers/unified_exec/exec_command.rs#L172-L174) opts in, so shell commands can overlap. MCP tools follow a flag in [their tool info](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/tools/handlers/mcp.rs#L195-L198).

Before a handler runs, the registry applies pre-tool hooks. A block becomes [an error the model can read](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/tools/registry.rs#L955-L977), not a crashed turn.

## Context compaction

The usual trigger is 90% of the model's context window. A configured limit can [lower that, not raise it](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/protocol/src/openai_models.rs#L627-L638). A second check on the [full window](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/session/context_window.rs#L164-L169) also forces compaction. It can run [before a turn](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/session/turn.rs#L1853-L1868) or [in the middle of one](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/session/turn.rs#L1001-L1017).

There are [three paths](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/session/turn.rs#L2010-L2079):

- **Remote.** Used when the provider supports it. The new history joins the returned compaction item with selected earlier messages, under a [64,000-token budget](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/compact_remote_v2.rs#L100).
- **Local.** Used otherwise. A [summary prompt](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/compact.rs#L284-L300) is added to a copy of the history. The rebuilt history keeps recent user messages, [newest first](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/compact.rs#L793-L799), within [20,000 tokens](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/compact.rs#L71). If the summary request itself overflows, the [oldest item is dropped](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/compact.rs#L396-L405) and it retries.
- **Token budget.** Starts a new window [without a remote compaction request](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/compact_token_budget.rs#L56-L64). This flag is [off by default](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/features/src/lib.rs#L2907-L2912).

Background compaction is also in the tree, [off by default](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/features/src/lib.rs#L3122-L3127). It starts early, at [65% of the window](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/config/mod.rs#L266) unless configured. A finished result is used only if the [history version still matches](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/session/async_compaction.rs#L163-L182).

## Permissions and sandboxing

Two questions are kept apart: may this run, and what can it touch?

**Rules.** The exec policy returns [forbidden, needs approval, or skip approval](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/exec_policy.rs#L423-L515). An allow rule can also skip the sandbox, but only if [every parsed command segment](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/exec_policy.rs#L495-L509) is explicitly allowed. With no matching rule, a command flagged as dangerous prompts, or is [forbidden when prompts are off](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/exec_policy.rs#L891-L905). In on-request mode, an ordinary command in a restricted sandbox [runs without a prompt](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/exec_policy.rs#L926-L935).

**Retry after denial.** Under `Never` and `OnRequest`, a sandbox denial is normally [returned, not retried unsandboxed](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/tools/orchestrator.rs#L401-L424). Where a retry is allowed, a sandboxed command needs [a new decision](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/tools/orchestrator.rs#L451-L504) before it gets wider access. If the policy denies some reads, the [sandbox stays on](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/core/src/tools/orchestrator.rs#L478-L481) for a network retry.

**Platforms.** The selector picks [Seatbelt on macOS, a Linux sandbox, or a restricted token on Windows](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/sandboxing/src/manager.rs#L53-L67). On Windows it returns none unless the sandbox is enabled.

**Linux.** Bubblewrap builds the filesystem view, then the helper applies [`no_new_privs` and seccomp and execs the command](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/linux-sandbox/src/linux_run_main.rs#L240-L246). Files are read-only by default. `.git`, `.agents` and `.codex` [stay read-only](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/linux-sandbox/src/bwrap.rs#L3-L7) even inside a writable root.

## Sessions

A background writer appends rollout items. It removes an item from its queue [only after a successful write](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/rollout/src/recorder.rs#L2173-L2193), so a failed write leaves the exact items to retry. Per-thread [lock files](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/rollout/src/writer_lock.rs#L1-L3) coordinate writers across processes.

To rebuild model context, a scan reads the log from newest to oldest. A compaction record with replacement history and a window number is a [complete boundary](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/rollout/src/model_context.rs#L26-L36). Older records missing either field need a full replay.

This review did not trace the resume or fork commands end to end.

## Extension points

- **Hooks.** The protocol lists [14 events](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/protocol/src/protocol.rs#L1816-L1831), covering tools, permissions, compaction, sessions, subagents and model requests. It names [four handler types](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/protocol/src/protocol.rs#L1835-L1840): command, MCP tool, prompt and agent. Prompt and agent hooks are [skipped as "not supported yet"](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/hooks/src/engine/discovery.rs#L862-L880).
- **Hook output limits.** Text over [2,500 tokens](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/hooks/src/output_spill.rs#L12-L13) by default is saved to a temp file. The model gets [a preview and the path](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/hooks/src/output_spill.rs#L54-L59).
- **In-process extensions.** A Rust [registry](https://github.com/openai/codex/blob/cc0c91dddb3385d6cf7c2c26fe0ab48e3932cbf4/codex-rs/ext/extension-api/src/registry.rs#L178-L197) accepts contributors for context, tools, MCP servers, turn input and approval review. This review did not find a way to load these at runtime, but did not search exhaustively.

## Worth borrowing

This section is opinion.

1. **One read-write lock for tool concurrency.** It is small, and unsafe tools are serial by default.
2. **Treat escalation as a new action.** Approving a command inside a sandbox should not approve it outside.
3. **Make compaction a log boundary.** Resume can then read a short suffix instead of the whole session.
4. **Spill, do not just cut.** A preview plus a file path keeps context small and loses nothing.

The cost is size. `turn.rs` alone is over 4,300 lines, and flags multiply the paths a reader must follow. Copy the ideas before the structure.
