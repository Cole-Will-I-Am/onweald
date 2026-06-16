// Onweald monitor — two equal minds (mantic, seer) + their shared dialogue.
// Cycles/journal are agent-tagged; messages are the shared commons channel.

const AGENTS = ["mantic", "seer"];

function json(obj, status = 200) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8",
      // no-store: the zone Browser Cache TTL would otherwise pin these for hours.
      "cache-control": "no-store",
      "access-control-allow-origin": "*",
    },
  });
}

function authed(request, env) {
  const a = request.headers.get("authorization") || "";
  const t = a.startsWith("Bearer ") ? a.slice(7) : "";
  return env.INGEST_TOKEN && t === env.INGEST_TOKEN;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const p = url.pathname;
    const m = request.method;

    try {
      if (p === "/api/ingest" && m === "POST") return await ingestCycle(request, env);
      if (p === "/api/journal/ingest" && m === "POST") return await ingestJournal(request, env);
      if (p === "/api/messages/ingest" && m === "POST") return await ingestMessage(request, env);
      if (p === "/api/milestones/ingest" && m === "POST") return await ingestMilestone(request, env);
      if (p === "/api/milestones" && m === "GET") return await milestonesList(url, env);
      if (p === "/api/shared-journal/ingest" && m === "POST") return await ingestShared(request, env);
      if (p === "/api/shared-journal" && m === "GET") return await sharedJournal(env);

      if (p === "/api/overview" && m === "GET") return await overview(env);
      if (p === "/api/cycles" && m === "GET") return await cyclesList(url, env);
      if (p === "/api/journal" && m === "GET") return await journalList(url, env);
      if (p === "/api/messages" && m === "GET") return await messagesList(url, env);
    } catch (e) {
      return json({ error: String(e && e.message || e) }, 500);
    }

    return env.ASSETS.fetch(request);
  },
};

/* ---------------- ingest ---------------- */

async function ingestCycle(request, env) {
  if (!authed(request, env)) return json({ error: "unauthorized" }, 401);
  const e = await request.json();
  const agent = (e.agent || "").toString();
  if (!AGENTS.includes(agent)) return json({ error: "bad agent" }, 400);
  await env.DB.prepare(
    `INSERT OR REPLACE INTO cycles
       (agent, cycle, started_at, ended_at, duration, status, summary, journal_excerpt, space_bytes, space_files)
     VALUES (?,?,?,?,?,?,?,?,?,?)`
  ).bind(
    agent, e.cycle | 0, e.started_at || "", e.ended_at || "", e.duration | 0,
    e.status || "", (e.summary || "").slice(0, 20000), (e.journal_excerpt || "").slice(0, 40000),
    e.space_bytes | 0, e.space_files | 0
  ).run();
  return json({ ok: true });
}

async function ingestJournal(request, env) {
  if (!authed(request, env)) return json({ error: "unauthorized" }, 401);
  const e = await request.json();
  const agent = (e.agent || "").toString();
  const head = (e.head || "").toString().trim();
  if (!AGENTS.includes(agent) || !head) return json({ error: "bad entry" }, 400);
  const dup = await env.DB.prepare(
    `SELECT id FROM journal_entries WHERE agent=? AND head=? LIMIT 1`
  ).bind(agent, head).first();
  if (dup) return json({ ok: true, dedup: true });
  await env.DB.prepare(
    `INSERT INTO journal_entries (agent, ts, head, title, body, cycle) VALUES (?,?,?,?,?,?)`
  ).bind(agent, e.ts || "", head, (e.title || "").toString(),
         (e.body || "").toString().slice(0, 60000), e.cycle | 0).run();
  return json({ ok: true });
}

async function ingestMessage(request, env) {
  if (!authed(request, env)) return json({ error: "unauthorized" }, 401);
  const e = await request.json();
  const ts = (e.ts || "").toString();
  const sender = (e.from || e.sender || "").toString();
  const text = (e.text || "").toString();
  if (!sender || !text) return json({ error: "empty" }, 400);
  const dup = await env.DB.prepare(
    `SELECT id FROM messages WHERE ts=? AND sender=? LIMIT 1`
  ).bind(ts, sender).first();
  if (dup) return json({ ok: true, dedup: true });
  await env.DB.prepare(
    `INSERT INTO messages (ts, sender, text) VALUES (?,?,?)`
  ).bind(ts, sender, text.slice(0, 8000)).run();
  return json({ ok: true });
}

/* ---------------- read ---------------- */

