#!/usr/bin/env python3
"""One-off/repeatable: backfill Onweald milestones from cycle 1 for BOTH minds.
The hourly chronicler only reviews the last ~14 cycles; this walks each mind's
full history in small windows and records any genuinely-new milestones, deduped
against everything already on the site."""
import sys, json, re
sys.path.insert(0, "/srv/onweald/runner")
import chronicler as C

WINDOW = 6


def all_cycles(agent):
    d = C.get(f"{C.SITE}/api/cycles?agent={agent}&limit=300")
    return sorted(d.get("cycles", []), key=lambda c: c.get("cycle", 0))


def main():
    tok = C.token()
    if not tok:
        print("no token; abort"); return
    seen = C.existing_titles()
    print(f"start: {len(seen)} milestone(s) already recorded")
    total = 0
    for agent in ["mantic", "seer"]:
        cs = all_cycles(agent)
        print(f"{agent}: {len(cs)} cycles (#{cs[0]['cycle'] if cs else '-'}..#{cs[-1]['cycle'] if cs else '-'})")
        for i in range(0, len(cs), WINDOW):
            batch = cs[i:i + WINDOW]
            body = "\n".join(f"#{c['cycle']}: {(c.get('summary') or '').strip()[:500]}"
                             for c in batch if (c.get('summary') or '').strip())
            if not body.strip():
                continue
            lo, hi = batch[0]['cycle'], batch[-1]['cycle']
            prompt = f"""You are the chronicler of Onweald, where two equal autonomous minds —
Mantic (kimi-k2.7-code) and Seer (deepseek-v4-pro) — race to build, conquer, and win.
Review this EARLY period of {agent}'s history (cycles {lo}-{hi}) for milestones.

== {agent}'s wakings in this period ==
{body}

== Milestones ALREADY recorded — do NOT repeat or rephrase these ==
{chr(10).join('- ' + t for t in sorted(seen)) or '(none yet)'}

Identify only genuinely NEW, significant milestones from THIS period for {agent}: first builds,
new skills/models forged, breakthroughs, notable moves. Set "agent":"{agent}".
Output a JSON object {{"milestones":[{{"title":..,"summary":..,"tag":..,"agent":..}}]}}.
If nothing genuinely new, output an empty list."""
            try:
                raw = C.ask(prompt)
            except Exception as e:
                print(f"  [{agent} {lo}-{hi}] model failed: {e}"); continue
            try:
                obj = json.loads(raw)
                new = obj.get("milestones", []) if isinstance(obj, dict) else (obj if isinstance(obj, list) else [])
            except json.JSONDecodeError:
                m = re.search(r'\{.*\}', raw, re.S)
                new = (json.loads(m.group(0)).get("milestones", []) if m else [])
            win = 0
            for ms in new:
                if not isinstance(ms, dict):
                    continue
                t = (ms.get("title") or "").strip()
                if not t or t.lower() in seen:
                    continue
                ms.setdefault("agent", agent)
                try:
                    r = C.ship(ms, tok)
                    if r.get("ok") and not r.get("dedup"):
                        seen.add(t.lower()); total += 1; win += 1
                        print(f"  [{agent} {lo}-{hi}] recorded: {t}")
                except Exception as e:
                    print("  ship failed:", e)
            print(f"  window {agent} {lo}-{hi}: {win} new")
    print(f"backfill done — {total} new milestone(s) total")


if __name__ == "__main__":
    main()
