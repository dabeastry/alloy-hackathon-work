# Workspace tools

Run from the workspace root. Graphify 0.9.126 is installed as a user-level uv tool with a separate Python environment. Its Python distribution is named `graphifyy`. The starter still uses its locked dependencies. [Graphify upstream](https://github.com/Graphify-Labs/graphify)

```bash
# Restore on a fresh machine
uv tool install --python 3.12 graphifyy==0.9.126

# Rebuild after code changes, then locate the smoke scenario
graphify extract starter --code-only --no-cluster --max-workers 2 --out prep
graphify explain falling_cube --graph prep/graphify-out/graph.json
```

The initial local index contains 165 nodes and 340 edges. The example query points to sim/smoke.py line 7. It indexes code using local parsing. Read the Markdown files themselves for decisions, requirements and field notes. Use source and run results to verify graph relationships. [Extraction](../results/graphify-extract.log) · [Query](../results/graphify-query.log) · [Install log](../results/graphify-install.log)

| Need | Ready tool and verification |
| --- | --- |
| Simulator SDK, tests, lint and scenario discovery | uv, Python 3.12.16, Antioch SDK 0.6.21, pytest and Ruff. Run `./prep/preflight.sh`. |
| JSON metrics | jq read both checks from results/smoke-final.json. |
| Offline demo export | FFmpeg encoded a short synthetic H.264 clip. ffprobe confirmed its format and dimensions. Capture a real task replay during the build. |
| Source inspection and diagrams | Git, ripgrep and Graphviz dot are available. |

Raw local checks are in [tool-readiness.log](../results/tool-readiness.log). Approximately 830 MiB remained when checked. Large local recordings, training environments or model weights need a storage decision. The verified Isaac simulator runs remotely.

## Browser handoff

Use the official extension in the Chrome profile signed into Alloy. On ChatGPT web, mention @Chrome or select the open tab from the + menu. In desktop Codex, use Settings → Computer Use → Google Chrome, follow setup until Manage appears, then select @Chrome in a new chat. Test by asking for the Alloy tab title. Chrome access in this coding thread remains unverified. You can hand the brief directly to this workspace while the CLI handles cloud runs. [Official extension](https://chromewebstore.google.com/detail/chatgpt/hehggadaopoacecdllhhajmbjkdcmajg) · [OpenAI guide](https://learn.chatgpt.com/docs/chrome-extension)
