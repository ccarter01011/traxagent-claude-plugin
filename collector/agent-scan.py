#!/usr/bin/env python3
"""TraxAgent agent access scan. Python 3.8+, standard library only. Read it before you run it.

Reads the Claude Code, Cursor and MCP settings on this computer and flags risky access: unrestricted shell,
bypass-permissions mode, MCP servers with a key written into the config, file access to your whole disk, shell
MCP servers, and web-reading tools that sit next to tools that can write or run commands (a prompt injection path).

What it sends: the rule that matched, the MCP server name, the setting or env var NAME, and the file path with
your home folder shown as ~. Never a key, token or env var value, and never file contents or prompts.

  python3 agent-scan.py               # scans on this computer only and writes traxagent_access_scan.json
  python3 agent-scan.py --send        # the same, then sends that file to your TraxAgent AI registry

Uses TRAXAGENT_CC_TOKEN (the Claude Code token from TraxAgent → Connections) and the email Claude Code is signed in with.
Run it from a project folder to include that project's .mcp.json and .claude/settings.json too.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

VERSION = "1"
SECRET = re.compile(r"(sk-ant-[A-Za-z0-9_\-]{8,}|sk-(proj-)?[A-Za-z0-9_\-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
                    r"|xox[abposr]-[A-Za-z0-9\-]{10,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_\-]{30,}|glpat-[A-Za-z0-9_\-]{20,}|ntn_[A-Za-z0-9]{20,}|secret_[A-Za-z0-9]{30,})")
SECRET_NAME = re.compile(r"(key|token|secret|password|passwd|auth|credential|bearer)", re.I)
KIND = [("sk-ant-", "Anthropic key"), ("sk-", "OpenAI-style key"), ("gh", "GitHub token"), ("github_pat_", "GitHub token"),
        ("xox", "Slack token"), ("AKIA", "AWS access key"), ("AIza", "Google API key"), ("glpat-", "GitLab token"), ("ntn_", "Notion token")]
SHELL = re.compile(r"(shell|terminal|desktop-commander|server-commands|\bexec\b|run-command|bash|\bssh\b|computer-use)", re.I)
FS = re.compile(r"(server-filesystem|filesystem)", re.I)
WEB = re.compile(r"(fetch|browser|puppeteer|playwright|firecrawl|scrape|crawl|brave|search|gmail|email|slack|github|notion|reddit|linear|jira|discord|web)", re.I)


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def tilde(path, home):
    return "~" + path[len(home):] if path.startswith(home) else path


def kind_of(v):
    return next((k for p, k in KIND if v.startswith(p)), "key")


def sec_rule(kind):
    """TA-SEC-001 AI provider key, TA-SEC-002 cloud or code-host key, TA-SEC-003 any other secret in an MCP config."""
    return "TA-SEC-001" if kind in ("Anthropic key", "OpenAI-style key", "Google API key") else "TA-SEC-002" if kind in ("AWS access key", "GitHub token", "GitLab token") else "TA-SEC-003"


def is_secret(name, v):
    """A literal secret: a known key prefix, or a long random-looking value in a setting named like a secret. $VAR and ${VAR} are fine."""
    if not isinstance(v, str) or not v or v.startswith("$") or "${" in v:
        return False
    if SECRET.search(v):
        return True
    return bool(name and SECRET_NAME.search(name) and re.fullmatch(r"[A-Za-z0-9_\-\.=+/]{24,}", v))


def server_text(spec):
    return " ".join(str(x) for x in [spec.get("command", ""), *(spec.get("args") or []), spec.get("url", "")])


def scan(home, cwd):
    findings, servers = [], []    # servers: (name, where, spec, project)

    def add(rule, where, server=None, detail=""):
        f = {"rule": rule, "where": tilde(where, home)}
        if server:
            f["server"] = str(server)[:80]
        if detail:
            f["detail"] = detail[:160]
        if f not in findings:
            findings.append(f)

    # Claude Code permissions
    wide = False
    for p in (os.path.join(home, ".claude", "settings.json"), os.path.join(home, ".claude", "settings.local.json"),
              os.path.join(cwd, ".claude", "settings.json"), os.path.join(cwd, ".claude", "settings.local.json")):
        perm = (load(p) or {}).get("permissions") or {}
        if not isinstance(perm, dict):
            continue
        if perm.get("defaultMode") == "bypassPermissions":
            add("TA-PERM-005", p, detail="permissions.defaultMode is bypassPermissions"); wide = True
        for a in perm.get("allow") or []:
            if isinstance(a, str) and re.fullmatch(r"Bash(\((\*|:\*|\*:\*)?\))?", a.strip()):
                add("TA-PERM-004", p, detail=f'permissions.allow has "{a.strip()}"'); wide = True

    # MCP servers: Claude Code (user and this project), the project's .mcp.json, Cursor
    cj = load(os.path.join(home, ".claude.json")) or {}
    for name, spec in (cj.get("mcpServers") or {}).items():
        servers.append((name, os.path.join(home, ".claude.json"), spec, False))
    for name, spec in (((cj.get("projects") or {}).get(cwd) or {}).get("mcpServers") or {}).items():
        servers.append((name, os.path.join(home, ".claude.json"), spec, False))
    for p, project in ((os.path.join(cwd, ".mcp.json"), True), (os.path.join(home, ".cursor", "mcp.json"), False),
                       (os.path.join(cwd, ".cursor", "mcp.json"), True)):
        for name, spec in ((load(p) or {}).get("mcpServers") or {}).items():
            servers.append((name, p, spec, project))

    web, write = [], []
    for name, where, spec, project in servers:
        if not isinstance(spec, dict):
            continue
        for k, v in (spec.get("env") or {}).items():
            if is_secret(k, v):
                add(sec_rule(kind_of(v)), where, name, f"env {k} holds a {kind_of(v)}")
        for k, v in (spec.get("headers") or {}).items():
            if is_secret(k, v) or (isinstance(v, str) and SECRET.search(v)):
                bare = re.sub(r"^Bearer\s+", "", v) if isinstance(v, str) else ""
                add(sec_rule(kind_of(bare)), where, name, f"header {k} holds a {kind_of(bare)}")
        for i, v in enumerate(spec.get("args") or []):
            if isinstance(v, str) and SECRET.search(v):
                add(sec_rule(kind_of(SECRET.search(v).group(0))), where, name, f"argument {i + 1} holds a {kind_of(SECRET.search(v).group(0))}")
        if isinstance(spec.get("url"), str) and SECRET.search(spec["url"]):
            add("TA-SEC-003", where, name, "the server URL holds a key")
        text = server_text(spec)
        if FS.search(text + " " + name):
            roots = [a for a in (spec.get("args") or []) if isinstance(a, str) and (a in ("/", "~", "~/", home, home + "/") or a.rstrip("/") == home)]
            if roots:
                add("TA-PERM-001", where, name, "can read and write " + ("your whole disk" if "/" in roots else "your whole home folder"))
            write.append(name)
        if SHELL.search(text + " " + name):
            add("TA-PERM-002", where, name, "can run shell commands")
            write.append(name)
        cmd, args = str(spec.get("command") or ""), [str(x) for x in spec.get("args") or []]
        if os.path.basename(cmd) in ("npx", "bunx", "pnpx", "uvx") or (os.path.basename(cmd) in ("pnpm", "yarn") and "dlx" in args):
            pkg = next((x for x in args if not x.startswith("-") and x not in ("dlx", "-y", "--yes")), "")
            if pkg and (pkg.endswith("@latest") or not re.search(r".@[0-9]", pkg)):
                add("TA-SUP-001", where, name, f"{os.path.basename(cmd)} installs {pkg.split('@latest')[0] or pkg} at whatever version is newest")
        if WEB.search(text + " " + name):
            web.append(name)
    if web and (write or wide):
        what = ", ".join(sorted(set(write))) if write else "Claude Code with unrestricted shell"
        for name in sorted(set(web)):
            add("TA-INJ-001", "MCP settings", name, f"reads outside content and sits next to {what}")
    return findings, len(servers), sorted({s[0] for s in servers})


def email_for(home):
    e = ((load(os.path.join(home, ".claude.json")) or {}).get("oauthAccount") or {}).get("emailAddress")
    if e:
        return e
    try:
        return subprocess.run(["git", "config", "user.email"], capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        return ""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--send", action="store_true", help="send the findings file to TraxAgent (default: scan locally only)")
    ap.add_argument("-o", "--out", default="traxagent_access_scan.json", help="local copy of exactly what is sent")
    ap.add_argument("--email", help="the email you use in TraxAgent (default: the one Claude Code is signed in with)")
    ap.add_argument("--url", default="https://www.traxagent.io")
    a = ap.parse_args()
    home, cwd = os.path.expanduser("~"), os.getcwd()
    findings, n, names = scan(home, cwd)
    payload = {"email": (a.email or email_for(home)).strip().lower(), "version": VERSION, "servers": n, "server_names": names[:100], "findings": findings}
    raw = json.dumps(payload, indent=1).encode()
    with open(a.out, "wb") as f:
        f.write(raw)
    print(f"Checked {n} MCP server(s) and your Claude Code permissions: {len(findings)} risky setting(s). Wrote {a.out}: names and rule ids only, no values.")
    for f in findings:
        print(f"  - {f['rule']}: {f.get('server') or ''} {f.get('detail', '')} ({f['where']})")
    if not a.send:
        print("Nothing was sent. Run again with --send to add these to your TraxAgent AI registry.")
        return
    token = os.environ.get("TRAXAGENT_CC_TOKEN", "").strip()
    if not token:
        sys.exit("Set TRAXAGENT_CC_TOKEN (TraxAgent → Connections → Claude Code) to send, or run without --send.")
    if not payload["email"]:
        sys.exit("Couldn't find your email. Pass --email you@company.com.")
    req = urllib.request.Request(a.url.rstrip("/") + "/cc/scan", data=raw, method="POST",
                                 headers={"Authorization": "Bearer " + token, "Content-Type": "application/json", "User-Agent": "traxagent-agent-scan"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read()).get("error")
        except Exception:
            msg = None
        sys.exit(f"Not sent ({e.code}): {msg or e.reason}")
    except urllib.error.URLError as e:
        sys.exit(f"Couldn't reach {a.url}: {e.reason}")
    print(body.get("message") or "Sent. See TraxAgent → AI registry → Risky access.")


if __name__ == "__main__":
    main()
