# Agent Internals

How open source harnesses work inside, read from their source. Every claim on the pages below links to the lines it came from, at a fixed commit.

- [Codex](codex.md)
- [OpenCode](opencode.md)
- [Pi](pi.md)

## Side by side

Read in December 2026, at the commits named on each page. Defaults change, so follow the links before you rely on a detail.

| | [Codex](codex.md) | [OpenCode](opencode.md) | [Pi](pi.md) |
|---|---|---|---|
| Language | Rust | TypeScript | TypeScript |
| Tool calls in one step | Start during the stream; run alone unless marked parallel-safe | Start during the stream and can overlap | Parallel unless a tool is marked sequential |
| Compaction starts | At 90% of the context window, or lower if configured | With 15% of the window left, or 16,000 tokens if that is more (windows of 32,000 tokens and up) | With 16,384 tokens left |
| Approvals | Policy rules plus an approval mode | Allow, ask or deny rules; new agents allow almost everything | No built-in approval for each tool call; extensions can add it |
| Built-in sandbox | Available: Seatbelt on macOS, Bubblewrap and seccomp on Linux, a restricted token on Windows if turned on. The active policy decides when it applies | None | None by default |
| Session storage | JSONL log | SQLite | JSONL file holding a tree |
| Extended through | Hooks | Plugins and hooks | TypeScript extensions |

## Add a breakdown

Pick a harness whose source is public. Follow the same section order as the pages above, name the commit you read, and link each claim to its lines. Say what you could not find. Do not use leaked or decompiled code.
