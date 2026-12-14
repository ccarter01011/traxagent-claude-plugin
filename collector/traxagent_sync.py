#!/usr/bin/env python3
"""TraxAgent local collector. Python 3.9+, standard library only.

Reads your Anthropic and/or OpenAI usage and cost reports on this computer with your own admin key,
then sends TraxAgent only the resulting snapshot: token and request counts, model ids, project and key
names, and dollar totals. Your admin keys never leave this computer, and no prompts or outputs are read.

  python3 traxagent_sync.py              # asks for keys and the upload token (input hidden), then uploads
  python3 traxagent_sync.py --dry-run    # writes the snapshot file only, so you can read it first

Keys can also come from ANTHROPIC_ADMIN_KEY, OPENAI_ADMIN_KEY and TRAXAGENT_UPLOAD_TOKEN.
The upload token (TraxAgent → Connections → "Can't share an admin key?") can only add snapshots to your account.
"""

import argparse
import getpass
import json
import os
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spend_audit import collect, openai_collect  # noqa: E402
from spend_audit import snapshot as S  # noqa: E402


def ask(var, prompt):
    v = os.environ.get(var, "").strip()
    if v or not sys.stdin.isatty():
        return v
    return getpass.getpass(prompt + " (Enter to skip): ").strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--dry-run", action="store_true", help="write the snapshot file and stop; send nothing")
    ap.add_argument("-o", "--out", default="traxagent_snapshot.json", help="local copy of exactly what is sent")
    ap.add_argument("--url", default="https://www.traxagent.io")
    args = ap.parse_args()

    ant = ask("ANTHROPIC_ADMIN_KEY", "Anthropic admin key (sk-ant-admin01-...)")
    oai = ask("OPENAI_ADMIN_KEY", "OpenAI admin key")
    if not (ant or oai):
        sys.exit("No admin key given. Set ANTHROPIC_ADMIN_KEY or OPENAI_ADMIN_KEY, or run this in a terminal to be asked.")
    token = "" if args.dry_run else ask("TRAXAGENT_UPLOAD_TOKEN", "TraxAgent upload token")
    if not args.dry_run and not token:
        sys.exit("No upload token. Create one at TraxAgent → Connections, or use --dry-run to only write the file.")

    parts = []
    for name, key, fn in (("Anthropic", ant, collect.collect), ("OpenAI", oai, openai_collect.collect)):
        if not key:
            continue
        print(f"Reading {name} usage and cost reports (read-only)...")
        try:
            parts.append(fn(key, days=args.days))
        except RuntimeError as e:   # the collectors raise '401 from /path: body'
            hint = " The key is wrong or isn't an admin key." if str(e).startswith(("401", "403")) else ""
            sys.exit(f"{name} refused the request: {str(e)[:200]}{hint}")
    snap = parts[0] if len(parts) == 1 else S.merge(*parts)
    raw = json.dumps(snap).encode()
    with open(args.out, "wb") as f:
        f.write(raw)
    print(f"Wrote {args.out} ({len(raw) // 1024} KB): counts, model ids, project and key names, dollars. No prompts, outputs or keys.")
    if args.dry_run:
        return

    req = urllib.request.Request(args.url.rstrip("/") + "/api/ingest", data=raw, method="POST",
                                 headers={"Authorization": "Bearer " + token, "Content-Type": "application/json",
                                          "User-Agent": "traxagent-local-collector"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            body = json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read()).get("error")
        except Exception:
            msg = None
        sys.exit(f"Upload failed ({e.code}): {msg or e.reason}")
    except urllib.error.URLError as e:
        sys.exit(f"Couldn't reach {args.url}: {e.reason}")
    print(f"Uploaded. Snapshot {body.get('snapshot_id', '')} is on your TraxAgent dashboard.")


if __name__ == "__main__":
    main()
