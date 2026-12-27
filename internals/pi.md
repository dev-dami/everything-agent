# Pi internals

Source: [earendil-works/pi](https://github.com/earendil-works/pi) at commit [`295ba95`](https://github.com/earendil-works/pi/tree/295ba95efc37a1096fe9aea1f6ee518447968008), dated 2026-12-26. Read on 2026-12-27. Based on reading source and docs; nothing was built or run.

## At a glance

Pi is a terminal agent harness written in TypeScript. Its README calls it "minimal, extensible" and says it skips sub-agents and plan mode ([README](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/README.md#L15-L19)). It also runs in print, JSON and RPC modes, or as an SDK ([README](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/README.md#L21)). The licence is MIT ([LICENSE](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/LICENSE#L1-L3)).

| Question | Short answer |
|---|---|
| Default tools | `read`, `bash`, `edit`, `write` |
| Built-in approval prompts | Not for every tool call |
| Built-in sandbox | None by default; the docs cover external isolation |
| Session storage | JSONL file holding a tree |
| Main extension unit | TypeScript module running in the Pi process |

## Agent loop

`runLoop` is two nested loops. The inner loop runs while there are tool calls to answer or queued messages to deliver ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/agent/src/agent-loop.ts#L187-L226)). The outer loop checks for follow-up messages when the agent would otherwise stop ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/agent/src/agent-loop.ts#L310-L327)).

That gives two queues:

- **Steering** messages are polled after each turn and go in before the next model request ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/agent/src/agent-loop.ts#L303-L307)).
- **Follow-up** messages wait until pending work is finished ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/agent/src/agent-loop.ts#L310-L317)).

The host customises the loop through callbacks. `prepareNextTurn` and `prepareRequest` can replace the context, model or thinking level between requests ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/agent/src/agent-loop.ts#L193-L248)). `finishTurn` can end the run or ask for one more turn ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/agent/src/agent-loop.ts#L295-L307)). An error or abort ends the run at once ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/agent/src/agent-loop.ts#L254-L265)).

If a response stops because it hit the output token limit, Pi runs none of its tool calls ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/agent/src/agent-loop.ts#L273-L279)). Each call gets an error result saying the arguments may be truncated and the call should be issued again ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/agent/src/agent-loop.ts#L488-L513)).

## Tools

There are eight built-in tools: `read`, `bash`, `powershell`, `edit`, `write`, `grep`, `find` and `ls` ([docs](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/docs/cli.md#L144-L153)). Only four are active unless the caller chooses otherwise: `read`, `bash`, `edit` and `write` ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/agent-session.ts#L3930-L3933)).

A tool call goes through these steps ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/agent/src/agent-loop.ts#L708-L779)):

1. Find the tool by name. An unknown name becomes an error result.
2. Prepare and validate the arguments.
3. Call `beforeToolCall`, which may block the call.
4. Execute, or return the error to the model.

Batches run in parallel by default. One tool marked `sequential` makes the whole batch sequential ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/agent/src/agent-loop.ts#L518-L533)). In parallel mode, preparation still runs one call at a time. Execution overlaps, and results keep the call order ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/agent/src/agent-loop.ts#L600-L654)).

Parallel edits to one file could conflict, so `edit` and `write` use a mutation queue ([edit](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/tools/edit.ts#L164), [write](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/tools/write.ts#L66)). Changes to the same file wait their turn; changes to different files can overlap ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/tools/file-mutation-queue.ts#L32-L38)).

Shared output truncation defaults to 2,000 lines or 50 KB, whichever comes first ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/tools/truncate.ts#L1-L13)).

## Context compaction

Compaction is on by default. It reserves 16,384 tokens and aims to keep about 20,000 recent tokens ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/compaction/compaction.ts#L126-L130)). It triggers when context use exceeds the model's window minus the reserve ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/compaction/compaction.ts#L267-L270)).

Pi walks back from the newest entry until it has filled the recent-token budget, then picks a valid cut point ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/compaction/compaction.ts#L806-L818)). It never cuts at a tool result, because a result must follow its call ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/compaction/compaction.ts#L353-L366)). The cut can land inside a long turn. The start of that turn is then summarised separately ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/compaction/compaction.ts#L982-L1020)).

The summary prompt asks for fixed sections: goal, constraints, progress, key decisions, next steps and critical context ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/compaction/compaction.ts#L509-L540)). If a summary already exists, a different prompt merges new messages into it ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/compaction/compaction.ts#L716-L729)).

Overflow is handled separately. If the request failed, Pi drops the attempt from context, compacts and retries once. If that also fails, it reports an error. If the reply had already completed, Pi compacts without retrying ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/agent-session.ts#L3288-L3321)). An extension can cancel automatic compaction or supply its own result ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/agent-session.ts#L3399-L3419)).

## Permissions and sandboxing

Pi acts with the permissions of the account that started it and does not ask before every tool call ([docs](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/docs/security.md#L3)). We found no built-in per-call approval policy in the code we read. The core hook returns without blocking when no extension handles `tool_call` ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/agent-session.ts#L774-L781)).

What Pi does have is **project trust**. It decides whether a folder's own settings, MCP config, extensions, skills, prompts, themes and system prompt files may load ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/trust-manager.ts#L30-L39)). A command-line override wins. A folder with no protected resources is trusted unless you saved a decision against it. Otherwise extensions decide first, then a saved decision, then the default setting: `always`, `never` or `ask`. With `ask` and no UI, the folder is not trusted ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/project-trust.ts#L48-L98)).

Trust has clear limits:

- It does not restrict what tools can do after startup ([docs](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/docs/security.md#L33)).
- `AGENTS.md` and `CLAUDE.md` load even if you decline, unless context loading is off ([docs](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/docs/security.md#L57)).

For real isolation, the docs point to a container, virtual machine or sandbox around Pi ([docs](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/docs/security.md#L11-L16)).

You can add approvals yourself. The example `permission-gate.ts` asks before some shell commands, and blocks them when there is no UI ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/examples/extensions/permission-gate.ts#L10-L34)). It matches three patterns, so it is not a boundary.

## Sessions

A session is a JSONL file, stored by default under `~/.pi/agent/sessions/` ([docs](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/docs/session-format.md#L1-L14)). Every entry has an `id` and a `parentId`, which makes the file a tree ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/session-manager.ts#L57-L62)).

`branch()` moves the leaf pointer to an earlier entry, and the next append becomes its child. Old entries are not changed or deleted ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/session-manager.ts#L1623-L1634)). `/tree` moves within one file, while `/fork` and `/clone` create new sessions ([docs](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/docs/sessions.md#L36-L44)).

Compaction is also just an entry. When building context, Pi takes the latest compaction on the active path, the entries it kept and everything after it ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/session-manager.ts#L476-L514)).

Normal writes append one line. If a write fails, Pi rolls back its in-memory state so later entries cannot point to a missing parent ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/session-manager.ts#L1202-L1239)).

## Extension points

Extensions are TypeScript modules, loaded without a compile step ([docs](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/docs/extensions.md#L211)). They run inside the Pi process with its system permissions ([docs](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/docs/extensions.md#L7)).

The `ExtensionAPI` interface covers:

- **Events** for sessions, context, provider traffic, turns and tools ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/extensions/types.ts#L1680-L1747)).
- **Tools and commands**, through `registerTool` and `registerCommand` ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/extensions/types.ts#L1754-L1763)).
- **Model providers**, through `registerProvider` ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/extensions/types.ts#L1962-L1963)).
- **MCP servers**, through `registerMcpServer` ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/extensions/types.ts#L1998-L2004)).

A `tool_call` handler can block a call, and the first block wins ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/extensions/runner.ts#L1262-L1280)). If a handler throws, the call becomes an error result instead of running ([hook](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/core/agent-session.ts#L783-L796), [loop](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/agent/src/agent-loop.ts#L772-L778)).

Pi's own llama.cpp, code mode, tool search and MCP features are built-in extensions, and the last three can be replaced ([source](https://github.com/earendil-works/pi/blob/295ba95efc37a1096fe9aea1f6ee518447968008/packages/coding-agent/src/extensions/index.ts#L7-L14)).

## Worth borrowing

This section is opinion.

- **Refuse truncated tool calls.** A cut-off write can still look valid.
- **Separate steering from follow-up.** They are different requests.
- **Store history as a tree.** Branching and compaction then need no destructive edits.
- **Queue writes per file.** Tools stay parallel without racing edits.
- **Block when a policy hook crashes.** A broken check should not become permission.
- **State the security limits plainly.** Copy the candour, but think hard before copying the default: isolation is left to you.
