#!/usr/bin/env python3
"""Argent VPS (argent-vps.com): новый акк через mail.tm -> пробная подписка -> ссылка на подключение.

Зависимости: только stdlib.
Использование: python3 argent.py -> создаёт mutabor_account-подобный argent_account.json
"""
import urllib.request, urllib.error, http.cookiejar, json, random, string, time, sys

BASE = "https://argent-vps.com"
MAIL_API = "https://api.mail.tm"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"

def mreq(url, data=None, headers=None, method=None):
    h = {'Content-Type': 'application/json', 'Accept': 'application/json'}
    h.update(headers or {})
    r = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None,
                               headers=h, method=method)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(r, timeout=20) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < 2:
                time.sleep(3); continue
            raise

def new_mailbox():
    st, doms = mreq(f"{MAIL_API}/domains")
    d = json.loads(doms)
    members = d["hydra:member"] if isinstance(d, dict) else d
    domain = members[0]["domain"]
    login = "".join(random.choices(string.ascii_lowercase, k=2) + random.choices(string.digits + string.ascii_lowercase, k=8))
    addr = f"{login}@{domain}"
    mpwd = "Mx" + "".join(random.choices(string.ascii_letters + string.digits, k=12)) + "!1"
    mreq(f"{MAIL_API}/accounts", {"address": addr, "password": mpwd})
    return addr, mpwd

def rand_password():
    return "Av" + "".join(random.choices(string.ascii_letters + string.digits, k=14)) + "!7"

def main():
    addr, mpwd = new_mailbox()
    print(f"[mail] {addr}")
    site_pw = rand_password()

    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    op.addheaders = [("User-Agent", UA), ("Origin", BASE), ("Referer", BASE + "/register")]

    def post(path, data):
        r = urllib.request.Request(BASE + path, data=json.dumps(data).encode(),
                                   headers={"Content-Type": "application/json", "Accept": "application/json"})
        with op.open(r, timeout=30) as resp:
            return resp.read().decode()

    r = json.loads(post("/api/auth/register", {"email": addr.lower(), "password": site_pw}))
    print(f"[register] identity {r.get('identity_id', '?')[:8]}")

    json.loads(post("/api/auth/login", {"email": addr.lower(), "password": site_pw}))
    print("[login] ок")

    r = json.loads(post("/api/tariffs/trial", {}))
    print(f"[trial] {r.get('message')} payment_required={r.get('payment_required')}")

    r = urllib.request.Request(BASE + "/api/keys", headers={"Accept": "application/json"})
    with op.open(r, timeout=30) as resp:
        keys = json.loads(resp.read().decode())

    link = None
    if keys:
        k = keys[0]
        link = k.get("remnawave_link") or k.get("key")
        print(f"[done] ключ: expiry={k.get('expiry_time')}")
    print(f"[vpn-link] {link}")

    acc = {"email": addr, "mail_password": mpwd, "site_password": site_pw,
           "trial": True, "subscription_url": link}
    with open("argent_account.json", "w") as f:
        json.dump(acc, f, ensure_ascii=False)
    print("[done] сохранено в argent_account.json")

if __name__ == "__main__":
    main()
