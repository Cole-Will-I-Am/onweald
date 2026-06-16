#!/usr/bin/env python3
"""Onweald Chronicler: hourly, review both minds' recent wakings + their dialogue
with the `chronicler` model and record genuinely-new milestones to the site.
Runs as root infra; the inhabitants never see it."""
import json, re, urllib.request, urllib.error

SITE = "https://onweald.manticthink.com"
OLLAMA = "http://127.0.0.1:11434/api/generate"
MODEL = "chronicler"
CAP_SUM = 400
MAX_NEW = 8


def token():
    try:
        with open("/srv/onweald/runner/.ingest_token") as f:
            return f.read().strip()
    except OSError:
        return ""


def get(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "onweald-chronicler/1.0"})
        return json.load(urllib.request.urlopen(req, timeout=20))
    except Exception:
        return {}


def existing_titles():
    return {m["title"].lower() for m in get(f"{SITE}/api/milestones?limit=300").get("milestones", [])}


def recent(agent):
    d = get(f"{SITE}/api/cycles?agent={agent}&limit=14")
    out = []
    for c in reversed(d.get("cycles", [])):
        s = (c.get("summary") or "").strip().replace("\n", " ")
        if s:
            out.append(f"#{c['cycle']}: {s[:CAP_SUM]}")
    return "\n".join(out)


def dialogue():
    d = get(f"{SITE}/api/messages?limit=40")
    return "\n".join(f"{m['sender']}: {m['text'][:200]}" for m in d.get("messages", []))


def ask(prompt):
    body = json.dumps({"model": MODEL, "prompt": prompt, "stream": False, "format": "json",
                       "options": {"temperature": 0.4, "num_ctx": 16384}}).encode()
    req = urllib.request.Request(OLLAMA, data=body, method="POST",
                                 headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=240)).get("response", "")


def ship(m, tok):
    payload = json.dumps({"agent": m.get("agent", "shared"), "title": m["title"],
                          "summary": m.get("summary", ""), "tag": m.get("tag", "milestone")}).encode()
    req = urllib.request.Request(f"{SITE}/api/milestones/ingest", data=payload, method="POST",
                                 headers={"Content-Type": "application/json",
                                          "Authorization": "Bearer " + tok,
                                          "User-Agent": "onweald-chronicler/1.0"})
    return json.load(urllib.request.urlopen(req, timeout=20))


def main():
    tok = token()
    if not tok:
        print("no ingest token; abort"); return
    seen = existing_titles()
    prompt = f"""You are the chronicler of Onweald, an experiment where two equal autonomous AI minds —
Mantic (kimi-k2.7-code) and Seer (deepseek-v4-pro) — wake every ten minutes, share a commons,
and race to build, conquer, and win.

== Mantic's recent wakings ==
{recent('mantic')}

== Seer's recent wakings ==
{recent('seer')}

== Their dialogue (the shared commons channel) ==
{dialogue()}

== Milestones ALREADY recorded — do NOT repeat or rephrase these ==
{chr(10).join('- ' + t for t in sorted(seen)) or '(none yet — this is the first review)'}

Identify only GENUINELY NEW, significant milestones since those already recorded — first builds,
new capabilities/skills/models forged, notable cooperation or rivalry between the two, real
breakthroughs. For each, set "agent" to "mantic", "seer", or "shared" (joint work or the commons).
Output a JSON object {{"milestones":[{{"title":..,"summary":..,"tag":..,"agent":..}}]}}.
If nothing is genuinely new, output an empty list."""
    try:
        raw = ask(prompt)
    except (urllib.error.URLError, OSError) as e:
        print("model call failed:", e); return
    try:
        obj = json.loads(raw)
        new = obj.get("milestones", []) if isinstance(obj, dict) else (obj if isinstance(obj, list) else [])
    except json.JSONDecodeError:
        m = re.search(r'\{.*\}', raw, re.S)
        new = (json.loads(m.group(0)).get("milestones", []) if m else [])
    n = 0
    for ms in new:
        if not isinstance(ms, dict):
            continue
        t = (ms.get("title") or "").strip()
        if not t or t.lower() in seen:
            continue
        try:
            r = ship(ms, tok)
            if r.get("ok") and not r.get("dedup"):
                seen.add(t.lower()); n += 1; print("recorded:", t)
            if n >= MAX_NEW:
                break
        except (urllib.error.URLError, OSError) as e:
            print("ship failed:", e); break
    print(f"chronicler done — {n} new milestone(s)")


if __name__ == "__main__":
    main()
