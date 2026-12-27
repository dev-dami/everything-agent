# 3. Context

Context is everything the model sees on one call: instructions, tool definitions, history, tool results and retrieved documents. In a basic loop it grows with every step.

## A bigger window does not solve it

- Chroma tested 18 models and found that performance [became less reliable as input grew](https://www.trychroma.com/research/context-rot), even on simple tasks. Text that is related to the question but does not answer it made things worse.
- An earlier paper, [Lost in the Middle](https://arxiv.org/abs/2307.03172), found that models often did best when the relevant information was at the start or end of the input, and markedly worse when it was in the middle.

These studies cover particular models and tasks, so measure your own. The lesson to plan around: text that fits in the window is not always used well.

Anthropic states the goal as the [smallest set of high-signal tokens](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) that makes the outcome you want likely.

## Find out where the tokens go

Before you change anything, log the size of each part on every call:

```text
step 14   system 1,900 | tools 6,200 | history 8,400 | tool results 71,000
```

The numbers are made up. The point is to see which part is growing. If it is tool results, a shorter system prompt will not help.

## Load up front or on demand?

| Approach | Good for | Cost |
| --- | --- | --- |
| Up front | Small, stable facts needed on most steps | Paid on every call, relevant or not |
| On demand | Large or changing data | More steps, and the agent may not look |
| Both | Most long-running agents, in our opinion | Two mechanisms to maintain |

On demand means keeping light references, such as file paths, queries and links, and reading them through tools when needed. Anthropic describes [this approach and the hybrid](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents), and notes that exploring at run time is slower than using data prepared in advance.

## Making room

Try these in order. The order is our opinion: it runs from least to most disruptive.

**1. Return less.** Page, filter and cap results inside the tool. See [chapter 2](02-tools.md).

**2. Clear old tool results.** Replace a large, old result with a short note such as `[cleared: orders_search, 340 rows, saved to results/14.json]`. Anthropic calls this one of the [safest, lightest forms of compaction](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents).

**3. Keep notes outside the window.** The agent writes its plan, decisions and progress to a file, then reads them back later. Notes can go stale, so date them.

**4. Compact.** Summarise the history and continue from the summary.

```python
def compact(messages, keep_recent=6):
    head, middle, recent = split(messages, keep_recent)  # never part a call from its result
    summary = model(SUMMARY_PROMPT, middle)
    return head + [note(summary)] + recent
```

Ask the summary for specific things:

- the goal and the user's constraints, in their own words
- decisions made, and why
- what was tried and failed
- the current state, with exact file names and IDs
- what comes next

Compaction loses information, and you may not notice until much later. Anthropic advises tuning the prompt on complex traces, [first for recall, then for precision](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents). Save the full history outside the window so that you can inspect what was lost.

**5. Use a subagent.** It explores in its own window and returns a short result. This suits searching and reading. [Chapter 1](01-agent-loop.md) covers the risks.

## Caching changes the sums

Prompt caching lets a provider reuse work on repeated opening tokens. Details vary by provider and model. OpenAI's guide, for example, says reuse needs the [whole prefix to match](https://developers.openai.com/api/docs/guides/prompt-caching), and that changing tool names, descriptions, schemas or order can affect it.

For prefix caches, that leads to a layout:

```text
[ stable instructions ][ tool definitions ][ history, append only ][ newest message ]
```

- Put timestamps and per-user details late, not in the first line.
- Keep tool order fixed. The MCP specification asks servers to [return tools in a deterministic order](https://modelcontextprotocol.io/specification/2026-07-28/server/tools), partly for this reason.
- Append to history instead of editing it.

This pulls against the previous section. Clearing or compacting [changes the prefix and can reset reuse](https://developers.openai.com/api/docs/guides/prompt-caching). So trim rarely and in large batches, not a little on every step. Track cached and uncached tokens separately to see the effect.

## Common failures

| What you see | Likely cause | First thing to try |
| --- | --- | --- |
| Forgets a rule late in a run | The rule was summarised away or buried | Keep rules in the fixed part, never in the summary |
| Repeats work after compaction | The summary left out what was done | Add "tried and failed" and "done" sections |
| Confident answer from old data | A stale result is still in history | Clear it, or label it with a time |
| Cost jumps with no new traffic | The prefix changed | Compare the first tokens of two calls |

## Test it

Take a long run that worked. Force a compaction halfway and run it again. Then ask questions whose answers appear only in the removed part. If the agent guesses instead of looking them up, fix the summary or give it a way to search the saved history.

## Next

- Chapter 4: [Permissions and safety](04-permissions-and-safety.md)
- Build it: [Context compaction](../recipes/04-context-compaction/README.md)
- Browse: [Context engineering](../context-engineering/README.md)
