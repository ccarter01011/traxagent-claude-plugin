---
description: Connect TraxAgent without giving it an admin key. Usage is read on this computer and only the counts and dollars are sent.
argument-hint: "[days, default 30]"
---

Help the user send their AI API usage to TraxAgent with the local collector, so their Anthropic or OpenAI admin key never leaves this computer.

Rules:
- Never ask the user to paste an admin key or upload token into this chat, and never put one in a command you run. The collector asks for them itself, with hidden input, in the user's own terminal.
- Do not run the upload yourself. Give the user the command to run.

Steps:

1. Say in two or three sentences what happens: the collector reads usage and cost reports with the user's admin key on this computer, writes a local file, and sends TraxAgent only that file (token and request counts, model ids, project and key names, dollar totals). No prompts, outputs or keys are sent. The code is plain Python, standard library only, in the public repository https://github.com/ccarter01011/traxagent-claude-plugin under `collector/`, so they can read it before running it.

2. Tell them to get an upload token from https://www.traxagent.io/app/connect (under "Can't share an admin key?"). It can only add snapshots to their account. A free account is needed to see the dashboard.

3. Give them these commands to run in their own terminal (use $ARGUMENTS as the days if it is a number, else leave `--days` out):

   ```bash
   git clone https://github.com/ccarter01011/traxagent-claude-plugin.git
   ```

   ```bash
   python3 traxagent-claude-plugin/collector/traxagent_sync.py --days 30
   ```

   It asks for the Anthropic key, the OpenAI key (Enter skips either) and the upload token. To look at the file before anything is sent, they can add `--dry-run` first and open `traxagent_snapshot.json`.

4. When they say it finished, they can ask you about their spend with the TraxAgent tools in this plugin (sign in when asked). To keep the dashboard fresh, they can run the same command again each day, or schedule it with cron with the three values in environment variables (`ANTHROPIC_ADMIN_KEY`, `OPENAI_ADMIN_KEY`, `TRAXAGENT_UPLOAD_TOKEN`) stored only on this machine.
