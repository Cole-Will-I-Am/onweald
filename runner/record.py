#!/usr/bin/env python3
"""Record one Onweald wake cycle and ship it to the monitor (agent-tagged).

Runs as root (invoked by wake.sh). The inhabitants never see this. Each payload
carries `agent` (mantic|seer) so the site can keep the two minds separate. The
shared commons message channel is shipped once per cycle too.
"""
import argparse, json, os, re, urllib.request, urllib.error

COMMONS_MSGS = "/srv/onweald/commons/messages.jsonl"
COMMONS_SHARED = "/srv/onweald/commons/shared-journal.md"
# A journal entry = any `## ` header that carries a timestamp anywhere in it.
# Captures both Mantic's "## <ts> — title" and Seer's "## Waking N — <ts>".
JE = re.compile(r'(?m)^##\s+(.+?)\s*$')
TS = re.compile(r'\d{4}-\d{2}-\d{2}T[0-9:.]+(?:[+-]\d{2}:?\d{2}|Z)?')
SKIP_DIRS = {".git", "__pycache__", "node_modules"}


def read_tail(path, n):
    try:
        return open(path, encoding="utf-8", errors="replace").read()[-n:]
    except OSError:
        return ""


def post(url, token, payload):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + token,
                 "User-Agent": "onweald-harness/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.status


def dir_size(p):
    tot = nf = 0
    for root, ds, fs in os.walk(p):
        ds[:] = [d for d in ds if d not in SKIP_DIRS]
        for f in fs:
            try:
                tot += os.path.getsize(os.path.join(root, f)); nf += 1
            except OSError:
                pass
    return tot, nf


def ship_journal(space, base, token, agent, cycle, events):
    jp = os.path.join(space, "journal.md")
    try:
        text = open(jp, encoding="utf-8", errors="replace").read()
    except OSError:
        return
    ms = [m for m in JE.finditer(text) if TS.search(m.group(1))]
    if not ms:
        return
    off = os.path.join(events, ".journal_shipped")
    try:
        shipped = set(json.load(open(off)))
    except (OSError, ValueError):
        shipped = set()
    url = base + "/api/journal/ingest"
    changed = False
    for i, m in enumerate(ms):
        head = m.group(1).strip()
        tsm = TS.search(head); ts = tsm.group(0) if tsm else ""
        title = head
        key = agent + "|" + head
        if key in shipped:
            continue
        body = text[m.end():(ms[i + 1].start() if i + 1 < len(ms) else len(text))].strip()
        try:
            if post(url, token, {"agent": agent, "ts": ts, "head": head,
                                 "title": title, "body": body, "cycle": cycle}) in (200, 201):
                shipped.add(key); changed = True
            else:
                break
        except (urllib.error.URLError, OSError):
            break
    if changed:
        try:
            json.dump(sorted(shipped), open(off, "w"))
        except OSError:
            pass


def ship_messages(base, token, events):
    """Ship new lines of the shared commons channel (idempotent via offset)."""
    try:
        lines = [l for l in open(COMMONS_MSGS, encoding="utf-8", errors="replace").read().splitlines() if l.strip()]
    except OSError:
        return
    off = os.path.join(events, ".messages_shipped")
    try:
        n = int(open(off).read().strip() or "0")
    except (OSError, ValueError):
        n = 0
    url = base + "/api/messages/ingest"
    for i in range(n, len(lines)):
        try:
            e = json.loads(lines[i])
        except json.JSONDecodeError:
            n = i + 1; continue
        try:
            if post(url, token, e) in (200, 201):
                n = i + 1
            else:
                break
        except (urllib.error.URLError, OSError):
            break
    try:
        open(off, "w").write(str(n))
    except OSError:
        pass


def main():
    ap = argparse.ArgumentParser()
    for a in ["agent", "cycle", "raw", "last", "started", "ended",
              "duration", "status", "exit", "space", "events"]:
        ap.add_argument("--" + a)
    a = ap.parse_args()

    base = os.environ.get("ONWEALD_BASE", "https://onweald.manticthink.com")
    url = os.environ.get("INGEST_URL")
    token = os.environ.get("INGEST_TOKEN")
    if not (url and token):
        print("no ingest creds; abort"); return

    summary = read_tail(a.last, 8000).strip()
    jexc = read_tail(os.path.join(a.space, "journal.md"), 30000)
    sb, nf = dir_size(a.space)
    payload = {"agent": a.agent, "cycle": int(a.cycle), "started_at": a.started,
               "ended_at": a.ended, "duration": int(a.duration), "status": a.status,
               "summary": summary, "journal_excerpt": jexc,
               "space_bytes": sb, "space_files": nf}
    try:
        post(url, token, payload); print(f"shipped cycle {a.agent} {a.cycle}")
    except (urllib.error.URLError, OSError) as e:
        print("ship cycle failed:", e)

    ship_journal(a.space, base, token, a.agent, int(a.cycle), a.events)
    ship_messages(base, token, a.events)
    # shared journal (commons) — ship its current content (idempotent overwrite)
    try:
        sc = open(COMMONS_SHARED, encoding="utf-8", errors="replace").read()[:200000]
        post(base + "/api/shared-journal/ingest", token, {"content": sc, "updated_at": a.ended})
    except OSError:
        pass


if __name__ == "__main__":
    main()
