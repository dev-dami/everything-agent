"""A small MCP server over stdio, no SDK. Standard library only.

Dual-era, as the spec's versioning page allows. A request carrying
_meta.io.modelcontextprotocol/* is served statelessly under 2026-07-28
(server/discover, tools/list, tools/call). An `initialize` request switches
this process to 2025-11-25 semantics (initialize, notifications/initialized,
ping, tools/list, tools/call).
"""
import json
import sys

VERSION = "2026-07-28"
LEGACY_VERSION = "2025-11-25"
SUPPORTED = [VERSION, LEGACY_VERSION]  # legacy is reached through `initialize`
SERVER_INFO = {"name": "ea-demo-server", "version": "0.1.0"}
PM = "io.modelcontextprotocol/"

TOOLS = [
    {"name": "add", "description": "Add two numbers.",
     "inputSchema": {"type": "object",
                     "properties": {"a": {"type": "number"}, "b": {"type": "number"}},
                     "required": ["a", "b"], "additionalProperties": False}},
    {"name": "word_count", "description": "Count the words in a text.",
     "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}},
                     "required": ["text"], "additionalProperties": False}},
]
HANDLERS = {
    "add": lambda a, b: str(a + b),
    "word_count": lambda text: str(len(text.split())),
}
_TYPES = {"number": (int, float), "string": str}


class RpcError(Exception):
    def __init__(self, code, message, data=None):
        self.code, self.message, self.data = code, message, data


def error(id_, code, message, data=None):
    err = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": id_, "error": err}


def result(id_, body, legacy=False):
    if not legacy:
        body = {"resultType": "complete", **body, "_meta": {PM + "serverInfo": SERVER_INFO}}
    return {"jsonrpc": "2.0", "id": id_, "result": body}


def pick_era(params, state):
    """Dual-era rule from the spec: modern _meta is served statelessly; after
    `initialize` the process serves legacy semantics. Returns True for legacy."""
    meta = params.get("_meta")
    if isinstance(meta, dict) and isinstance(meta.get(PM + "protocolVersion"), str):
        ver = meta[PM + "protocolVersion"]
        if ver == VERSION:
            if not isinstance(meta.get(PM + "clientCapabilities"), dict):
                raise RpcError(-32602, f"Invalid params: _meta must include {PM}clientCapabilities")
            return False
        raise RpcError(-32022, "Unsupported protocol version", {"supported": SUPPORTED, "requested": ver})
    if state["legacy"]:
        return True
    raise RpcError(-32602, f"Invalid params: send initialize first, or include {PM}protocolVersion "
                   f"and {PM}clientCapabilities in _meta")


def validate_args(schema, args):
    """Return an error string for bad tool input, else None."""
    if not isinstance(args, dict):
        return "arguments must be an object"
    for key in schema.get("required", []):
        if key not in args:
            return f"missing required argument '{key}'"
    for key, value in args.items():
        spec = schema["properties"].get(key)
        if spec is None:
            return f"unexpected argument '{key}'"
        if not isinstance(value, _TYPES[spec["type"]]) or isinstance(value, bool):
            return f"argument '{key}' must be of type {spec['type']}"
    return None


def call_tool(params):
    tool = next((t for t in TOOLS if t["name"] == params.get("name")), None)
    if tool is None:
        raise RpcError(-32602, f"Unknown tool: {params.get('name')}")
    problem = validate_args(tool["inputSchema"], params.get("arguments", {}))
    if problem:  # tool execution error: the model can read it and retry
        return {"content": [{"type": "text", "text": f"Invalid input: {problem}"}], "isError": True}
    try:
        text = HANDLERS[tool["name"]](**params.get("arguments", {}))
        return {"content": [{"type": "text", "text": text}], "isError": False}
    except Exception as e:
        return {"content": [{"type": "text", "text": f"Tool failed: {e}"}], "isError": True}


def initialize(params, state):
    if not isinstance(params.get("protocolVersion"), str):
        raise RpcError(-32602, "Invalid params: protocolVersion is required")
    state["legacy"] = True  # scoped to this stdio process
    # Same version back if we support it, else our latest legacy version.
    ver = params["protocolVersion"] if params["protocolVersion"] == LEGACY_VERSION else LEGACY_VERSION
    return {"protocolVersion": ver, "capabilities": {"tools": {}}, "serverInfo": SERVER_INFO}


def handle(msg, state):
    """Return a response dict, or None for notifications."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return error(msg.get("id") if isinstance(msg, dict) else None, -32600, "Invalid Request")
    if "id" not in msg:
        return None  # notification (notifications/initialized, notifications/cancelled): no reply
    id_, method = msg["id"], msg["method"]
    params = msg.get("params") or {}
    if isinstance(id_, bool) or not isinstance(id_, (str, int)):
        return error(None, -32600, "Invalid Request: id must be a string or integer")
    try:
        if method == "initialize":
            return result(id_, initialize(params, state), legacy=True)
        if method == "ping":
            return result(id_, {}, legacy=True)
        if method not in ("server/discover", "tools/list", "tools/call"):
            raise RpcError(-32601, f"Method not found: {method}")
        legacy = pick_era(params, state)
        if method == "server/discover":
            return result(id_, {"supportedVersions": SUPPORTED, "capabilities": {"tools": {}}}, legacy)
        if method == "tools/list":
            return result(id_, {"tools": TOOLS}, legacy)
        return result(id_, call_tool(params), legacy)
    except RpcError as e:
        return error(id_, e.code, e.message, e.data)


def serve(stdin=sys.stdin, stdout=sys.stdout):
    state = {"legacy": False}
    for line in stdin:  # EOF on stdin is the shutdown signal
        line = line.strip()
        if not line:
            continue
        try:
            reply = handle(json.loads(line), state)
        except json.JSONDecodeError:
            reply = error(None, -32700, "Parse error")
        if reply is not None:
            stdout.write(json.dumps(reply, separators=(",", ":")) + "\n")  # one line per message
            stdout.flush()
    print("stdin closed, exiting", file=sys.stderr)  # logs go to stderr only


if __name__ == "__main__":
    serve()
