#!/usr/bin/env python3
"""Mutabor VPN (gates.mutabor-labs.top): акк через temp-mail → trial → ссылка подписки.

Многоуровневый фолбэк:
  - почты: mail.tm → tempmail.plus → guerrillamail (см. mailprov.py)
  - каждый круг (регистрация→код→verify→trial→ссылка) повторяется на следующем
    провайдере, если предыдущий упал
  - все HTTP-запросы к сайту с ретраями (сайт периодически рвёт соединение)

Использование: python3 mutabor.py -> mutabor_account.json
"""
import json, time, re, sys, urllib.request, urllib.error, urllib.parse, http.cookiejar

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import mailprov

BASE = "https://gates.mutabor-labs.top"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
GROUP = "ge"  # предпочтительная группа серверов


def site_open(op, path, body=None, headers=None, timeout=40, tries=4):
    """Запрос к сайту с ретраями (RemoteDisconnected/таймауты)."""
    last = None
    for i in range(tries):
        try:
            h = {"User-Agent": UA}
            h.update(headers or {})
            r = urllib.request.Request(BASE + path, data=body, headers=h)
            return op.open(r, timeout=timeout).read().decode(errors="replace")
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (429, 500, 502, 503):
                time.sleep(3 * (i + 1)); continue
            raise
        except Exception as e:
            last = e
            time.sleep(3 * (i + 1))
    raise last


def form(data):
    return urllib.parse.urlencode(data).encode()


def attempt(mb):
    """Один полный круг на конкретном ящике. Возвращает dict или бросает исключение."""
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    pw = "Mtb" + mailprov._rand(10) + "!9"

    site_open(op, "/auth/register", form({"email": mb.email, "password": pw}),
              {"Content-Type": "application/x-www-form-urlencoded"})
    print(f"[register] код отправлен на {mb.email}")

    code = mb.code(timeout=150)
    print(f"[code] {code}")

    site_open(op, "/auth/verify", form({"code": code}),
              {"Content-Type": "application/x-www-form-urlencoded"})
    print("[verify] ок, личный кабинет")

    lk = site_open(op, "/lk")
    groups = sorted(set(re.findall(r'data-server-group="([a-z0-9]+)"', lk)))
    group = GROUP if GROUP in groups else (groups[0] if groups else GROUP)

    resp = site_open(op, "/api/account/trial",
                     json.dumps({"server_group": group}).encode(),
                     {"Content-Type": "application/json", "Accept": "application/json",
                      "Referer": BASE + "/lk"})
    print(f"[trial] {resp[:200]}")

    lk = site_open(op, "/lk")
    m = re.search(r'id="(?:subscriptionConfigField|paymentResultSubscriptionField)"[^>]*value="([^"]+)"', lk)
    link = m.group(1) if m else None
    if not link:
        mm = re.search(r'value="(https://[a-z0-9.-]+/[A-Za-z0-9_-]{8,})"', lk)
        link = mm.group(1) if mm else None
    if not link:
        mm = re.search(r'"(https://[a-z0-9.-]*(?:sub|lookup)[a-z0-9./-]*)"', lk)
        link = mm.group(1) if mm else None
    print(f"[vpn-link] {link}")
    if not link:
        raise RuntimeError("ссылка подписки не найдена в ЛК")

    return {"email": mb.email, "mail_password": getattr(mb, "pw", ""),
            "site_password": pw, "provider": mb.name,
            "server_group": group, "subscription_url": link}


def main():
    errors = []
    acc = None
    for P in mailprov.PROVIDERS:
        try:
            print(f"=== провайдер: {P.name}")
            mb = mailprov.create_mailbox(order=[P])
            acc = attempt(mb)
            break
        except Exception as e:
            print(f"[fail] {P.name}: {type(e).__name__}: {str(e)[:150]}")
            errors.append(f"{P.name}: {e}")
    if not acc:
        print("[error] все провайдеры провалились: " + " | ".join(errors))
        sys.exit(1)

    with open("mutabor_account.json", "w") as f:
        json.dump(acc, f, ensure_ascii=False, indent=2)
    print("[done] сохранено в mutabor_account.json")


if __name__ == "__main__":
    main()
