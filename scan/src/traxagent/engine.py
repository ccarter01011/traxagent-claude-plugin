"""Rule loader and matcher dispatch. Rules are YAML files; matchers: regex, jsonpath, python."""

import glob
import hashlib
import os
import re
from dataclasses import asdict, dataclass

import yaml

from . import checks

RULES_DIR = os.path.join(os.path.dirname(__file__), "rules")
SEVERITIES = ("critical", "high", "medium", "low", "info")
IGNORE = re.compile(r"traxagent:ignore\s+([A-Z0-9\-, ]+)")


@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    file: str
    line: int = 0
    server: str = ""
    message: str = ""
    fix: str = ""
    fingerprint: str = ""
    weight: int = 0

    def to_dict(self):
        return {k: v for k, v in asdict(self).items() if v not in ("", 0) or k in ("line", "weight")}


def fingerprint(secret):
    """Stable id for a secret without keeping it: first 12 hex of SHA-256 of the whole value."""
    return "sha256:" + hashlib.sha256(secret.encode()).hexdigest()[:12]


def load_rules(extra_dir=None):
    rules = []
    for d in [RULES_DIR] + ([extra_dir] if extra_dir else []):
        for p in sorted(glob.glob(os.path.join(d, "**", "*.y*ml"), recursive=True)):
            with open(p, encoding="utf-8") as f:
                r = yaml.safe_load(f)
            if not isinstance(r, dict) or not r.get("id"):
                raise ValueError(f"{p}: a rule needs an id")
            if r.get("severity") not in SEVERITIES:
                raise ValueError(f"{p}: severity must be one of {', '.join(SEVERITIES)}")
            r.setdefault("weight", 0)
            r.setdefault("applies_to", [])
            rules.append(r)
    return rules


def _jsonpath(data, path):
    """Values at a small JSONPath subset: $, .key, .*, [*], [n]. Yields (value, [keys walked])."""
    toks = re.findall(r"\.([A-Za-z0-9_\-]+|\*)|\[(\*|\d+)\]", path[1:] if path.startswith("$") else path)
    level = [(data, [])]
    for key, idx in toks:
        nxt = []
        for node, trail in level:
            if key == "*" or idx == "*":
                items = node.items() if isinstance(node, dict) else enumerate(node) if isinstance(node, list) else []
                nxt += [(v, trail + [k]) for k, v in items]
            elif key and isinstance(node, dict) and key in node:
                nxt.append((node[key], trail + [key]))
            elif idx and isinstance(node, list) and int(idx) < len(node):
                nxt.append((node[int(idx)], trail + [int(idx)]))
        level = nxt
    return level


def _line_of(text, needle):
    i = text.find(needle) if needle else -1
    return text.count("\n", 0, i) + 1 if i >= 0 else 0


def _ignored(text, line, rule_id):
    if not line:
        return False
    lines = text.splitlines()
    for ln in (line - 1, line - 2):
        if 0 <= ln < len(lines):
            m = IGNORE.search(lines[ln])
            if m and rule_id in [x.strip() for x in m.group(1).split(",")]:
                return True
    return False


def _fmt(rule, **kw):
    try:
        return rule.get("message", rule["title"]).format(**{k: v for k, v in kw.items() if v is not None})
    except (KeyError, IndexError):
        return rule.get("message", rule["title"])


def run(configs, rules):
    out = []

    def add(rule, cfg, line=0, server="", secret=None, **kw):
        if _ignored(cfg.text, line, rule["id"]):
            return
        f = Finding(rule["id"], rule["severity"], rule["title"], cfg.path, line, str(server or ""),
                    _fmt(rule, server=server or "this setting", **kw), rule.get("fix", ""),
                    fingerprint(secret) if secret else "", int(rule.get("weight", 0)))
        if f not in out:
            out.append(f)

    for rule in rules:
        m, kinds = rule.get("matcher") or {}, set(rule.get("applies_to") or [])
        targets = [c for c in configs if not kinds or c.kind in kinds]
        t = m.get("type")
        if t == "regex":
            pat = re.compile(m["pattern"])
            for c in targets:
                for i, line in enumerate(c.text.splitlines(), 1):
                    for hit in pat.finditer(line):
                        val = hit.group(m.get("group", 0))
                        if val.startswith("$") or "${" in val:
                            continue
                        add(rule, c, i, secret=val, kind=checks.kind_of(val))
        elif t == "jsonpath":
            pat = re.compile(m.get("pattern", ".*"))
            for c in targets:
                for val, trail in _jsonpath(c.data, m["path"]):
                    if isinstance(val, (str, int, float, bool)) and pat.search(str(val)):
                        server = trail[1] if len(trail) > 1 and trail[0] == "mcpServers" else ""
                        add(rule, c, _line_of(c.text, str(val)), server, match=val)
        elif t == "python":
            fn = getattr(checks, m["check"], None)
            if fn is None:
                raise ValueError(f"{rule['id']}: no check named {m['check']}")
            for hit in fn(targets if kinds else configs, **(m.get("args") or {})):
                c = hit.pop("config")
                add(rule, c, hit.pop("line", 0) or _line_of(c.text, hit.get("needle", "")), hit.pop("server", ""),
                    secret=hit.pop("secret", None), **{k: v for k, v in hit.items() if k != "needle"})
        else:
            raise ValueError(f"{rule['id']}: unknown matcher type {t!r}")
    return out
