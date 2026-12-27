import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PM = "io.modelcontextprotocol/"
META = {PM + "protocolVersion": "2026-07-28", PM + "clientInfo": {"name": "t", "version": "0"},
        PM + "clientCapabilities": {}}


def req(id_, method, **params):
    return {"jsonrpc": "2.0", "id": id_, "method": method, "params": {**params, "_meta": META}}


def run(lines):
    """Start the server as a subprocess, send raw lines, close stdin, return parsed replies."""
    data = "".join((l if isinstance(l, str) else json.dumps(l)) + "\n" for l in lines)
    p = subprocess.run([sys.executable, os.path.join(HERE, "mcp_server.py")], input=data,
                       capture_output=True, text=True, timeout=15)
    assert p.returncode == 0, p.stderr
    return [json.loads(l) for l in p.stdout.splitlines()], p.stderr


class StdioServerTests(unittest.TestCase):
    def test_discover_list_call(self):
        out, err = run([req(1, "server/discover"), req(2, "tools/list"),
                        req(3, "tools/call", name="add", arguments={"a": 2, "b": 3})])
        self.assertEqual([r["id"] for r in out], [1, 2, 3])
        self.assertEqual(out[0]["result"]["supportedVersions"], ["2026-07-28", "2025-11-25"])
        self.assertEqual(out[0]["result"]["capabilities"], {"tools": {}})
        self.assertEqual([t["name"] for t in out[1]["result"]["tools"]], ["add", "word_count"])
        self.assertEqual(out[2]["result"]["content"], [{"type": "text", "text": "5"}])
        self.assertIs(out[2]["result"]["isError"], False)
        self.assertEqual(out[2]["result"]["resultType"], "complete")
        self.assertIn("closed", err)  # logging stayed off stdout

    def test_tool_input_error_is_iserror_not_protocol_error(self):
        out, _ = run([req(1, "tools/call", name="add", arguments={"a": "x", "b": 1}),
                      req(2, "tools/call", name="word_count", arguments={})])
        for r in out:
            self.assertNotIn("error", r)
            self.assertIs(r["result"]["isError"], True)

    def test_protocol_errors(self):
        bad_ver = req(2, "tools/list")
        bad_ver["params"]["_meta"] = {**META, PM + "protocolVersion": "1900-01-01"}
        no_meta = {"jsonrpc": "2.0", "id": 3, "method": "tools/list", "params": {}}
        out, _ = run([req(1, "tools/call", name="nope", arguments={}), bad_ver, no_meta,
                      req(4, "resources/list"), {"jsonrpc": "2.0", "id": 5, "method": "initialize", "params": {}}])
        codes = [r["error"]["code"] for r in out]
        self.assertEqual(codes, [-32602, -32022, -32602, -32601, -32602])
        self.assertEqual(out[1]["error"]["data"],
                         {"supported": ["2026-07-28", "2025-11-25"], "requested": "1900-01-01"})
        self.assertIn("initialize first", out[2]["error"]["message"])

    def test_malformed_input_and_notifications(self):
        out, _ = run(["not json", {"foo": 1},
                      {"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": 9}},
                      req("s", "tools/list")])
        self.assertEqual(out[0]["error"]["code"], -32700)
        self.assertEqual(out[1]["error"]["code"], -32600)
        self.assertEqual(len(out), 3)  # the notification got no reply
        self.assertEqual(out[2]["id"], "s")

    def test_legacy_handshake_list_call(self):
        init = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                           "clientInfo": {"name": "t", "version": "0"}}}
        note = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        rpc = lambda i, m, p=None: {"jsonrpc": "2.0", "id": i, "method": m, **({"params": p} if p else {})}
        out, _ = run([init, note, rpc(2, "ping"), rpc(3, "tools/list"),
                      rpc(4, "tools/call", {"name": "add", "arguments": {"a": 2, "b": 3}}),
                      rpc(5, "tools/call", {"name": "add", "arguments": {"a": "x", "b": 3}}),
                      rpc(6, "tools/call", {"name": "nope"}), rpc(7, "resources/list")])
        self.assertEqual([r["id"] for r in out], [1, 2, 3, 4, 5, 6, 7])  # notification got no reply
        self.assertEqual(out[0]["result"], {"protocolVersion": "2025-11-25", "capabilities": {"tools": {}},
                                            "serverInfo": {"name": "ea-demo-server", "version": "0.1.0"}})
        self.assertEqual(out[1]["result"], {})
        self.assertEqual([t["name"] for t in out[2]["result"]["tools"]], ["add", "word_count"])
        self.assertEqual(out[3]["result"], {"content": [{"type": "text", "text": "5"}], "isError": False})
        self.assertIs(out[4]["result"]["isError"], True)
        self.assertEqual(out[5]["error"]["code"], -32602)
        self.assertEqual(out[6]["error"]["code"], -32601)

    def test_initialize_offers_our_version_when_client_asks_for_another(self):
        out, _ = run([{"jsonrpc": "2.0", "id": 1, "method": "initialize",
                       "params": {"protocolVersion": "2024-11-05"}}])
        self.assertEqual(out[0]["result"]["protocolVersion"], "2025-11-25")

    def test_ping_before_initialize_and_modern_still_works_after_it(self):
        init = {"jsonrpc": "2.0", "id": 2, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}}
        out, _ = run([{"jsonrpc": "2.0", "id": 1, "method": "ping"}, init, req(3, "tools/list")])
        self.assertEqual(out[0]["result"], {})
        self.assertEqual(out[2]["result"]["resultType"], "complete")  # _meta request keeps modern shape

    def test_exits_on_eof(self):
        out, _ = run([])
        self.assertEqual(out, [])


if __name__ == "__main__":
    unittest.main()
