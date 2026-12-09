#!/usr/bin/env python3
"""Склейка подписок argent + mutabor в одну: docs/sub.txt.

Провайдеры (remnawave) с фиксированным X-HWID отдают реальные серверы в виде
sing-box конфигов (JSON-массив конфигов) или base64-списков vless-ссылок.
Склейка: объединяем массивы конфигов (или строки) без дублей.
Пишет combined_account.json для publish_page.py.
"""
import json, base64, urllib.request, pathlib, random, string

def _hwid():
    return "".join(random.choice("0123456789abcdef") for _ in range(32))

def _ua():
    v = random.choice(["1.14.2", "1.15.0", "1.15.3", "1.16.1"])
    return f"Happ/{v}"

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": _ua(), "X-HWID": _hwid()})
    raw = urllib.request.urlopen(req, timeout=60).read().decode().strip()
    try:
        return base64.b64decode(raw + "===").decode().strip()
    except Exception:
        return raw

def nodes_from_sub(url):
    txt = fetch(url)
    if txt.lstrip().startswith("[") or txt.lstrip().startswith("{"):
        arr = json.loads(txt)
        if isinstance(arr, dict):
            arr = [arr]
        return ("json", arr)
    return ("lines", [l.strip() for l in txt.splitlines() if "://" in l])

merged_json, merged_lines, sources = [], [], []
for f in ("argent_account.json", "mutabor_account.json"):
    try:
        url = json.load(open(f))["subscription_url"]
        kind, data = nodes_from_sub(url)
        if kind == "json":
            print(f"[merge] {f}: {len(data)} sing-box конфигов")
            merged_json += data
        else:
            print(f"[merge] {f}: {len(data)} серверов")
            merged_lines += data
        sources.append(f)
    except Exception as e:
        print(f"[merge] {f} пропущен: {type(e).__name__} {str(e)[:80]}")

pathlib.Path("docs").mkdir(exist_ok=True)
if merged_json:
    out = json.dumps(merged_json, ensure_ascii=False, separators=(",", ":"))
    pathlib.Path("docs/sub.txt").write_text(out)
    count = len(merged_json)
else:
    seen, uniq = set(), []
    for n in merged_lines:
        if n not in seen:
            seen.add(n)
            uniq.append(n)
    pathlib.Path("docs/sub.txt").write_text(base64.b64encode("\n".join(uniq).encode()).decode())
    count = len(uniq)

json.dump({"subscription_url": "https://xyllep.github.io/xqz-vtr-9147/sub.txt",
           "configs": count, "sources": sources}, open("combined_account.json", "w"))
print(f"[merge] итог: {count} конфигов -> docs/sub.txt")
