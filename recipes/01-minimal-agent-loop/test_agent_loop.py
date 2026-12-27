import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from agent_loop import demo_tools, execute_tool_call, run_agent, scripted_model, tool_call, Tool
import openai_compat


def asst(calls=None, content=None):
    m = {"role": "assistant", "content": content}
    if calls:
        m["tool_calls"] = calls
    return m


class LoopTests(unittest.TestCase):
    def test_tool_then_answer(self):
        model = scripted_model([asst([tool_call("c1", "calculate", expression="6*7")]), asst(content="42")])
        r = run_agent(model, demo_tools(), "q")
        self.assertEqual((r["stop_reason"], r["answer"], r["steps"]), ("done", "42", 2))
        self.assertEqual(r["messages"][-2], {"role": "tool", "tool_call_id": "c1", "content": "42"})

    def test_step_limit(self):
        forever = lambda m, s: asst([tool_call("c", "calculate", expression="1+1")])
        r = run_agent(forever, demo_tools(), "q", max_steps=3)
        self.assertEqual((r["stop_reason"], r["steps"], r["answer"]), ("max_steps", 3, None))
        self.assertEqual(sum(m["role"] == "tool" for m in r["messages"]), 3)

    def test_errors_go_back_to_model_not_crash(self):
        tools = {t.name: t for t in demo_tools()}
        cases = {
            "unknown": tool_call("1", "nope"),
            "missing arg": tool_call("2", "calculate"),
            "wrong type": tool_call("3", "calculate", expression=5),
            "extra arg": tool_call("4", "calculate", expression="1", x=1),
            "tool raises": tool_call("5", "calculate", expression="__import__('os')"),
            "div by zero": tool_call("6", "calculate", expression="1/0"),
        }
        for label, call in cases.items():
            self.assertTrue(execute_tool_call(tools, call).startswith("error:"), label)
        bad_json = {"id": "7", "function": {"name": "calculate", "arguments": "{oops"}}
        self.assertIn("not valid JSON", execute_tool_call(tools, bad_json))

    def test_model_can_recover_from_tool_error(self):
        model = scripted_model([asst([tool_call("a", "calculate", expression="1/0")]),
                                asst([tool_call("b", "calculate", expression="1/1")]),
                                asst(content="1")])
        r = run_agent(model, demo_tools(), "q")
        self.assertEqual(r["stop_reason"], "done")
        self.assertTrue(r["messages"][3]["content"].startswith("error:"))

    def test_model_exception_is_reported(self):
        def broken(m, s):
            raise ConnectionError("down")
        r = run_agent(broken, demo_tools(), "q")
        self.assertEqual(r["stop_reason"], "model_error")
        self.assertIn("ConnectionError", r["error"])

    def test_long_result_is_truncated(self):
        big = Tool("big", "d", {"type": "object", "properties": {}}, lambda: "x" * 10000)
        out = execute_tool_call({"big": big}, tool_call("1", "big"))
        self.assertTrue(out.endswith("[cut: showing 2000 of 10000 characters]"))

    def test_malformed_calls_and_replies_do_not_crash(self):
        for call in ({"function": None}, {"function": {"name": ["x"]}}, {}):
            self.assertTrue(execute_tool_call({}, call).startswith("error:"), call)
        for reply in (None, asst([{"function": {"name": "calculate"}}])):
            r = run_agent(scripted_model([reply]), demo_tools(), "q")
            self.assertEqual(r["stop_reason"], "model_error", reply)

    def test_cut_off_reply_is_not_an_answer(self):
        reply = {**asst([tool_call("c", "calculate", expression="1")], "half"), "finish_reason": "length"}
        r = run_agent(scripted_model([reply]), demo_tools(), "q")
        self.assertEqual((r["stop_reason"], r["answer"], r["partial"]), ("cut_off", None, "half"))
        self.assertEqual(r["messages"][-1]["role"], "user")  # no tool call left without a result


class StubHandler(BaseHTTPRequestHandler):
    seen = {}

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        StubHandler.seen = {"path": self.path, "auth": self.headers.get("Authorization"), "body": body}
        reply = {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
            tool_call("z", "calculate", expression="2+2")]}}]}
        data = json.dumps(reply).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


class AdapterStubTest(unittest.TestCase):
    """Local stub only. Says nothing about any real provider."""

    def test_request_and_parse(self):
        srv = HTTPServer(("127.0.0.1", 0), StubHandler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            model = openai_compat.make_model(f"http://127.0.0.1:{srv.server_port}/v1", "m", "k", timeout=5)
            msg = model([{"role": "user", "content": "hi"}], [t.schema() for t in demo_tools()])
        finally:
            srv.shutdown()
            srv.server_close()
        self.assertEqual(StubHandler.seen["path"], "/v1/chat/completions")
        self.assertEqual(StubHandler.seen["auth"], "Bearer k")
        self.assertEqual(StubHandler.seen["body"]["model"], "m")
        self.assertEqual(msg["tool_calls"][0]["function"]["name"], "calculate")


if __name__ == "__main__":
    unittest.main()
