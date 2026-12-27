"""Adapter for any OpenAI-compatible /chat/completions endpoint.

NOT TESTED AGAINST A LIVE ENDPOINT. The test suite only checks it against a
local stub server that returns a canned reply.

Environment variables:
  EA_BASE_URL  e.g. https://host.example/v1   (required)
  EA_MODEL     model name                     (required)
  EA_API_KEY   bearer token                   (optional)
"""
import json
import os
import urllib.request


def make_model(base_url=None, model=None, api_key=None, timeout=60):
    base_url = (base_url or os.environ["EA_BASE_URL"]).rstrip("/")
    model = model or os.environ["EA_MODEL"]
    api_key = api_key if api_key is not None else os.environ.get("EA_API_KEY", "")

    def call(messages, schemas):
        body = {"model": model, "messages": messages}
        if schemas:
            body["tools"] = schemas
        req = urllib.request.Request(
            base_url + "/chat/completions", data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json",
                     **({"Authorization": f"Bearer {api_key}"} if api_key else {})})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.load(resp)
        choice = data["choices"][0]
        msg = choice["message"]
        out = {"role": "assistant", "content": msg.get("content"), "finish_reason": choice.get("finish_reason")}
        if msg.get("tool_calls"):
            out["tool_calls"] = msg["tool_calls"]
        return out
    return call


if __name__ == "__main__":
    from agent_loop import demo_tools, run_agent
    r = run_agent(make_model(), demo_tools(), "What is 123 * 45? Use the tool.")
    print(r["stop_reason"], r["answer"])
