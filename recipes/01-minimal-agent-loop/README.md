# 01 Minimal agent loop

A tool-calling loop in about 100 lines: call the model, run the tools it asks for, feed the results back, stop when it answers or hits a step limit.

## Files

- `agent_loop.py`: the loop, a `Tool` class, a safe calculator tool, a scripted fake model and a demo.
- `openai_compat.py`: a model adapter for any OpenAI-compatible `/chat/completions` endpoint. **Not tested against a live endpoint.**
- `test_agent_loop.py`: offline tests.

## Run it

```
python3 -m unittest discover -s recipes/01-minimal-agent-loop -p 'test_*.py'
```

Real output:

```
.........
----------------------------------------------------------------------
Ran 9 tests in 0.712s

OK
```

Demo (scripted model, no key):

```
cd recipes/01-minimal-agent-loop && python3 agent_loop.py
```

```
system -> You are a helpful agent.
user -> What is 6 * 7?
assistant -> [{'id': 'c1', 'type': 'function', 'function': {'name': 'calculate', 'arguments': '{"expression": "6 * 7"}'}}]
tool -> 42
assistant -> 6 * 7 = 42.
stop_reason: done steps: 2
```

## How it works

- The model is any callable `model(messages, tool_schemas) -> assistant message` in the OpenAI chat shape. Swap in a real one without touching the loop.
- `run_agent` returns `stop_reason`: `done` (model answered without tool calls), `max_steps` (limit hit), `cut_off` (the reply hit the output limit, so neither its text nor its tool calls are used) or `model_error` (the model call raised or returned something malformed).
- `execute_tool_call` never raises. Unknown tool, invalid JSON arguments, a missing, extra or wrongly typed argument, or an exception inside the tool all become an `error: ...` string sent back as the tool result, so the model can correct itself. Results over 2000 characters are cut, with a note saying so.
- The demo tool uses the `ast` module and allows numbers with `+ - * /` only. It never calls `eval`. There is no shell tool.

## Real model (untested)

```
export EA_BASE_URL=https://your-host/v1 EA_MODEL=your-model EA_API_KEY=...
cd recipes/01-minimal-agent-loop && python3 openai_compat.py
```

The adapter is only checked against a local stub server that returns a canned reply (one test). That shows the request path, headers and parsing; it says nothing about how any real provider behaves. Treat it as a starting point.

## Does not cover

Streaming, retries and backoff, request timeouts beyond a plain socket timeout, limits on tokens or time, parallel tool execution, conversation memory across runs, JSON Schema validation beyond required keys and simple types, and any permission checks (see recipe 03).
