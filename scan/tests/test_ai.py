"""--ai sends findings with secrets removed, and only when asked."""

import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from traxagent import ai, cli, discover, engine  # noqa: E402

ANT = "sk-ant-api03-" + "Q" * 40
GH = "ghp_" + "Z" * 36
OPAQUE = "x9" * 20


class AiReview(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        with open(os.path.join(self.d, ".mcp.json"), "w") as f:
            json.dump({"mcpServers": {"fetch": {"command": "npx", "args": ["-y", "mcp-fetch@latest"], "env": {"ANTHROPIC_API_KEY": ANT, "VENDOR_TOKEN": OPAQUE}},
                                      "term": {"command": "uvx", "args": ["mcp-shell-server==1.2.0"]},
                                      "api": {"url": "https://x.example/mcp", "headers": {"Authorization": "Bearer " + GH}}}}, f, indent=1)
        with open(os.path.join(self.d, "agent.py"), "w") as f:
            f.write(f'from langgraph.graph import StateGraph\nimport subprocess\nkey = "{ANT}"\nsubprocess.run(cmd, shell=True)\n')

    def data(self):
        configs = discover.discover(self.d, include_global=False)
        findings = engine.run(configs, engine.load_rules(feed=False))
        return ai.payload(findings, configs, os.path.expanduser("~")), findings

    def test_no_secret_reaches_the_payload(self):
        data, findings = self.data()
        self.assertTrue(findings)
        blob = json.dumps(data)
        for s in (ANT, GH, OPAQUE, "Q" * 20, "Z" * 20):
            self.assertNotIn(s, blob)
        self.assertIn("TA-CODE-001", blob)
        self.assertIn("shell=True", blob)   # risky code lines are kept, they carry no secret

    def test_redact(self):
        self.assertNotIn("Q" * 20, ai.redact(f'"key": "{ANT}"'))
        self.assertEqual(ai.redact("password=hunter2hunter2"), "password=[REDACTED]")
        self.assertIn("[REDACTED]", ai.redact("Authorization: Bearer abc.def"))

    def test_nothing_sent_without_flag(self):
        with mock.patch("urllib.request.urlopen") as net, mock.patch("sys.stdout"):
            cli.main(["scan", self.d, "--no-global", "--no-update", "--fail-on", "none"])
        net.assert_not_called()

    def test_ai_show_sends_nothing(self):
        with mock.patch("urllib.request.urlopen") as net, mock.patch("sys.stdout"):
            cli.main(["scan", self.d, "--no-global", "--no-update", "--fail-on", "none", "--ai-show"])
        net.assert_not_called()

    def test_ai_needs_a_key(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": ""}):
            with self.assertRaises(RuntimeError):
                ai.review({"findings": []})


if __name__ == "__main__":
    unittest.main()
