#!/usr/bin/env python3
"""Склейка подписок argent + mutabor в одну: docs/sub.txt (base64 vless-список).

Читает subscription_url из argent_account.json и mutabor_account.json,
декодирует обе, объединяет серверы (без дублей), кодирует обратно.
Также пишет combined_account.json для publish_page.py.
"""
import json, base64, urllib.request, pathlib

FIXED_HWID = "3f9a2c17e8b64d5291c0f7a4"

def nodes_from_sub(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Happ/1.14.2", "X-HWID": FIXED_HWID})
    raw = urllib.request.urlopen(req, timeout=40).read().decode().strip()
    txt = raw
    try:
        txt = base64.b64decode(raw + "===").decode()
    except Exception:
        pass
    return [l.strip() for l in txt.splitlines() if "://" in l]

all_nodes, sources = [], []
for f in ("argent_account.json", "mutabor_account.json"):
    try:
        url = json.load(open(f))["subscription_url"]
        n = nodes_from_sub(url)
        print(f"[merge] {f}: {len(n)} серверов")
        sources.append(f)
        all_nodes += n
    except Exception as e:
        print(f"[merge] {f} пропущен: {type(e).__name__} {str(e)[:80]}")

if not all_nodes:
    raise SystemExit("[merge] ни одной подписки не получено")

seen, uniq = set(), []
for n in all_nodes:
    if n not in seen:
        seen.add(n)
        uniq.append(n)

pathlib.Path("docs").mkdir(exist_ok=True)
b64 = base64.b64encode("\n".join(uniq).encode()).decode()
pathlib.Path("docs/sub.txt").write_text(b64)
json.dump({"subscription_url": "https://xyllep.github.io/xqz-vtr-9147/sub.txt",
           "servers": len(uniq), "sources": sources}, open("combined_account.json", "w"))
print(f"[merge] итог: {len(uniq)} уникальных серверов -> docs/sub.txt")
