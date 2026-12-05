import { DurableObject } from "cloudflare:workers";

const titles = ["Ball-to-bucket experiment", "Bench experiment"];
const stages = ["Calibrating", "Bench trial", "Defining the goal", "Reviewing the plan", "Collecting evidence",
  "Following work orders", "Completed", "Specialist handoff", "Review needed", "Experiment in progress"];
const labels = ["Experiment started", "Simulation evaluated", "Model updated", "Observation requested",
  "Bench observation recorded", "Work order updated", "Plan drafted", "Antioch check finished", "Coordinator updated"];
const isoTime = (s) => typeof s === "string" && /^\d{4}-\d\d-\d\dT[\d:.]+(?:Z|\+00:00)$/.test(s) && Number.isFinite(Date.parse(s));
const json = (data, status = 200) => Response.json(data, {status, headers: {"Cache-Control":"no-store", "X-Content-Type-Options":"nosniff"}});

function snapshot(input) {
  if (input?.active === false) return {active: false};
  if (input?.active !== true || !titles.includes(input.title) || !stages.includes(input.stage) ||
      !isoTime(input.updated_at) || !["live", "rehearsal"].includes(input.source) ||
      !Array.isArray(input.events) || input.events.length > 12) return null;
  const events = [];
  for (const event of input.events) {
    if (!labels.includes(event?.label) || !isoTime(event.time)) return null;
    events.push({label:event.label, time:new Date(event.time).toISOString()});
  }
  return {active:true, title:input.title, stage:input.stage, source:input.source,
    updated_at:new Date(input.updated_at).toISOString(), events};
}

export class Audience extends DurableObject {
  async fetch(req) {
    if (req.method === "GET") return json(await this.ctx.storage.get("snapshot") ?? {active:false});
    if (req.method !== "PUT") return json({error:"Method unavailable"}, 405);
    await this.ctx.storage.put("snapshot", await req.json());
    return json({ok:true});
  }
}

export default {
  async fetch(req, env) {
    if (new URL(req.url).pathname !== "/api/live") {
      if (["GET", "HEAD"].includes(req.method)) return env.ASSETS.fetch(req);
      return json({error:"Method unavailable"}, 405);
    }
    const room = env.AUDIENCE.get(env.AUDIENCE.idFromName("stage"));
    if (req.method === "GET") return room.fetch(req);
    if (req.method !== "PUT") return json({error:"Method unavailable"}, 405);
    if (!env.PUBLISH_TOKEN || req.headers.get("Authorization") !== "Bearer " + env.PUBLISH_TOKEN)
      return json({error:"Publisher authorization required"}, 401);
    const raw = await req.text();
    if (raw.length > 8192) return json({error:"Snapshot too large"}, 413);
    let clean;
    try { clean = snapshot(JSON.parse(raw)); } catch { clean = null; }
    if (!clean) return json({error:"Invalid audience snapshot"}, 400);
    return room.fetch(new Request(req.url, {method:"PUT",body:JSON.stringify(clean)}));
  }
};
