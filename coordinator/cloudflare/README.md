# Audience access for the hackathon

The operator uses localhost:8765 on the laptop. Codex plans with the team’s signed-in CLI, Antioch runs the Isaac Sim job on event compute, and Alloy receives exported trial data. Spectators see a separate phone page with the stage, timestamp and event types. Prompts, names, evidence notes, credentials and controls stay out of this view.

## During today's demo

Share the [public spectator link](https://velocity-ever-count-seo.trycloudflare.com/) or project the [QR](../../results/audience-public-qr.png). The temporary URL is tied to the running tunnel. On the venue network, [the LAN page](http://172.20.86.81:8770/) and [LAN QR](../../results/audience-wifi-qr.png) are available when Wi-Fi client-to-client traffic is allowed. Neither link sends motor commands or starts jobs.

Start the real run on the operator console. Copy the 32-character identifier after `?run=` and run this once from the workspace root. Existing viewers follow the new selection in about four seconds:

```bash
python3 -m coordinator.audience_lan --select-only --run RUN_ID --source live
```

Use `--source rehearsal` for a test fixture. Keep the operator, viewer and tunnel running, leave the laptop awake and connected. If the viewer stops, restart with `python3 -m coordinator.audience_lan --run RUN_ID --source live`. If the tunnel stops, restart with `"$XDG_RUNTIME_DIR/alloy-audience/cloudflared" tunnel --protocol http2 --url http://127.0.0.1:8770`; a new tunnel requires a new QR. Port 8770 is the audience service. Port 8765 is the private operator console. [Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)

## Permanent front end on the team's account

The project in this directory serves coordinator/audience/ as static Worker assets. One SQLite-backed Durable Object holds the latest sanitized snapshot. Phones poll GET /api/live. The laptop makes outbound authenticated PUT requests when state changes and every 30 seconds while connected. The last snapshot stays available if the laptop disconnects and the page marks it stale after 90 seconds. There is no public proxy to the operator service. Workers Free supports SQLite-backed Durable Objects, subject to quotas. [Cloudflare pricing](https://developers.cloudflare.com/durable-objects/platform/pricing/)

After authorizing Wrangler for the intended account, deploy from the workspace root. This machine has Wrangler 4.114.0 cached. Substitute the team’s actual deployed workers.dev origin for WORKER_URL.

```bash
npx wrangler@4.114.0 deploy --config coordinator/cloudflare/wrangler.jsonc
npx wrangler@4.114.0 secret put PUBLISH_TOKEN --config coordinator/cloudflare/wrangler.jsonc < ~/.local/share/alloy-coordinator/audience-secret
python3 -m coordinator.publish --run RUN_ID --url WORKER_URL --source live --token-file ~/.local/share/alloy-coordinator/audience-secret
```

The publish secret was generated on this laptop outside the repo. Stop the publisher before switching to another run, or before clearing the broadcast using the same command with `--clear` in place of `--run RUN_ID`. Share only the Worker’s HTTPS address with spectators.
