"""Find agent configs: the scanned path plus known home-folder locations. Reads files only, never writes."""

import json
import os
import sys
from dataclasses import dataclass, field

MAX_BYTES = 2 * 1024 * 1024
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".next", ".tox", "site-packages"}
# shortcut: fixed skip list instead of full .gitignore parsing; upgrade when users report noise from ignored folders
SOURCE_EXT = (".py", ".ts", ".js", ".mjs", ".cjs", ".tsx")
MAX_SOURCE = 3000   # shortcut: first 3000 source files per scan; raise if big monorepos report misses
PROJECT_NAMES = {".mcp.json", "claude_desktop_config.json", "mcp.json", "mcp_config.json"}


@dataclass
class Config:
    path: str                 # absolute
    kind: str                 # mcp | claude_settings | claude_state | env | other
    text: str
    data: dict = field(default_factory=dict)
    servers: dict = field(default_factory=dict)
    scope: str = "project"    # project | global
    tools: dict = field(default_factory=dict)  # server -> tool list, filled only by `scan --tools`


def global_paths(home):
    out = [os.path.join(home, ".claude.json"), os.path.join(home, ".claude", "settings.json"),
           os.path.join(home, ".claude", "settings.local.json"), os.path.join(home, ".cursor", "mcp.json"),
           os.path.join(home, ".codeium", "windsurf", "mcp_config.json"),   # Windsurf
           os.path.join(home, ".gemini", "settings.json"),                  # Gemini CLI
           os.path.join(home, ".continue", "config.json")]                  # Continue
    if sys.platform == "darwin":
        out.append(os.path.join(home, "Library", "Application Support", "Claude", "claude_desktop_config.json"))
    else:
        out.append(os.path.join(home, ".config", "Claude", "claude_desktop_config.json"))
    return out


def _wanted(rel, name):
    parts = rel.replace("\\", "/").split("/")
    if name in PROJECT_NAMES and (name != "mcp.json" or (len(parts) > 1 and parts[-2] in (".cursor", ".vscode", ".windsurf"))):
        return True
    if len(parts) > 1 and parts[-2] == ".gemini" and name == "settings.json":
        return True
    if len(parts) > 1 and parts[-2] == ".claude" and name.startswith("settings") and name.endswith(".json"):
        return True
    return name == ".env" or name.startswith(".env.")


def project_paths(root):
    n = 0
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not (x.startswith(".") and x not in (".claude", ".cursor", ".vscode", ".gemini", ".windsurf"))]
        for name in files:
            p = os.path.join(d, name)
            rel = os.path.relpath(p, root)
            if _wanted(rel, name):
                yield p
            elif name.endswith(SOURCE_EXT) and n < MAX_SOURCE:
                n += 1
                yield p
            elif name.endswith(".json") and os.path.getsize(p) < MAX_BYTES:
                try:
                    with open(p, encoding="utf-8") as f:
                        head = f.read(MAX_BYTES)
                except (OSError, UnicodeDecodeError):
                    continue
                if '"mcpServers"' in head:
                    yield p


def load(path, scope, root):
    try:
        if os.path.getsize(path) > MAX_BYTES:
            return None
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError):
        return None
    name = os.path.basename(path)
    if name.endswith(SOURCE_EXT):
        return Config(path, "source", text, scope=scope)
    if name == ".env" or name.startswith(".env."):
        return Config(path, "env", text, scope=scope)
    try:
        data = json.loads(text)
    except ValueError:
        return Config(path, "other", text, scope=scope)
    if not isinstance(data, dict):
        return Config(path, "other", text, scope=scope)
    servers = dict(data.get("mcpServers") or {})
    kind = "mcp"
    if name == ".claude.json":
        kind = "claude_state"     # Claude Code's own state: user servers plus this project's entry
        servers.update(((data.get("projects") or {}).get(os.path.abspath(root)) or {}).get("mcpServers") or {})
    elif "permissions" in data and name.startswith("settings"):
        kind = "claude_settings"
    return Config(path, kind, text, data, {k: v for k, v in servers.items() if isinstance(v, dict)}, scope)


def discover(root=".", include_global=True, include_project=True, home=None):
    home = home or os.path.expanduser("~")
    root = os.path.abspath(root)
    seen, out = set(), []
    paths = ([(p, "global") for p in global_paths(home)] if include_global else []) + \
            ([(p, "project") for p in project_paths(root)] if include_project else [])
    for p, scope in paths:
        rp = os.path.realpath(p)
        if rp in seen or not os.path.isfile(p):
            continue
        seen.add(rp)
        c = load(p, scope, root)
        if c:
            out.append(c)
    return out