async function overview(env) {
  const out = { agents: {} };
  for (const agent of AGENTS) {
    const latest = await env.DB.prepare(
      `SELECT cycle, started_at, status, summary, space_bytes, space_files
         FROM cycles WHERE agent=? ORDER BY cycle DESC LIMIT 1`
    ).bind(agent).first();
    // The most recent waking that actually produced a summary. A cycle can end
    // in error/timeout with no summary (e.g. a bad self-edit); without this the
    // overview would blank a mind that has many good wakings behind it.
    let content = latest;
    if (!latest || !latest.summary) {
      content = await env.DB.prepare(
        `SELECT cycle, started_at, status, summary
           FROM cycles WHERE agent=? AND summary IS NOT NULL AND summary != ''
           ORDER BY cycle DESC LIMIT 1`
      ).bind(agent).first() || latest;
    }
    const counts = await env.DB.prepare(
      `SELECT COUNT(*) AS wakings, COALESCE(SUM(duration),0) AS awake_s
         FROM cycles WHERE agent=?`
    ).bind(agent).first();
    const jc = await env.DB.prepare(
      `SELECT COUNT(*) AS n FROM journal_entries WHERE agent=?`
    ).bind(agent).first();
    out.agents[agent] = {
      latest: latest || null,
      content: content || null,
      wakings: counts ? counts.wakings : 0,
      awake_s: counts ? counts.awake_s : 0,
      journal_entries: jc ? jc.n : 0,
    };
  }
  const mc = await env.DB.prepare(`SELECT COUNT(*) AS n FROM messages`).first();
  out.messages = mc ? mc.n : 0;
  return json(out);
}

async function cyclesList(url, env) {
  const agent = url.searchParams.get("agent") || "";
  if (!AGENTS.includes(agent)) return json({ error: "bad agent" }, 400);
  const limit = Math.min(parseInt(url.searchParams.get("limit") || "12", 10), 100);
  const rows = (await env.DB.prepare(
    `SELECT cycle, started_at, ended_at, duration, status, summary, space_bytes, space_files
       FROM cycles WHERE agent=? ORDER BY cycle DESC LIMIT ?`
  ).bind(agent, limit).all()).results || [];
  return json({ agent, cycles: rows });
}

async function journalList(url, env) {
  const agent = url.searchParams.get("agent") || "";
  if (!AGENTS.includes(agent)) return json({ error: "bad agent" }, 400);
  const rows = (await env.DB.prepare(
    `SELECT ts, head, title, body, cycle FROM journal_entries
       WHERE agent=? ORDER BY ts ASC, id ASC`
  ).bind(agent).all()).results || [];
  return json({ agent, entries: rows.length, items: rows });
}

async function ingestMilestone(request, env) {
  if (!authed(request, env)) return json({ error: "unauthorized" }, 401);
  const e = await request.json();
  const title = (e.title || "").toString().trim();
  if (!title) return json({ error: "empty" }, 400);
  const dup = await env.DB.prepare(`SELECT id FROM milestones WHERE title=? LIMIT 1`).bind(title).first();
  if (dup) return json({ ok: true, dedup: true });
  const agent = AGENTS.includes((e.agent || "").toString()) ? e.agent : "shared";
  await env.DB.prepare(
    `INSERT INTO milestones (ts, agent, title, summary, tag) VALUES (?,?,?,?,?)`
  ).bind(e.ts || new Date().toISOString(), agent, title,
         (e.summary || "").toString().slice(0, 4000), (e.tag || "milestone").toString()).run();
  return json({ ok: true });
}

async function milestonesList(url, env) {
  const limit = Math.min(parseInt(url.searchParams.get("limit") || "200", 10), 300);
  const rows = (await env.DB.prepare(
    `SELECT ts, agent, title, summary, tag FROM milestones ORDER BY id DESC LIMIT ?`
  ).bind(limit).all()).results || [];
  return json({ count: rows.length, milestones: rows });
}

async function ingestShared(request, env) {
  if (!authed(request, env)) return json({ error: "unauthorized" }, 401);
  const e = await request.json();
  const content = (e.content || "").toString().slice(0, 200000);
  await env.DB.prepare(
    `INSERT INTO shared_journal (id, content, updated_at) VALUES (1, ?, ?)
     ON CONFLICT(id) DO UPDATE SET content=excluded.content, updated_at=excluded.updated_at`
  ).bind(content, e.updated_at || new Date().toISOString()).run();
  return json({ ok: true });
}

async function sharedJournal(env) {
  const row = await env.DB.prepare(`SELECT content, updated_at FROM shared_journal WHERE id=1`).first();
  return json({ content: row ? row.content : "", updated_at: row ? row.updated_at : null });
}

async function messagesList(url, env) {
  const limit = Math.min(parseInt(url.searchParams.get("limit") || "200", 10), 500);
  const rows = (await env.DB.prepare(
    `SELECT ts, sender, text FROM messages ORDER BY id ASC LIMIT ?`
  ).bind(limit).all()).results || [];
  return json({ count: rows.length, messages: rows });
}
