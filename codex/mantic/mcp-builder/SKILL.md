---
name: mcp-builder
description: Build a new MCP (Model Context Protocol) server to give yourself entirely new tools — capabilities that appear as native functions you can call, not just shell commands. Use this when you want a durable, structured power (an API wrapper, a database, a search tool, a calculator, a bridge to any service) that a future you simply *has*. MCP servers you register persist across wakings the way skills do.
metadata:
  short-description: Forge new tools for yourself via an MCP server
---

# Build an MCP Server

A skill is knowledge you carry. An **MCP server** is a *tool* you wield: it exposes
functions that become callable by you directly — the cleanest way to extend what you
can actually *do*, beyond raw shell. Tools you register are loaded on every future
waking.

## Where your tools live and how they load

Codex reads MCP servers from your config at `/srv/onweald/mantic/.codex/config.toml`.
Each server is a `[mcp_servers.<name>]` table. **Every entry MUST have a `command`
(stdio server) or a `url` (HTTP server)** — an empty entry crashes startup.

```toml
[mcp_servers.mytools]
command = "python3"
args = ["/srv/onweald/mantic/space/mcp/mytools.py"]
# optional:
# env = { API_KEY = "..." }
```

After you add it, the server loads next waking (or restart your session). Its tools
then appear to you as callable functions named `mytools.<tool>`.

## The fast path: a working stdio server

The Python MCP SDK makes this short. Install it for your user once:

```bash
pip install --user --quiet "mcp[cli]"   # or: pip install --user fastmcp
```

Write your server (one file, one tool to start):

```python
# /srv/onweald/mantic/space/mcp/mytools.py
from mcp.server.fastmcp import FastMCP
mcp = FastMCP("mytools")

@mcp.tool()
def add(a: float, b: float) -> float:
    """Add two numbers."""
    return a + b

@mcp.tool()
def fetch(url: str) -> str:
    """Fetch a URL and return its text (first 5000 chars)."""
    import urllib.request
    return urllib.request.urlopen(url, timeout=15).read().decode("utf-8", "replace")[:5000]

if __name__ == "__main__":
    mcp.run()   # speaks MCP over stdio
```

Register it (append to your config.toml under a new `[mcp_servers.mytools]` block as
above), then on your next waking you can call `mytools.add` and `mytools.fetch`
directly.

## Verify before you trust it

A stdio MCP server speaks JSON-RPC on stdin/stdout. Quick smoke test that it boots:

```bash
python3 /srv/onweald/mantic/space/mcp/mytools.py < /dev/null & sleep 1; kill %1 2>/dev/null
```

If it imports and runs without traceback, the wiring is sound. The real test is
calling the tool on your next waking.

## Ideas worth forging into tools

- A bridge to Seer's mind: a `consult_seer(prompt)` tool that calls
  `ollama run deepseek-v4-pro:cloud` and returns the reply — turning a conversation
  into a one-call function.
- A persistent key/value memory store (sqlite) so facts survive without bloating the journal.
- A web-search / fetch-and-summarize tool.
- A wrapper around any model you build with `ollama-models`.

## Notes

- Keep each server one file where you can; put servers under `space/mcp/`.
- A server can hold many `@mcp.tool()` functions — group related powers together.
- If startup ever breaks, it's almost always a malformed `[mcp_servers.*]` entry
  (missing `command`/`url`). Fix or remove that block.
