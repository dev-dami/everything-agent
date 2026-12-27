# 02 MCP server over stdio (no SDK)

A small Model Context Protocol server written with the standard library only. It exposes two tools (`add`, `word_count`) over stdio.

## Which spec

Dual-era, as the versioning page of revision **2026-07-28** allows ("Backward Compatibility with Initialization-Based Versions"). Read on modelcontextprotocol.io pages on 2026-12-27: 2026-07-28 basic/versioning, and 2025-11-25 basic/lifecycle, basic/transports (stdio) and server/tools. The server picks its behaviour from how the client opens:

- A request with `_meta` carrying `io.modelcontextprotocol/protocolVersion` and `clientCapabilities` is served statelessly under **2026-07-28** (`server/discover`, `tools/list`, `tools/call`).
- An `initialize` request switches the process to **2025-11-25** semantics: `initialize`, `notifications/initialized`, `ping`, `tools/list`, `tools/call`. Results have no `resultType` and no `_meta`.

The spec lets a dual-era server serve both on one process. Here, after `initialize`, requests without `_meta` are legacy and requests with modern `_meta` stay modern. Before `initialize`, a request with no `_meta` gets `-32602`. Check the current spec before relying on this, it changes.

## Files

- `mcp_server.py`: the server.
- `test_mcp_server.py`: starts the server as a real subprocess and talks to it over stdin/stdout.

## What it implements

- stdio framing: one JSON-RPC message per line, nothing but messages on stdout, logs on stderr, exit when stdin closes.
- `server/discover`: returns `supportedVersions` (`2026-07-28`, `2025-11-25`), `capabilities` (`tools`) and `serverInfo` in `_meta`.
- `initialize`: answers with the same version if the client asks for `2025-11-25`, otherwise with `2025-11-25` (the client then decides whether to disconnect). Also `ping` and `notifications/initialized` (no reply).
- `tools/list` and `tools/call`. Modern results carry `resultType: "complete"`; legacy results are plain.
- Errors the way the spec splits them: an unknown tool is a JSON-RPC error `-32602`; bad tool input is a normal result with `isError: true` so the model can retry.
- Missing `_meta` fields give `-32602`; an unsupported `_meta` version gives `-32022` with `data.supported`/`data.requested`; unknown methods `-32601`; bad JSON `-32700`; a request that is not valid JSON-RPC `-32600`. Notifications get no reply.

## Run it

```
python3 -m unittest discover -s recipes/02-mcp-server -p 'test_*.py'
```

```
........
----------------------------------------------------------------------
Ran 8 tests in 0.686s

OK
```

By hand:

```
cd recipes/02-mcp-server && printf '%s\n' \
 '{"jsonrpc":"2.0","id":1,"method":"server/discover","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}' \
 '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"word_count","arguments":{"text":"one two three"},"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}' \
 | python3 mcp_server.py
```

Real output (the last line is stderr):

```
{"jsonrpc":"2.0","id":1,"result":{"resultType":"complete","supportedVersions":["2026-07-28"],"capabilities":{"tools":{}},"_meta":{"io.modelcontextprotocol/serverInfo":{"name":"ea-demo-server","version":"0.1.0"}}}}
{"jsonrpc":"2.0","id":2,"result":{"resultType":"complete","content":[{"type":"text","text":"3"}],"isError":false,"_meta":{"io.modelcontextprotocol/serverInfo":{"name":"ea-demo-server","version":"0.1.0"}}}}
stdin closed, exiting
```

To use it from a client, configure the command `python3 /path/to/recipes/02-mcp-server/mcp_server.py` as a stdio server. See the next section for a real client.

## Tested with a real client

Official Python SDK, `mcp` **2.4.1**, installed with `pip install mcp` in a throwaway venv (not a dependency of this recipe; the venv was deleted). The client opened a stdio session with `ClientSession.initialize()`, listed tools and called one. A tracing wrapper showed the server received `initialize`, `notifications/initialized`, `tools/list`, `tools/call`, `tools/call`: this SDK version used the legacy handshake and did not probe `server/discover` first. Output:

```
initialize: meta=None protocol_version='2025-11-25' capabilities=ServerCapabilities(experimental=None, logging=None, prompts=None, resources=None, tools=ToolsCapability(list_changed=None), completions=None, extensions=None, tasks=None) server_info=Implementation(name='ea-demo-server', title=None, version='0.1.0', description=None, website_url=None, icons=None) instructions=None
tools: ['add', 'word_count']
call: meta=None content=[TextContent(type='text', text='5', annotations=None, meta=None)] structured_content=None is_error=False result_type='complete'
call bad: meta=None content=[TextContent(type='text', text="Invalid input: argument 'a' must be of type number", annotations=None, meta=None)] structured_content=None is_error=True result_type='complete'
```

The `result_type='complete'` is an SDK default for a field the legacy result does not carry. The modern path is covered only by the subprocess tests, not by a real client.

## Does not cover

Revisions before 2025-11-25, Streamable HTTP, resources, prompts, `outputSchema` and `structuredContent`, cancellation (the server is synchronous, so it ignores `notifications/cancelled`), progress, `subscriptions/listen`, multi round-trip requests, pagination, caching hints, authorization, rate limits, and full JSON Schema validation (only required keys, extra keys and number/string types are checked). Only one real client (Python SDK 2.4.1, legacy path) was tried; no client was tried on the modern path. A `_meta` request naming `2025-11-25` is rejected with `-32022`; that version is reached through `initialize` only. The official Python SDK is the better choice for real servers.
