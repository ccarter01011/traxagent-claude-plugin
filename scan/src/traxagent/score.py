"""Score: 100 minus weights. Repeats of a rule count half after the first, and at most 3 hits per rule count. Any critical caps the grade at C."""

from collections import defaultdict

ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}


def score(findings):
    hits, lost = defaultdict(int), 0.0
    for f in sorted(findings, key=lambda f: -f.weight):
        hits[f.rule_id] += 1
        n = hits[f.rule_id]
        if n <= 3:
            lost += f.weight if n == 1 else f.weight / 2
    s = max(0, round(100 - lost))
    g = "A" if s >= 90 else "B" if s >= 75 else "C" if s >= 50 else "F"
    if g in ("A", "B") and any(f.severity == "critical" for f in findings):
        g = "C"
    return s, g


def ranked(findings):
    return sorted(findings, key=lambda f: (ORDER.get(f.severity, 9), -f.weight, f.rule_id, f.file, f.line))
