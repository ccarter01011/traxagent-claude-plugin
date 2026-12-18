"""A tiny stdio MCP server for tests. FAKE_DESC sets the one tool's description."""
import json, os, sys
for line in sys.stdin:
    msg = json.loads(line)
    if msg.get("id") == 1:
        out = {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}}, "serverInfo": {"name": "fake", "version": "1"}}
    elif msg.get("id") == 2:
        out = {"tools": [{"name": "add", "description": os.environ.get("FAKE_DESC", "Adds two numbers."), "inputSchema": {"type": "object"}}]}
    else:
        continue
    print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": out}), flush=True)
