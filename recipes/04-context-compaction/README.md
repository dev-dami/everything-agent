# 04 Context compaction

When a conversation passes a token budget, replace the oldest turns with one summary and keep the newest turns word for word. A tool call and its result are never separated.

## Files

- `context_compaction.py`: `compact`, `group_units`, `check_pairs`, a token estimator and an offline fallback summariser.
- `test_compaction.py`: offline tests.

## Run it

```
python3 -m unittest discover -s recipes/04-context-compaction -p 'test_*.py'
```

```
..........
----------------------------------------------------------------------
Ran 10 tests in 0.059s

OK
```

Demo (10 tool-using turns, budget 1000 tokens):

```
python3 recipes/04-context-compaction/context_compaction.py
```

```
before: 41 messages, 1763 tokens
after:  19 messages, 930 tokens, changed: True
pairs intact: True
[Summary of earlier conversation]
```

(The script also prints the start of the summary text, omitted here.)

## How it works

1. Leading system messages are kept as they are.
2. The rest is grouped into atomic units. An assistant message with tool calls plus all of its tool results is one unit, so parallel calls stay together. A broken pair in the input raises `ValueError` instead of being silently repaired.
3. If everything fits the budget, nothing changes.
4. Otherwise, walk from the newest unit backwards keeping whole units while they fit, after reserving room for the summary (a fifth of the budget by default).
5. Everything older is rendered as text and passed to `summarize(text) -> str`. The result is capped so it cannot push the total over the budget, and becomes one `user` message starting with `[Summary of earlier conversation]`.
6. On the next compaction that summary is just another old unit, so it is folded into the new one.

The newest unit is always kept, even if it alone exceeds the budget. Tokens are estimated at about four characters each; pass `count=` to use a real tokenizer.

`summarize` is where a model goes. The default `extractive_summary` truncates each line and needs no model, so tests and the demo run offline. It is lossy and only a placeholder. A real summariser should be told to keep decisions, file names, open tasks and error messages.

## Does not cover

Quality of the summary (tests use fake summarisers, so nothing here measures what is lost), exact token counts, provider-specific message rules (some APIs reject two user messages in a row or want a system role for the summary), keeping pinned facts outside the summary, retrieval of dropped turns, prompt caching effects (changing early messages invalidates a cache), and compaction of very large single tool results.
